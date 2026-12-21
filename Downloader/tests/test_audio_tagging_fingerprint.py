"""Comprehensive unit and integration tests for AcoustID audio fingerprinting and metadata tagging."""

from __future__ import annotations

from array import array
import math
from pathlib import Path
import wave

from PyQt6.QtWidgets import QApplication
import pytest

from src.services.audio_names import name_parts
from src.services.audio_tagger import AudioMetadata, apply_audio_metadata, read_audio_metadata


@pytest.fixture(scope="session")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _create_wav(path: Path, duration: float = 3.0, sr: int = 16000) -> Path:
    freqs = (440.0, 554.37, 659.25)
    samples = array("h")
    total = int(duration * sr)
    for i in range(total):
        t = i / float(sr)
        val = sum(math.sin(2.0 * math.pi * f * t) for f in freqs) / len(freqs)
        samples.append(int(val * 0.8 * 32767))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())
    return path
















def test_names_are_read_from_the_file_name():
    h1 = name_parts("Queen - Bohemian Rhapsody [Official HD].mp3")
    assert h1["artist"] == "Queen"
    assert h1["title"] == "Bohemian Rhapsody"

    h2 = name_parts("03 - Pink Floyd - Time.flac")
    assert h2["track"] == "03"
    assert h2["artist"] == "Pink Floyd"
    assert h2["title"] == "Time"

    h3 = name_parts("Artist - Album - 05 - Track Name.m4a")
    assert h3["artist"] == "Artist"
    assert h3["album"] == "Album"
    assert h3["track"] == "05"
    assert h3["title"] == "Track Name"

    h4 = name_parts("07 Standalone Song.wav")
    assert h4["track"] == "07"
    assert h4["title"] == "Standalone Song"




def test_audio_tagger_wav_lossless_roundtrip(tmp_path: Path):
    wav = _create_wav(tmp_path / "track.wav", duration=1.0)
    meta = AudioMetadata(
        title="Lossless Title",
        artist="Lossless Artist",
        album="Lossless Album",
        date="2025",
        track="2",
        genre="Ambient",
        comment="Test comment",
    )
    res_path = apply_audio_metadata(wav, meta)
    assert res_path == wav
    assert wav.is_file()

    read_back = read_audio_metadata(wav)
    assert read_back.title == "Lossless Title"
    assert read_back.artist == "Lossless Artist"
    assert read_back.album == "Lossless Album"


def test_audio_tagger_with_target_file(tmp_path: Path):
    src_wav = _create_wav(tmp_path / "source.wav", duration=1.0)
    dst_wav = tmp_path / "output_dir" / "tagged.wav"
    meta = AudioMetadata(title="Target Title", artist="Target Artist")
    out = apply_audio_metadata(src_wav, meta, target=dst_wav)
    assert out == dst_wav
    assert dst_wav.is_file()
    assert src_wav.is_file()


def test_audio_tagger_cover_art_skip_wav(tmp_path: Path):
    wav = _create_wav(tmp_path / "with_cover.wav", duration=1.0)
    cover = tmp_path / "cover.jpg"
    cover.write_bytes(b"\xFF\xD8\xFF\xE0" + b"\x00" * 100)
    meta = AudioMetadata(title="Song", artist="Artist", cover_path=str(cover))
    out = apply_audio_metadata(wav, meta)
    assert out.is_file()


def test_audio_tagger_nonexistent_file(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        apply_audio_metadata(tmp_path / "ghost.mp3", AudioMetadata(title="Ghost"))






