"""Offline tests for the crossfader sums and the two-deck player.

Covers:
- Pure DSP crossfader gain calculations and volume staging (audio_crossfader.py)
- Dual-deck transport controller methods and backward compatibility (audio_transport.py)
"""

from __future__ import annotations

from array import array
import math
from pathlib import Path
from unittest.mock import MagicMock
import wave

from PyQt6.QtMultimedia import QMediaPlayer
import pytest

from src.services.audio_crossfader import (
    CURVE_EQUAL_POWER,
    CURVE_LINEAR,
    CURVE_SCRATCH,
    bipolar_to_normalized,
    calculate_effective_volume,
    crossfader_gains,
    normalized_to_bipolar,
    step_crossfader,
)
from src.ui.components.audio_transport import AudioTransportController


def _create_wav(path: Path, seconds: float = 0.5, sr: int = 8000) -> Path:
    total = int(seconds * sr)
    samples = array(
        "h",
        [int(0.3 * 32767 * math.sin(2 * math.pi * 440 * i / sr)) for i in range(total)],
    )
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(samples.tobytes())
    return path


# ==============================================================================
# 1. Pure DSP Crossfader Tests (audio_crossfader.py)
# ==============================================================================


def test_crossfader_equal_power_power_invariant():
    """Verify equal power curve preserves acoustic power g_a^2 + g_b^2 == 1.0 (0 dB dip)."""
    test_points = [0.0, 0.1, 0.25, 0.5, 0.75, 0.9, 1.0]
    for pos in test_points:
        ga, gb = crossfader_gains(pos, CURVE_EQUAL_POWER)
        power = ga**2 + gb**2
        assert power == pytest.approx(1.0, abs=1e-5), f"Power invariant failed at pos={pos}"
        assert 0.0 <= ga <= 1.0
        assert 0.0 <= gb <= 1.0

    # Specifically at center (0.5), both gains should be cos(pi/4) = sqrt(2)/2 ~= 0.7071
    ga_center, gb_center = crossfader_gains(0.5, CURVE_EQUAL_POWER)
    expected_center = math.sqrt(2.0) / 2.0
    assert ga_center == pytest.approx(expected_center, abs=1e-4)
    assert gb_center == pytest.approx(expected_center, abs=1e-4)

    # Extreme boundary positions and clamping
    assert crossfader_gains(0.0) == (1.0, 0.0)
    assert crossfader_gains(1.0) == (0.0, 1.0)
    assert crossfader_gains(-0.5) == (1.0, 0.0)
    assert crossfader_gains(1.5) == (0.0, 1.0)


def test_crossfader_linear_curve():
    """Verify linear curve preserves linear sum g_a + g_b == 1.0."""
    test_points = [0.0, 0.2, 0.5, 0.8, 1.0]
    for pos in test_points:
        ga, gb = crossfader_gains(pos, CURVE_LINEAR)
        assert ga + gb == pytest.approx(1.0, abs=1e-6)
        assert ga == pytest.approx(1.0 - pos, abs=1e-6)
        assert gb == pytest.approx(pos, abs=1e-6)

    # Case-insensitive curve name
    ga_upper, gb_upper = crossfader_gains(0.3, "  LINEAR  ")
    assert ga_upper == pytest.approx(0.7, abs=1e-6)
    assert gb_upper == pytest.approx(0.3, abs=1e-6)


def test_crossfader_scratch_curve_and_cut():
    """Verify scratch / cut curve provides rapid cut-in and full amplitude across center."""
    # Under 0.05: Deck A is full, Deck B ramps up
    ga, gb = crossfader_gains(0.025, CURVE_SCRATCH)
    assert ga == 1.0
    assert gb == pytest.approx(0.5, abs=1e-3)

    # Center zone [0.05, 0.95]: both decks are at 100% volume
    for pos in [0.06, 0.5, 0.94]:
        ga, gb = crossfader_gains(pos, CURVE_SCRATCH)
        assert ga == 1.0
        assert gb == 1.0

    # Above 0.95: Deck B is full, Deck A ramps down
    ga, gb = crossfader_gains(0.975, CURVE_SCRATCH)
    assert ga == pytest.approx(0.5, abs=1e-3)
    assert gb == 1.0

    # Alias 'cut'
    assert crossfader_gains(0.5, "cut") == (1.0, 1.0)


