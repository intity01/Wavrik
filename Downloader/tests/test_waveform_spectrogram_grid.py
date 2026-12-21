"""Offline unit and integration tests for waveform spectrogram, beat grid, and transport."""

from __future__ import annotations

import numpy as np
import pytest

from src.services.audio_spectrogram import (
    _aggregate_bands,
    _normalize_spectrogram,
    compute_spectrogram,
    downsample_spectrogram_columns,
)
from src.ui.components.audio_transport import AudioTransportController


def test_compute_spectrogram_shape_and_bounds():
    sr = 16000
    t = np.linspace(0.0, 1.0, sr, endpoint=False, dtype=np.float32)
    sine_wave = np.sin(2.0 * np.pi * 440.0 * t).astype(np.float32)

    spec = compute_spectrogram(sine_wave, sr=sr, n_fft=512, hop=256, n_bands=40)

    expected_frames = (len(sine_wave) - 512) // 256 + 1
    assert spec.shape == (expected_frames, 40)
    assert spec.dtype == np.float32
    assert np.all(spec >= 0.0)
    assert np.all(spec <= 1.0)
    assert float(np.max(spec)) > 0.0

    stereo = np.column_stack([sine_wave, sine_wave * 0.8])
    spec_stereo = compute_spectrogram(stereo, sr=sr, n_fft=512, hop=256, n_bands=40)
    assert spec_stereo.shape == (expected_frames, 40)
    assert spec_stereo.dtype == np.float32


def test_compute_spectrogram_empty_or_silence():
    empty = np.zeros(0, dtype=np.float32)
    spec_empty = compute_spectrogram(empty, sr=16000, n_fft=512, hop=256, n_bands=40)
    assert spec_empty.shape == (0, 40)
    assert spec_empty.dtype == np.float32

    short = np.ones(200, dtype=np.float32)
    spec_short = compute_spectrogram(short, sr=16000, n_fft=512, hop=256, n_bands=40)
    assert spec_short.shape == (0, 40)

    assert compute_spectrogram(short, n_bands=0).shape == (0, 0)
    assert compute_spectrogram(short, hop=0).shape == (0, 40)

    silence = np.zeros(16000, dtype=np.float32)
    spec_silence = compute_spectrogram(silence, sr=16000, n_fft=512, hop=256, n_bands=40)
    assert spec_silence.shape == (61, 40)
    assert np.allclose(spec_silence, 0.0)


def test_downsample_spectrogram_columns():
    sr = 16000
    t = np.linspace(0.0, 1.0, sr, endpoint=False, dtype=np.float32)
    sine_wave = np.sin(2.0 * np.pi * 440.0 * t).astype(np.float32)
    spec = compute_spectrogram(sine_wave, sr=sr, n_fft=512, hop=256, n_bands=40)

    target_cols = 50
    down = downsample_spectrogram_columns(spec, target_cols)
    assert down.shape == (target_cols, 40)
    assert down.dtype == np.float32
    assert np.all(down >= 0.0)
    assert np.all(down <= 1.0)

    down_same = downsample_spectrogram_columns(spec, spec.shape[0])
    assert down_same.shape == spec.shape
    assert np.allclose(down_same, spec)

    empty_spec = np.zeros((0, 40), dtype=np.float32)
    down_empty = downsample_spectrogram_columns(empty_spec, target_cols)
    assert down_empty.shape == (target_cols, 40)

    down_zero = downsample_spectrogram_columns(spec, 0)
    assert down_zero.shape == (0, 40)


def test_spectrogram_internal_helpers():
    empty_bands = _aggregate_bands(np.zeros((0, 100), dtype=np.float32), 40)
    assert empty_bands.shape == (0, 40)

    zero_bands = _aggregate_bands(np.ones((10, 100), dtype=np.float32), 0)
    assert zero_bands.shape == (10, 0)

    uniform_matrix = np.full((10, 40), 5.0, dtype=np.float32)
    norm_uniform = _normalize_spectrogram(uniform_matrix)
    assert np.allclose(norm_uniform, 0.0)

    empty_norm = _normalize_spectrogram(np.zeros((0, 0), dtype=np.float32))
    assert empty_norm.size == 0










def test_audio_transport_position_signal(qtbot):
    controller = AudioTransportController(None)

    received_positions: list[float] = []
    controller.positionChanged.connect(received_positions.append)

    controller._on_position_changed(2500)
    assert len(received_positions) == 1
    assert pytest.approx(received_positions[0], 1e-3) == 2.5

    controller._on_position_changed(0)
    assert len(received_positions) == 2
    assert received_positions[1] == 0.0

    controller._on_position_changed(12345)
    assert len(received_positions) == 3
    assert pytest.approx(received_positions[2], 1e-3) == 12.345
