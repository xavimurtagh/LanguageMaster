import asyncio
import io
import logging

from app.config import Settings

log = logging.getLogger("uvicorn.error")  # shown in the window the app runs in


def load_model(settings: Settings):
    """The Whisper model on the best device that really works.

    "auto" picks an NVIDIA card whenever there is one, but the card also needs NVIDIA's
    CUDA libraries, and a missing one only shows when the first recording is
    transcribed. So try a second of silence now, and use the processor if it fails.
    """
    from faster_whisper import WhisperModel  # lazy: heavy import, [speech] extra

    def load(device: str, compute_type: str):
        return WhisperModel(settings.stt_model, device=device, compute_type=compute_type)

    if settings.stt_device != "auto":
        return load(settings.stt_device, settings.stt_compute_type)
    try:
        model = load("auto", settings.stt_compute_type)
        if model.model.device == "cpu":
            return model
        import numpy as np

        segments, _ = model.transcribe(np.zeros(16000, dtype=np.float32), language="es", vad_filter=False)
        list(segments)  # the work happens here
        return model
    except (RuntimeError, ValueError) as e:  # ValueError: compute type the card can't do
        log.warning("The graphics card can't be used for listening (%s). Using the processor instead.", e)
        return load("cpu", "int8")


class FasterWhisperSTT:
    """Local Whisper via faster-whisper. Accepts any ffmpeg-decodable container
    (the browser sends webm/opus). Requires the [speech] extra."""

    def __init__(self, settings: Settings) -> None:
        self._model = load_model(settings)

    async def transcribe(self, audio: bytes, language: str, hint: str = "") -> str:
        return await asyncio.to_thread(self._transcribe_sync, audio, language, hint)

    def _transcribe_sync(self, audio: bytes, language: str, hint: str) -> str:
        segments, _info = self._model.transcribe(
            io.BytesIO(audio), language=language, vad_filter=True, hotwords=hint or None
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
