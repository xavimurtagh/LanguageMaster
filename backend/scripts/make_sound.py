"""Makes the sound of every talk in Listen and of the phrasebook ahead of time, so that nobody waits for the voices.

Without it all works too: whoever is the first to hear something waits a few seconds, once. It can be
stopped and started again; what is there already isn't made again. About ten minutes the first time.

Usage (from backend/, with the settings the app runs with):
  .venv/bin/python scripts/make_sound.py          # every course
  .venv/bin/python scripts/make_sound.py es       # only Spanish, in both accents
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.course import phrasebook, sound, talks  # noqa: E402
from app.languages import LANGUAGES, variants  # noqa: E402


def voices():
    if settings.providers == "mock":
        from app.providers.mock import MockTTS

        return MockTTS()
    from app.providers.tts_kokoro import KokoroTTS

    return KokoroTTS(settings)


async def main(langs: list[str]) -> None:
    tts = voices()
    for lang in langs:
        for variant in [v.code for v in variants(lang)] or [None]:
            every = talks.all_talks(lang, variant)
            seconds = 0.0
            for n, talk in enumerate(every, 1):
                seconds += (await sound.track(tts, talk.spoken)).seconds
                print(f"\r{variant or lang}: {n} of {len(every)} talks", end="", flush=True)
            print(f", {seconds / 60:.0f} minutes to listen to")
            said = list(phrasebook.sounds(lang, variant))
            for n, (cfg, text, speed) in enumerate(said, 1):
                await sound.line(tts, cfg, text, speed)
                print(f"\r{variant or lang}: {n} of {len(said)} lines of the phrasebook", end="", flush=True)
            print(end="\n" if said else "")


if __name__ == "__main__":
    asked = sys.argv[1:] or sorted(LANGUAGES)
    if unknown := set(asked) - set(LANGUAGES):
        sys.exit(f"No course for {', '.join(sorted(unknown))}. There are: {', '.join(sorted(LANGUAGES))}.")
    asyncio.run(main(asked))
