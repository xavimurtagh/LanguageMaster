"""Does the Japanese voice say what the lessons show? (needs the [speech] extras)

    python scripts/check_voice.py               compare how every text would be read aloud with its furigana: seconds
    python scripts/check_voice.py --listen 40   also say 40 texts and have Whisper write down what it hears: minutes

The first finds wrong readings (円 read as まる). The second finds what only the ear can: it needs the
models (scripts/fetch_models.py), and Whisper mishears single words too, so read its list, don't count it.
"""

import argparse
import asyncio
import io
import random
import re
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BACKEND), str(BACKEND / "scripts")]

import plan_ja as plan  # noqa: E402

from app.course import exercises  # noqa: E402
from app.providers.ja_phonemes import japanese_reading  # noqa: E402
from app.tutor.ruby import annotate  # noqa: E402

# は, へ and を are written one way and said another; long vowels are written two ways.
_VOWEL_ROWS = {
    "あ": "あかがさざただなはばぱまやらわゃぁ", "い": "いきぎしじちぢにひびぴみりぃ", "う": "うくぐすずつづぬふぶぷむゆるゅぅゔ",
    "え": "えけげせぜてでねへべぺめれぇ", "お": "おこごそぞとどのほぼぽもよろをょぉ",
}
_VOWEL = {kana: vowel for vowel, row in _VOWEL_ROWS.items() for kana in row}


def shown_reading(text: str) -> str:
    """The reading over the text in a lesson, with particles as they are said."""
    out = ""
    for piece in annotate(text.replace("言う", "ゆう"), "ja"):
        kana = piece["furi"] or piece["t"]
        said = {"は": "わ", "へ": "え"}.get(piece["t"])
        out += said if said and piece["roma"] in ("wa", "e") else kana
    # Written with は, said with わ; and どういう and 言う are said with ゆう.
    return out.replace("こんにちは", "こんにちわ").replace("こんばんは", "こんばんわ").replace("どういう", "どうゆう")


def sounds(kana: str) -> str:
    """Kana as one spelling per sound: katakana to hiragana, long vowels to ー."""
    kana = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in kana)
    kana = re.sub(r"[^ぁ-ゖー]", "", kana).replace("を", "お").replace("づ", "ず").replace("ぢ", "じ")
    out = ""
    for c in kana:
        before = next((_VOWEL.get(p) for p in reversed(out) if p != "ー"), None)
        long = c == before or (c, before) in (("う", "お"), ("い", "え"))
        out += "ー" if long else c
    return out


# Everyday words the course doesn't have yet, that a fix for another word could break.
OTHERS = """
一週間です。|三日間 泊まります。|二年間 住みました。|間もなく 来ます。|一時間 待ちます。|五分間 休みます。|昼間は 暑いです。|数日間 休みます。
夜間は 閉まります。|民間の 会社です。|世間は 狭いです。|日本に いる 間に 会います。|名前を 言うと 分かります。|怒りました。|文章を 読みます。|日光へ 行きます。
"""


def texts() -> list[str]:
    """Everything a voice says in the course, and everything the plan will have it say."""
    found = {t for t in exercises.course_texts("ja") if "_" not in t}
    for g in plan._groups("ja"):
        found |= {w.term for w in g.words if w.term not in plan.TWO_READINGS}
        found |= {p[0] for p in plan.pairs(g.raw.get("phrases", ""))}
    found |= {t.strip() for t in OTHERS.replace("\n", "|").split("|") if t.strip()}
    found |= {p[0] for t in plan.phrasebook("ja") for p in plan.pairs(t["phrases"])}
    return sorted(t for t in found if not re.search(r"[A-Za-z…]", t))


def misread(all_texts: list[str]) -> list[tuple[str, str, str]]:
    pairs = ((t, sounds(shown_reading(t)), sounds(japanese_reading(t))) for t in all_texts)
    return [(t, shown, said) for t, shown, said in pairs if shown != said]


def listen(some: list[str], voice: str) -> None:
    from faster_whisper import WhisperModel

    from app.config import Settings
    from app.languages import language_config
    from app.providers.tts_kokoro import KokoroTTS

    tts, ear = KokoroTTS(Settings()), WhisperModel("small", device="cpu", compute_type="int8")
    config = language_config("ja", None, voice)
    for text in some:
        wav = asyncio.run(tts.synthesize(text, config, 0.8))
        heard = "".join(s.text for s in ear.transcribe(io.BytesIO(wav), language="ja")[0]).strip()
        same = sounds(shown_reading(text)) == sounds(shown_reading(heard)) if heard else False
        print(f"{'  ' if same else '? '}{text}   heard: {heard}", flush=True)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--listen", type=int, default=0, metavar="N", help="say N texts and listen back")
    p.add_argument("--voice", choices=["f", "m"], default="f", help="the woman's or the man's voice")
    a = p.parse_args()
    all_texts = texts()
    wrong = misread(all_texts)
    for text, shown, said in wrong:
        print(f"{text}   lesson: {shown}   voice: {said}")
    print(f"{len(all_texts)} texts, {len(wrong)} read differently.")
    if a.listen:
        listen(random.Random(0).sample(all_texts, min(a.listen, len(all_texts))), a.voice)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
