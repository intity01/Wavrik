"""Clips are named after what they show, and two clips never share one file."""

from __future__ import annotations

import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yt_dlp

from src.domain.clip_names import add_naming, clip_title, settle
from src.domain.download_files import map_entries, metadata, resolve_output
from src.domain.post_items import split_item
from src.domain.presets import getPreset
from src.domain.yt_options import YtDownloadSettings, buildOptions

INSTAGRAM = {"extractor_key": "Instagram", "id": "DhT", "title": "Video by miles", "channel": "miles", "uploader": "Miles"}


@pytest.mark.parametrize(("facts", "name"), [
    ({"description": "Sketches Into a Game Night\n\nWatch this."}, "Sketches Into a Game Night"),
    ({"description": "#fyp #cat\n.\nแมวนอนกลางวัน https://a.co/x #แมว #cat"}, "แมวนอนกลางวัน"),
    ({"description": "I love #Bangkok at night"}, "I love Bangkok at night"),
    ({"description": "#only #tags"}, "miles DhT"),
    ({"description": None}, "miles DhT"),
    ({"title": "Post by miles", "description": "Three days in Nan."}, "Three days in Nan"),
    ({"title": "A real title", "description": "Something else"}, "A real title"),
])
def test_a_post_without_a_title_is_named_after_its_caption(facts, name):
    assert clip_title(INSTAGRAM | facts) == name


def test_made_up_titles_are_only_replaced_where_the_engine_makes_them_up():
    pin = {"extractor_key": "Pinterest", "id": "94", "title": "Pinterest video #94", "description": "The notch"}
    assert clip_title(pin) == "The notch"
    song = {"extractor_key": "Youtube", "id": "x", "title": "Video by Lana", "channel": "Lana", "description": "Lyrics"}
    assert clip_title(song) == "Video by Lana"


def test_long_captions_are_cut_between_words_and_never_inside_a_thai_letter():
    assert clip_title(INSTAGRAM | {"description": "word " * 40}) == ("word " * 20).strip()
    thai = clip_title(INSTAGRAM | {"description": "ก" * 99 + "ที่" + "ก" * 20})
    assert thai == "ก" * 99


def test_the_screen_shows_the_same_name_and_the_shorter_side():
    shown = metadata(INSTAGRAM | {"description": "Hello", "formats": [{"height": 1920, "width": 1080, "vcodec": "vp9"}]})
    assert (shown["title"], shown["height"]) == ("Hello", 1080)


def test_clips_behind_one_link_are_told_apart():
    rows = map_entries([{"title": str(n), "webpage_url": "https://i.com/p/A"} for n in range(2)] + [{"title": "z", "url": "https://i.com/z"}])
    assert [split_item(row["url"]) for row in rows] == [
        ("https://i.com/p/A", {"playlist_items": "1"}), ("https://i.com/p/A", {"playlist_items": "2"}), ("https://i.com/z", {}),
    ]


@pytest.fixture
def site(tmp_path):
    folder = tmp_path / "site"
    folder.mkdir()
    for name in ("a", "b"):
        (folder / f"{name}.mp4").write_bytes(name.encode() * 5000)
    handler = partial(SimpleHTTPRequestHandler, directory=str(folder))
    handler.log_message = lambda *_args: None
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def _save(site: str, folder: Path, name: str, named: bool = True) -> Path:
    preset = getPreset("video_mp4_1080")
    info = {
        "extractor": "instagram", "extractor_key": "Instagram", "id": name, "webpage_url": f"https://i.com/{name}",
        "title": "Video by miles", "description": "Same words", "url": f"{site}/{name}.mp4", "ext": "mp4",
    }
    with yt_dlp.YoutubeDL(buildOptions(folder, preset, lambda _d: None, YtDownloadSettings(rate_limit_protection=False))) as ydl:
        if named:
            add_naming(ydl, preset.key)
        done = ydl.process_ie_result(info, download=True)
    return resolve_output(folder, done, preset, 0)


def test_two_clips_with_one_name_are_both_kept(site, tmp_path):
    first, second, again = (_save(site, tmp_path / "out", name) for name in ("a", "b", "b"))
    assert [path.name for path in (first, second, again)] == ["Same words.mp4", "Same words (2).mp4", "Same words (3).mp4"]
    assert first.read_bytes()[:1] == b"a" and second.read_bytes()[:1] == b"b"
    assert len(list((tmp_path / "out").iterdir())) == 3


def test_a_file_that_cannot_be_renamed_keeps_its_working_name(tmp_path, monkeypatch):
    source = tmp_path / "Clip.k1.mp4"
    source.write_bytes(b"x")

    def refuse(*_args):
        raise PermissionError

    monkeypatch.setattr("src.domain.clip_names.os.replace", refuse)
    info = {"filepath": str(source), "clip_key": "k1"}
    settle(info)
    assert info["filepath"] == str(source) and [p.name for p in tmp_path.iterdir()] == ["Clip.k1.mp4"]


def test_the_picture_takes_the_name_of_its_clip(tmp_path):
    for name in ("Clip.mp4", "Clip.k1.mp4", "Clip.k1.jpg"):
        (tmp_path / name).write_bytes(b"x")
    settle({"filepath": str(tmp_path / "Clip.k1.mp4"), "clip_key": "k1", "thumbnails": [{"filepath": str(tmp_path / "Clip.k1.jpg")}]})
    assert sorted(p.name for p in tmp_path.iterdir()) == ["Clip (2).jpg", "Clip (2).mp4", "Clip.mp4"]
