"""Sound tools queued together keep every file they make."""

import subprocess
from types import SimpleNamespace

import pytest
from PyQt6.QtWidgets import QApplication

from src.domain.native_downloader import _ffmpeg_executable
from src.domain.native_paths import reserve_target
from src.ui.wavi.sound_jobs import Job
from src.ui.wavi.sound_tools import SoundTools

FFMPEG = _ffmpeg_executable()
pytestmark = pytest.mark.skipif(not FFMPEG, reason="FFmpeg is not installed")


@pytest.fixture
def run(tmp_path):
    """Queue one tool on several files at once, as the side panel does, and return the names that were made."""
    app = QApplication.instance() or QApplication([])
    tools, made = SoundTools(SimpleNamespace()), []
    tools.made = lambda _job, files: made.append(files[0][0])
    tools.failed = lambda _job, message: made.append(message)

    def go(tool, choice, *names):
        for name in names:
            subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=d=1", str(tmp_path / name)], check=True)
        items = [SimpleNamespace(recipe=(SimpleNamespace(path=str(tmp_path / n), title="song"), tool, choice), title="song") for n in names]
        for job in [Job(tools, item) for item in items]:
            tools._pool.start(job.worker)
        assert tools._pool.waitForDone(30_000)
        app.processEvents()
        return [path.replace("\\", "/").rsplit("/", 1)[-1] for path in made]

    return go


@pytest.mark.parametrize("tool, choice, names", [
    ("convert", "mp3", ["song.mp3", "song_1.mp3"]),
    ("pitch", "0|1.05|mp3", ["song_[105pct].mp3", "song_[105pct]_1.mp3"]),
])
def test_two_files_with_the_same_name_give_two_new_files(run, tmp_path, tool, choice, names):
    assert run(tool, choice, "song.wav", "song.flac") == names
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted([*names, "song.flac", "song.wav"])


def test_a_running_download_keeps_its_name(run, tmp_path):
    assert reserve_target(tmp_path, "https://example.com/song.mp3", "", "mp3").name == "song.mp3"
    assert run("convert", "mp3", "song.wav") == ["song_1.mp3"]
