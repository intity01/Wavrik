"""Sound tools in the side panel: key and speed, the name inside a file, and several files at once."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from PyQt6.QtWidgets import QLabel

from src.core.updater import UpdateManager
from src.domain.music_keys import shift_key
from src.services.audio_names import name_parts
from src.services.audio_tagger import AudioMetadata
from src.ui.wavi.items import FileItem
from src.ui.wavi.list_model import FileModel
from src.ui.wavi.many_view import ManyView
from src.ui.wavi.pitch_view import PitchView
from src.ui.wavi.sound_jobs import _render_job, pitch_choice
from src.ui.wavi.tags_view import TagsView
from src.ui.wavi.window import WaviWindow
from src.ui.window_setup import WindowDependencies
from tests.conftest import FakeDownloader


@pytest.fixture
def window(qtbot, config, logger, tmp_path):
    from src.services.history_manager import HistoryManager

    config.update(language="en", autoCheckUpdates=False)
    tray = SimpleNamespace(isAvailable=lambda: False, notify=lambda *_: None, stop=lambda: None)
    made = WaviWindow(WindowDependencies(
        config, logger, FakeDownloader(), UpdateManager("1.0.0", "o/r", logger), tray, HistoryManager(config, logger),
    ))
    qtbot.addWidget(made)
    made.show()
    started = made.started = []
    made.tools.start = started.append  # No real sound work in tests.
    items = []
    for name, key in (("Artist - One.mp3", "A#m"), ("Two.wav", "C"), ("Clip.mp4", "")):
        (tmp_path / name).write_bytes(b"0")
        items.append(FileItem(title=Path(name).stem, path=str(tmp_path / name), key=key, bpm=124 if key else 0))
    made.model.add(items)
    yield made
    made.cleanup()


@pytest.mark.parametrize(("key", "steps", "moved"), [
    ("A#m", 2, "Cm"), ("Bbm", 2, "Cm"), ("C", -1, "B"), ("G", 12, "G"), ("", 1, ""), ("H", 1, ""),
])
def test_a_key_moves_by_semitones(key, steps, moved):
    assert shift_key(key, steps) == moved


def test_the_file_name_says_what_changed(tmp_path):
    source = tmp_path / "Song.mp3"
    assert pitch_choice("2|1.05|") == (2, 1.05, "")
    assert _render_job(source, "pitch", "2|1.05|").target.name == "Song_[+2st_105pct].mp3"
    assert _render_job(source, "pitch", "0|0.9|wav").target.name == "Song_[90pct].wav"
    job = _render_job(tmp_path / "Take.flac", "pitch", "-1|1|")
    assert (job.target.name, job.semitones, job.tempo_ratio) == ("Take_[-1st].wav", -1, 1.0)


def test_names_are_guessed_from_the_file_name():
    parts = name_parts("01 - Artist - Title.mp3")
    assert (parts["artist"], parts["title"]) == ("Artist", "Title")


def test_nothing_starts_until_the_key_or_speed_changes(qtbot):
    one = FileItem(title="One", path="One.mp3", key="A♯m", bpm=124)
    view = PitchView([one])
    qtbot.addWidget(view)
    assert not view.footer.isEnabled()
    view.key.raise_.click()
    view.key.raise_.click()
    assert view.footer.isEnabled()
    assert "A♯m → Cm" in view.key.shown.text()
    with qtbot.waitSignal(view.started) as sent:
        view.footer.click()
    assert sent.args == ["2|1.0|"]


def test_the_reset_link_puts_both_back(qtbot):
    view = PitchView([FileItem(title="One", path="One.mp3", bpm=100)])
    qtbot.addWidget(view)
    view.show()
    view.speed.raise_.click()
    assert view.reset.isVisible()
    assert "105%" in view.speed.shown.text()
    view.reset.click()
    assert (view.key.value, view.speed.value, view.reset.isEnabled(), view.footer.isEnabled()) == (0, 0, False, False)


def test_one_file_can_be_heard_but_several_cannot(qtbot):
    two = [FileItem(title="One", path="One.mp3"), FileItem(title="Two", path="Two.mp3")]
    many = PitchView(two)
    qtbot.addWidget(many)
    assert not hasattr(many, "listen")
    assert many.footer.text() == "Make 2 new files"


def test_the_pitch_view_keeps_its_button_below_the_scroll(qtbot, window):
    item = window.model.items[0]
    window.control.open_file(item)
    window.control.open_tool("pitch")
    assert isinstance(window.control.widget, PitchView)
    assert window.panel.foot.itemAt(0).widget() is window.control.widget.footer
    window.control.widget.key.raise_.click()
    window.control.widget.footer.click()
    assert window.started and window.started[0].recipe == (item, "pitch", "1|1.0|")
    assert window.control.view == "file"


def test_ctrl_picks_several_files_and_the_tools_work_on_the_sound_ones(qtbot, window):
    one, two, clip = window.model.items
    window.files.chosen.emit(one, "toggle")
    assert window.control.view == "file"
    window.files.chosen.emit(two, "toggle")
    assert window.control.view == "many"
    assert isinstance(window.control.widget, ManyView)
    assert window.files.marked == [one, two]
    window.control.open_tool("convert")
    window.control.widget.footer.click()
    assert [row.recipe[0] for row in window.started] == [two]  # One.mp3 is already an MP3.
    assert window.control.view == "" and window.files.marked == []


def test_shift_picks_the_rows_between(qtbot, window):
    one, _two, clip = window.model.items
    window.files.chosen.emit(one, "toggle")
    window.files.chosen.emit(clip, "range")
    assert window.files.marked == window.model.items
    window.files.chosen.emit(clip, "toggle")
    window.files.chosen.emit(_two, "toggle")
    assert window.control.marked() == [one]
    assert window.control.view == "file"


def test_the_screen_reader_hears_which_rows_are_chosen(qtbot):
    model = FileModel()
    one, two = FileItem(title="One", path="a.mp3"), FileItem(title="Two", path="b.mp3")
    model.add([one, two])
    model.set_marked([one, two])
    from PyQt6.QtCore import Qt

    assert "chosen" in model.data(model.index_of(one), Qt.ItemDataRole.AccessibleTextRole)


def test_new_names_are_saved_and_shown_in_the_list(qtbot, window, monkeypatch):
    item = window.model.items[0]
    window.control.open_file(item)
    monkeypatch.setattr(window.control.tag_file, "read", lambda path: None)
    monkeypatch.setattr(window.control.tag_file, "write", lambda values: window.control._tags_saved(item.path, values))
    window.control.open_tags()
    view = window.control.widget
    assert isinstance(view, TagsView)
    view.show_tags(AudioMetadata(title="Old", artist="Someone"))
    view.edits["title"].setText("New name")
    view.save.click()
    assert item.title == "New name"
    assert window.control.view == "file"
    assert window.toast.text.text() == "Name and picture saved"


def test_a_failed_save_says_so_and_can_be_tried_again(qtbot, window, monkeypatch):
    item = window.model.items[0]
    window.control.open_file(item)
    monkeypatch.setattr(window.control.tag_file, "read", lambda path: None)
    monkeypatch.setattr(window.control.tag_file, "write", lambda values: window.control._tags_failed(item.path, "apply"))
    window.control.open_tags()
    view = window.control.widget
    view.save.click()
    assert view.save.isEnabled() and not view.status.isHidden()
    assert window.control.view == "tags"


def test_a_file_that_cannot_hold_a_picture_says_so_instead_of_offering_it(qtbot):
    from PyQt6.QtWidgets import QAbstractButton

    wav, mp3 = TagsView(FileItem(title="A", path="a.wav")), TagsView(FileItem(title="B", path="b.mp3"))
    qtbot.addWidget(wav)
    qtbot.addWidget(mp3)
    words = [one.text() for one in wav.findChildren(QAbstractButton)]
    assert "Change picture" not in words
    assert "Change picture" in [one.text() for one in mp3.findChildren(QAbstractButton)]


def test_only_one_main_button_shows_while_a_tool_is_open(qtbot, window):
    window.links.take("https://www.youtube.com/watch?v=jNQXAC9IVRw")
    qtbot.waitUntil(lambda: window.flow.link and window.flow.link.state == "ok", timeout=5000)
    assert window.bar.go.property("wavi") == "primary"
    window.control.open_file(window.model.items[0])
    window.control.open_tags()
    assert window.bar.go.property("wavi") == "secondary"


def test_the_tags_message_sits_right_above_save_and_names_the_file_type(qtbot):
    view = TagsView(FileItem(title="A", path="a.wav"))
    qtbot.addWidget(view)
    foot = view.footer.layout()
    assert (foot.itemAt(0).widget(), foot.itemAt(1).widget()) == (view.status, view.save)
    assert "WAV files cannot hold a cover picture" in [one.text() for one in view.findChildren(QLabel)]


def test_rows_chosen_for_a_group_job_are_said_and_the_file_view_tells_how(qtbot, window):
    window.control.open_file(window.model.items[0])
    assert "Ctrl+click other rows to do several files at once" in [one.text() for one in window.control.widget.findChildren(QLabel)]
