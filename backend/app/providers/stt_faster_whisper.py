import asyncio
import io

from app.config import Settings


class FasterWhisperSTT:
    """Local Whisper via faster-whisper. Accepts any ffmpeg-decodable container
    (the browser sends webm/opus). Requires the [local] extra."""

    def __init__(self, settings: Settings) -> None:
        from faster_whisper import WhisperModel  # lazy: heavy import, [local] extra

        self._model = WhisperModel(
            settings.stt_model,
            device=settings.stt_device,
            compute_type=settings.stt_compute_type,
        )

    async def transcribe(self, audio: bytes, language: str) -> str:
        return await asyncio.to_thread(self._transcribe_sync, audio, language)

    def _transcribe_sync(self, audio: bytes, language: str) -> str:
        segments, _info = self._model.transcribe(
            io.BytesIO(audio), language=language, vad_filter=True
        )
        return " ".join(seg.text.strip() for seg in segments).strip()