def test_calculate_effective_volume():
    """Verify staged volume calculation and clamping."""
    # Normal stage
    vol = calculate_effective_volume(master=0.8, channel=0.9, gain=1.0, crossfade=0.5)
    assert vol == pytest.approx(0.8 * 0.9 * 1.0 * 0.5, abs=1e-5)

    # Muted stage returns 0.0 immediately
    assert calculate_effective_volume(1.0, 1.0, 1.0, 1.0, muted=True) == 0.0

    # Upper clamp to 1.0
    assert calculate_effective_volume(master=1.0, channel=1.0, gain=2.0, crossfade=1.0) == 1.0

    # Lower clamp to 0.0
    assert calculate_effective_volume(master=-0.5, channel=1.0, gain=1.0, crossfade=1.0) == 0.0


def test_step_crossfader():
    """Verify incremental crossfader step towards target position."""
    # Stepping forward
    assert step_crossfader(0.2, 0.5, step=0.1) == pytest.approx(0.3, abs=1e-5)
    # Reaching target without overshoot
    assert step_crossfader(0.45, 0.5, step=0.1) == pytest.approx(0.5, abs=1e-5)

    # Stepping backward
    assert step_crossfader(0.8, 0.5, step=0.1) == pytest.approx(0.7, abs=1e-5)
    # Reaching target backward without undershoot
    assert step_crossfader(0.55, 0.5, step=0.1) == pytest.approx(0.5, abs=1e-5)

    # Already at target or zero step
    assert step_crossfader(0.5, 0.5, step=0.05) == 0.5
    assert step_crossfader(0.3, 0.8, step=0.0) == 0.8


def test_bipolar_normalized_conversions():
    """Verify bidirectional conversion between [-1.0, 1.0] and [0.0, 1.0]."""
    assert bipolar_to_normalized(-1.0) == 0.0
    assert bipolar_to_normalized(0.0) == 0.5
    assert bipolar_to_normalized(1.0) == 1.0

    assert normalized_to_bipolar(0.0) == -1.0
    assert normalized_to_bipolar(0.5) == 0.0
    assert normalized_to_bipolar(1.0) == 1.0

    # Roundtrip test across values
    for x in [-1.0, -0.75, -0.2, 0.0, 0.33, 0.8, 1.0]:
        assert normalized_to_bipolar(bipolar_to_normalized(x)) == pytest.approx(x, abs=1e-5)


# ==============================================================================
# 3. Dual-Deck Transport Controller Tests (audio_transport.py)
# ==============================================================================


def test_transport_initialization_and_volume_attenuation():
    """Verify dual QAudioOutput volume calculations upon crossfader repositioning."""
    ctrl = AudioTransportController(None)
    assert ctrl._player_a is not None
    assert ctrl._player_b is not None
    assert ctrl._output_a is not None
    assert ctrl._output_b is not None
    assert ctrl.activeSlot() == "A"
    assert not ctrl.isPlaying()

    # Default crossfade is 0.5 equal_power
    vol_a = ctrl._output_a.volume()
    vol_b = ctrl._output_b.volume()
    expected_vol = 0.9 * (math.sqrt(2.0) / 2.0)
    assert vol_a == pytest.approx(expected_vol, abs=1e-3)
    assert vol_b == pytest.approx(expected_vol, abs=1e-3)

    # Crossfade full left (0.0): Deck A = 0.9, Deck B = 0.0
    ctrl.setCrossfade(0.0)
    assert ctrl._output_a.volume() == pytest.approx(0.9, abs=1e-3)
    assert ctrl._output_b.volume() == pytest.approx(0.0, abs=1e-3)

    # Crossfade full right (1.0): Deck A = 0.0, Deck B = 0.9
    ctrl.setCrossfade(1.0)
    assert ctrl._output_a.volume() == pytest.approx(0.0, abs=1e-3)
    assert ctrl._output_b.volume() == pytest.approx(0.9, abs=1e-3)

    # Linear crossfade at 0.5: Deck A = 0.45, Deck B = 0.45
    ctrl.setCrossfade(0.5, curve="linear")
    assert ctrl._output_a.volume() == pytest.approx(0.45, abs=1e-3)
    assert ctrl._output_b.volume() == pytest.approx(0.45, abs=1e-3)


