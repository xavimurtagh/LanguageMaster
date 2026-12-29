"""Listening works on a laptop with an NVIDIA card but no CUDA libraries: a tester's
"library cublas64_12.dll is not found" only came up when they first spoke."""

import sys
from types import SimpleNamespace

import pytest

from app.config import Settings
from app.providers.stt_faster_whisper import load_model


@pytest.fixture
def whisper(monkeypatch):
    state = SimpleNamespace(card=True, broken=True, loads=[])

    class WhisperModel:
        def __init__(self, name, device, compute_type):
            state.loads.append((device, compute_type))
            real = ("cuda" if state.card else "cpu") if device == "auto" else device
            self.model = SimpleNamespace(device=real)

        def transcribe(self, audio, **options):
            def segments():  # lazy, as in faster-whisper
                if self.model.device == "cuda" and state.broken:
                    raise RuntimeError("Library cublas64_12.dll is not found or cannot be loaded")
                yield SimpleNamespace(text="")

            return segments(), None

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=WhisperModel))
    numpy = SimpleNamespace(zeros=lambda n, dtype=None: [0.0] * n, float32=float)
    monkeypatch.setitem(sys.modules, "numpy", numpy)  # not installed without the [speech] extra
    return state


def test_card_without_its_libraries_falls_back(whisper):
    assert load_model(Settings()).model.device == "cpu"
    assert whisper.loads == [("auto", "auto"), ("cpu", "int8")]


def test_working_card_is_used(whisper):
    whisper.broken = False
    assert load_model(Settings()).model.device == "cuda"


def test_no_card_loads_once(whisper):
    whisper.card = False
    load_model(Settings())
    assert whisper.loads == [("auto", "auto")]


def test_a_chosen_device_is_respected(whisper):
    assert load_model(Settings(stt_device="cuda", stt_compute_type="float16")).model.device == "cuda"
    assert whisper.loads == [("cuda", "float16")]
