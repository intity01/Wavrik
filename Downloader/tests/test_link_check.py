import pytest

from src.domain import site_match
from src.domain.link_check import (
    clean_link,
    describe_link,
    is_partial_link,
    is_refused_scheme,
    short_link,
)
from src.domain.site_names import KNOWN_SITES, LOCKED_SITES, search_sites


@pytest.mark.parametrize("text, expected", [
    ("  https://youtu.be/abc?si=x ", "https://youtu.be/abc"),
    ("youtube.com/watch?v=abc", "https://youtube.com/watch?v=abc"),
    ("https://youtube.com/", ""), ("https://localhost/a", ""), ("https://me:pw@site.com/a", ""),
    ("https://site.com/a b", ""), ("javascript:alert(1)", ""), ("file:///C:/a.mp3", ""),
    ("night bus", ""), ("Dr.Dre", ""), ("https://youtu", ""),
])
def test_only_full_web_links_are_accepted(text, expected):
    assert clean_link(text) == expected


def test_unfinished_and_refused_links_are_told_apart_from_search_text():
    assert is_partial_link("https://youtu") and is_partial_link("www.site")
    assert not is_partial_link("night bus") and not is_partial_link("https://youtu.be/abc")
    assert is_refused_scheme("FILE:///C:/a.mp3") and not is_refused_scheme("https://youtu")


@pytest.mark.parametrize("url, site, flags", [
    ("https://music.youtube.com/watch?v=a", "YouTube", (True, False, False)),
    ("https://notyoutube.com/watch?v=a", "notyoutube.com", (False, False, False)),
    ("https://open.spotify.com/track/1", "Spotify", (True, False, True)),
    ("https://www.files.example/a/clip.mp4", "files.example", (True, True, False)),
    ("https://example.com/page", "example.com", (False, False, False)),
])
def test_link_is_described_from_its_address(monkeypatch, url, site, flags):
    monkeypatch.setattr(site_match, "_readers", [])
    info = describe_link(url)
    assert (info.site, (info.known, info.direct, info.locked)) == (site, flags)


def test_other_sites_are_recognised_once_the_reader_list_is_loaded():
    site_match.warm_up()
    assert describe_link("https://www.ted.com/talks/some_talk_name").known
    assert not describe_link("https://example.com/page").known


@pytest.mark.parametrize("url, expected", [
    ("https://www.youtube.com/watch?v=Nb7rAriTrain", "youtube.com/…/Nb7rAriTrain"),
    ("https://youtu.be/abc", "youtu.be/abc"),
    ("https://soundcloud.com/rooftop-tape/rain-on-tin-roof-live", "soundcloud.com/…/rain-on-tin…live"),
    ("https://a-very-long-subdomain.of.some.example.com/x", "…ain.of.some.example.com/x"),
])
def test_short_link_keeps_the_part_that_differs(url, expected):
    assert short_link(url) == expected


def test_site_search_finds_names_and_addresses():
    assert search_sites("tik", KNOWN_SITES) == "TikTok"
    assert search_sites("open.spotify.com", LOCKED_SITES) == "Spotify"
    assert search_sites("", KNOWN_SITES) == ""