def test_transport_playback_rate():
    """Verify dynamic playback rate routing to independent decks."""
    ctrl = AudioTransportController(None)
    mock_pa = MagicMock()
    mock_pb = MagicMock()
    ctrl._player_a = mock_pa
    ctrl._player = mock_pa
    ctrl._player_b = mock_pb

    ctrl.setPlaybackRate("A", 1.05)
    mock_pa.setPlaybackRate.assert_called_with(1.05)

    ctrl.setPlaybackRate("B", 0.94)
    mock_pb.setPlaybackRate.assert_called_with(0.94)

    # Clamping
    ctrl.setPlaybackRate("A", 3.0)
    mock_pa.setPlaybackRate.assert_called_with(2.0)

    ctrl.setPlaybackRate("B", 0.1)
    mock_pb.setPlaybackRate.assert_called_with(0.5)


def test_transport_play_and_stop_dual_decks(tmp_path: Path):
    """Verify independent playDeck and stopDeck operations on Deck A and Deck B."""
    ctrl = AudioTransportController(None)
    wav_a = _create_wav(tmp_path / "deck_a.wav")
    wav_b = _create_wav(tmp_path / "deck_b.wav")
    ctrl.setSlotA(wav_a)
    ctrl.setSlotB(wav_b)

    mock_pa = MagicMock()
    mock_pb = MagicMock()
    mock_pa.playbackState.return_value = QMediaPlayer.PlaybackState.PlayingState
    mock_pb.playbackState.return_value = QMediaPlayer.PlaybackState.PlayingState
    mock_pa.mediaStatus.return_value = QMediaPlayer.MediaStatus.LoadedMedia
    mock_pb.mediaStatus.return_value = QMediaPlayer.MediaStatus.LoadedMedia
    mock_pa.position.return_value = 1500
    mock_pb.position.return_value = 3500

    ctrl._player_a = mock_pa
    ctrl._player = mock_pa
    ctrl._player_b = mock_pb

    # Play Deck A
    assert ctrl.playDeck("A", 1.5)
    assert ctrl._current_source == wav_a
    mock_pa.play.assert_called()

    # Play Deck B
    assert ctrl.playDeck("B", 3.5)
    assert ctrl._source_b == wav_b
    mock_pb.play.assert_called()

    assert ctrl.isDeckPlaying("A")
    assert ctrl.isDeckPlaying("B")
    assert ctrl.deckPositionSec("A") == pytest.approx(1.5, abs=1e-3)
    assert ctrl.deckPositionSec("B") == pytest.approx(3.5, abs=1e-3)

    # Stop Deck A only -> Deck B is still playing so ctrl.isPlaying() remains True
    mock_pa.playbackState.return_value = QMediaPlayer.PlaybackState.StoppedState
    ctrl.stopDeck("A")
    mock_pa.stop.assert_called()
    assert ctrl.isPlaying()

    # Stop Deck B -> neither deck playing so ctrl.isPlaying() becomes False
    mock_pb.playbackState.return_value = QMediaPlayer.PlaybackState.StoppedState
    ctrl.stopDeck("B")
    mock_pb.stop.assert_called()
    assert not ctrl.isPlaying()


def test_transport_seeking_and_status_events():
    """Verify seeking on dual decks with loaded vs pending media status."""
    ctrl = AudioTransportController(None)
    mock_pa = MagicMock()
    mock_pb = MagicMock()
    ctrl._player_a = mock_pa
    ctrl._player = mock_pa
    ctrl._player_b = mock_pb

    # Unloaded state: sets pending seek ms
    mock_pa.mediaStatus.return_value = QMediaPlayer.MediaStatus.LoadingMedia
    mock_pb.mediaStatus.return_value = QMediaPlayer.MediaStatus.LoadingMedia
    ctrl.seekDeck("A", 5.0)
    assert ctrl._pending_seek_ms == 5000

    ctrl.seekDeck("B", 8.0)
    assert ctrl._pending_seek_b_ms == 8000

    # Media status becomes LoadedMedia -> pending seek is executed
    ctrl._on_media_status(QMediaPlayer.MediaStatus.LoadedMedia)
    mock_pa.setPosition.assert_called_with(5000)
    assert ctrl._pending_seek_ms is None

    ctrl._on_media_b_status(QMediaPlayer.MediaStatus.LoadedMedia)
    mock_pb.setPosition.assert_called_with(8000)
    assert ctrl._pending_seek_b_ms is None


def test_transport_legacy_compatibility(tmp_path: Path):
    """Verify complete backward compatibility for legacy callers and tests."""
    ctrl = AudioTransportController(None)
    wav_a = _create_wav(tmp_path / "track_a.wav")
    wav_b = _create_wav(tmp_path / "track_b.wav")

    ctrl.setSlotA(wav_a)
    assert ctrl._slot_a == wav_a
    assert ctrl.activeSlot() == "A"

    ctrl.setSlotB(wav_b)
    assert ctrl._slot_b == wav_b

    # Stem preview setup
    ctrl.setStemPreview(wav_b, stem_name="vocals", auto_play=False)
    assert ctrl.activeStem() == "vocals"
    assert "Auditioning vocals" in ctrl.auditionLabel()

    # Position signal emission
    pos_emitted = []
    ctrl.positionChanged.connect(pos_emitted.append)
    ctrl._on_position_changed(4500)
    assert pos_emitted == [pytest.approx(4.5, abs=1e-3)]

    # Stop resets playing state
    ctrl.stop()
    assert not ctrl.isPlaying()


# ==============================================================================
# 4. DJ Rack & Sync Execution Tests (audio_tools_dj.py)
# ==============================================================================


def test_transport_invalid_files_and_deck_switching(tmp_path: Path):
    """Verify playDeck handles missing files safely and slot toggling behaves properly."""
    ctrl = AudioTransportController(None)
    assert not ctrl.playDeck("A", 0.0)
    assert not ctrl.playDeck("B", 0.0)

    # Non-existent path
    fake_path = tmp_path / "does_not_exist.wav"
    ctrl.setSlotA(fake_path)
    assert not ctrl.playDeck("A", 0.0)

    # Valid wavs
    wav_a = _create_wav(tmp_path / "track_a.wav")
    wav_b = _create_wav(tmp_path / "track_b.wav")
    ctrl.setSlotA(wav_a)
    ctrl.setSlotB(wav_b)

    # Mock player
    mock_pa = MagicMock()
    mock_pb = MagicMock()
    mock_pa.position.return_value = 0
    mock_pb.position.return_value = 0
    ctrl._player_a = mock_pa
    ctrl._player = mock_pa
    ctrl._player_b = mock_pb

    # Toggle AB when slot B is set
    assert ctrl.toggleAB() == "B"
    assert ctrl.activeSlot() == "B"

    # Toggle back to A
    assert ctrl.toggleAB() == "A"
    assert ctrl.activeSlot() == "A"

    # Clearing slot B stops deck B
    ctrl.setSlotB(None)
    assert ctrl._slot_b is None
    mock_pb.stop.assert_called()


def test_crossfader_unrecognized_curve_and_negative_step():
    """Verify fallback to equal_power and negative step handling in crossfader DSP."""
    # Unrecognized curve defaults to equal_power
    ga, gb = crossfader_gains(0.5, "completely_unknown_curve")
    expected = math.sqrt(2.0) / 2.0
    assert ga == pytest.approx(expected, abs=1e-4)
    assert gb == pytest.approx(expected, abs=1e-4)

    # Negative step magnitude in step_crossfader
    stepped = step_crossfader(0.2, 0.5, step=-0.1)
    assert stepped == pytest.approx(0.3, abs=1e-5)

