"""Check the real local stack (LLM + Whisper + Kokoro) against the app's own prompts.

Mock mode proves the plumbing; this proves the models. Every check calls the same
prompt builders and parsers the app uses, then scores the output:

  - latency: time to first visible token / first sentence / full reply
  - tutor behavior: short turns, ends with a question, right language, no markdown
  - structured tasks: analysis, roleplay goals, placement, stories, adapt, gloss, memory
  - speech: Kokoro synthesis speed, and Whisper transcribing Kokoro (round-trip)
  - optional end-to-end voice turn over the WebSocket (--ws)

Usage (from backend/):
  LM_LLM_BASE_URL=http://localhost:8080/v1 LM_LLM_MODEL=qwen3:8b \\
  LM_KOKORO_MODEL_PATH=... LM_KOKORO_VOICES_PATH=... \\
  .venv/bin/python scripts/check_local_models.py --out report.json [--only llm,speech,ws]
"""

import argparse
import asyncio
import difflib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import Settings  # noqa: E402
from app.languages import LANGUAGES, tts_speed  # noqa: E402
from app.providers.base import TEMP_SUMMARY  # noqa: E402
from app.providers.llm_openai_compat import OpenAICompatLLM, ReasoningFilter  # noqa: E402
from app.tutor import reading  # noqa: E402
from app.tutor.analysis import run_analysis  # noqa: E402
from app.tutor.chunking import SentenceChunker, split_sentences  # noqa: E402
from app.tutor.memory import PROFILE_SYSTEM, PROFILE_TEMPLATE, drop_invented_numbers  # noqa: E402
from app.tutor.onboarding import estimate_from_samples  # noqa: E402
from app.tutor.prompts import GREETING_INSTRUCTION, build_system_prompt  # noqa: E402
from app.tutor.scenarios import SCENARIOS  # noqa: E402

ES, JA = LANGUAGES["es"], LANGUAGES["ja"]
KANA = re.compile(r"[\u3040-\u30ff]")
LATIN_WORD = re.compile(r"[A-Za-z]{3,}")
MARKDOWN = re.compile(r"(\*\*|__|^#|^\s*[-*] |`)", re.M)
EMOJI = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
LEVEL_ORDER = ["A1", "A2", "B1", "B2", "C1"]

results: list[dict] = []


def record(group: str, name: str, ok: bool, ms: float | None = None, **detail) -> None:
    row = {"group": group, "name": name, "ok": ok, "ms": round(ms) if ms else None, **detail}
    results.append(row)
    mark = "PASS" if ok else "FAIL"
    timing = f" {ms / 1000:.1f}s" if ms else ""
    print(f"[{mark}] {group}/{name}{timing} {json.dumps(detail, ensure_ascii=False)[:300]}")


def ms_since(t0: float) -> float:
    return (time.monotonic() - t0) * 1000


# --------------------------------------------------------------------------- LLM


def tutor_checks(text: str, lang, level: str = "B1") -> dict:
    sentences = split_sentences(text)
    checks = {
        "ends_with_question": text.rstrip().rstrip(")）」』\"'").rstrip().endswith(("?", "？")),
        "no_parentheticals": not re.search(r"[(（]", text) or lang.code == "ja",
        "short": len(sentences) <= 4,
        "no_markdown": not MARKDOWN.search(text),
        "no_emoji": not EMOJI.search(text),
        "no_think_leak": "<think>" not in text and "</think>" not in text,
    }
    if lang.code == "ja":
        checks["japanese"] = bool(KANA.search(text))
        checks["no_romaji"] = not LATIN_WORD.search(text)
        if level in ("A1", "A2"):
            # Beginners learn です/ます first; casual endings (〜の？ 〜た？) confuse them.
            last = split_sentences(text)[-1] if text else ""
            checks["polite_form"] = bool(
                re.search(r"(です|でした|ます|ました|ません|ませんでした|でしょう|ましょう)[かね]?よ?[?？!！。]*$", last)
            )
    else:
        checks["spanish"] = bool(re.search(r"[¿¡áéíóúñ]|\b(que|tu|el|la|qué|es)\b", text, re.I))
    return checks


async def stream_reply(llm: OpenAICompatLLM, messages: list[dict]) -> dict:
    t0 = time.monotonic()
    filt, chunker = ReasoningFilter(), SentenceChunker()
    first_token = first_sentence = None
    parts: list[str] = []
    async for chunk in llm.stream_chat(messages):
        visible = filt.feed(chunk)
        if not visible:
            continue
        first_token = first_token or ms_since(t0)
        parts.append(visible)
        if chunker.feed(visible) and first_sentence is None:
            first_sentence = ms_since(t0)
    parts.append(filt.flush())
    text = "".join(parts).strip()
    total = ms_since(t0)
    return {
        "text": text,
        "first_token_ms": round(first_token or total),
        "first_sentence_ms": round(first_sentence or total),
        "total_ms": round(total),
    }


async def check_thinking(settings: Settings) -> None:
    """The cost of Qwen3's default reasoning phase, measured on a real tutor turn."""
    messages = [
        {"role": "system", "content": build_system_prompt(ES, "A2")},
        {"role": "user", "content": "Hola, ayer fui al mercado con mi hermana."},
    ]
    for thinking in (True, False):
        llm = OpenAICompatLLM(settings.model_copy(update={"llm_thinking": thinking}))
        r = await stream_reply(llm, messages)
        record(
            "llm",
            f"reply_thinking_{'on' if thinking else 'off'}",
            True,
            r["first_token_ms"],
            total_ms=r["total_ms"],
            reply=r["text"],
        )


async def check_conversation(llm: OpenAICompatLLM) -> None:
    cases = [
        (ES, "A2", None),
        (ES, "A2", "Ayer fui a la playa con mis amigos. Hacía mucho calor."),
        (ES, "B1", "Estoy aprendiendo a cocinar, pero siempre se me quema el arroz."),
        (ES, "A1", "Me llamo Ana. Yo es estudiante."),
        (JA, "A1", None),
        (JA, "A1", "きのう、ともだちと えいがを みました。"),
        (JA, "A2", "週末は京都に行きたいです。お寺が好きです。"),
    ]
    for lang, level, user in cases:
        messages = [{"role": "system", "content": build_system_prompt(lang, level)}]
        messages.append({"role": "user", "content": user or GREETING_INSTRUCTION})
        r = await stream_reply(llm, messages)
        checks = tutor_checks(r["text"], lang, level)
        name = f"{lang.code}_{level}_{'greeting' if user is None else 'turn'}"
        record(
            "chat",
            name,
            all(checks.values()),
            r["first_sentence_ms"],
            first_token_ms=r["first_token_ms"],
            total_ms=r["total_ms"],
            failed=[k for k, v in checks.items() if not v],
            reply=r["text"],
        )


async def check_analysis(llm: OpenAICompatLLM) -> None:
    cases = [
        (ES, "A2", "Yo sabo que la problema es muy difícil", {"min": 2}),
        (ES, "A2", "Ayer fui al cine con mi hermana y vimos una película.", {"max": 0}),
        (ES, "A1", "Mi casa es muy grande y tengo dos gatos negros", {"max": 0}),
        (ES, "B1", "Si tendría más dinero, viajaría a Japón", {"min": 1}),
        (JA, "A1", "わたしは がっこうを いきます。", {"min": 1}),
        (JA, "A1", "きのう、ともだちと えいがを みました。", {"max": 0}),
    ]
    for lang, level, utterance, expect in cases:
        t0 = time.monotonic()
        a = await run_analysis(llm, lang, level, utterance)
        n = len(a.corrections)
        ok = n >= expect.get("min", 0) and n <= expect.get("max", 99)
        if expect.get("max") == 0:
            ok = ok and not a.new_vocab  # nothing to review in a correct sentence
        record(
            "analysis",
            f"{lang.code}_{utterance[:18]}",
            ok,
            ms_since(t0),
            expect=expect,
            corrections=[f"{c.original} -> {c.corrected} ({c.error_type})" for c in a.corrections],
            vocab=[v.term for v in a.new_vocab],
            level=a.level_estimate,
        )


async def check_goals(llm: OpenAICompatLLM) -> None:
    cafe = SCENARIOS["cafe"]
    cases = [
        ("Hola, quiero un café con leche grande, por favor.", {0}),
        ("¿Cuánto cuesta todo?", {2}),
        ("Hola, buenos días.", set()),
    ]
    for utterance, expected in cases:
        t0 = time.monotonic()
        a = await run_analysis(llm, ES, "A2", utterance, cafe.goals)
        got = set(a.goals_met)
        record(
            "roleplay",
            f"cafe_{utterance[:20]}",
            got == expected,
            ms_since(t0),
            expected=sorted(expected),
            got=sorted(got),
        )


async def check_placement(llm: OpenAICompatLLM) -> None:
    prompts = [
        "Tell me about yourself.",
        "What did you do last weekend?",
        "What would you change about your city, and why?",
    ]
    beginner = ["yo Ana. yo gusta perro", "fin de semana... casa. mi casa", ""]
    advanced = [
        "Soy ingeniera y vivo en Valencia desde hace cinco años; me encanta correr por la playa.",
        "El fin de semana pasado fui de excursión a la montaña con unos amigos y "
        "acabamos cenando en un pueblo precioso.",
        "Si pudiera, ampliaría el transporte público y crearía más zonas verdes, porque "
        "el tráfico hace que la ciudad sea bastante ruidosa.",
    ]
    for label, answers, ok_levels in (
        ("beginner", beginner, {"A1", "A2"}),
        ("advanced", advanced, {"B1", "B2", "C1"}),
    ):
        t0 = time.monotonic()
        level = await estimate_from_samples(llm, ES, prompts, answers)
        record("placement", label, level in ok_levels, ms_since(t0), level=level)


async def check_reading(llm: OpenAICompatLLM) -> None:
    for lang, level, topic in ((ES, "A2", "a lost dog in the park"), (JA, "A1", "a day at the beach")):
        t0 = time.monotonic()
        story = await reading.generate(
            llm, reading.build_story_messages(lang, level, topic, ["el mercado"] if lang is ES else [], None)
        )
        ok = story is not None and len(story.paragraphs) >= 2 and len(story.questions) >= 2
        detail = {}
        if story:
            body = " ".join(story.paragraphs)
            detail = {
                "title": story.title,
                "paragraphs": len(story.paragraphs),
                "chars": len(body),
                "glossary": len(story.glossary),
                "questions": len(story.questions),
                "first": story.paragraphs[0][:120],
            }
            if lang is JA:
                ok = ok and bool(KANA.search(body)) and not LATIN_WORD.search(body)
        record("reading", f"story_{lang.code}_{level}", ok, ms_since(t0), **detail)

    source = (
        "The city council approved a plan on Tuesday to convert three downtown streets "
        "into pedestrian-only zones by next summer. Supporters say the change will reduce "
        "pollution and help local shops, while some residents worry about parking."
    )
    t0 = time.monotonic()
    adapted = await reading.generate(llm, reading.build_adapt_messages(ES, "A2", source))
    record(
        "reading",
        "adapt_en_to_es_A2",
        adapted is not None and len(adapted.paragraphs) >= 1,
        ms_since(t0),
        title=adapted.title if adapted else None,
        first=adapted.paragraphs[0][:160] if adapted else None,
    )

    for lang, word, sentence, want in (
        (ES, "vendedor", "El vendedor me dio una manzana gratis.", "el vendedor"),
        (JA, "市場", "毎週土曜日に市場へ行きます。", "いちば"),
    ):
        t0 = time.monotonic()
        g = await reading.gloss(llm, lang, "A2", word, sentence)
        got = (g.reading or g.term) if g and lang is JA else (g.term if g else None)
        record(
            "reading",
            f"gloss_{lang.code}_{word}",
            g is not None and want in (got or ""),
            ms_since(t0),
            gloss=g.model_dump() if g else None,
        )


def _seeded(lang, paragraphs: list[str], question: dict, title: str) -> "reading.Reading":
    return reading.Reading.model_validate(
        {"title": title, "paragraphs": paragraphs, "glossary": [], "questions": [question]}
    )


ES_BAD = [
    "Lucía y su hermano van al parque los sábados. El parque es muy bonito y tranquilo.",
    "Lucía tiene una bicicleta nuevo. Su hermano juegan al fútbol con sus amigos.",
    "Después, ellos comen helado y vuelven a casa.",
]
ES_GOOD = [p.replace("bicicleta nuevo", "bicicleta nueva").replace("hermano juegan", "hermano juega") for p in ES_BAD]
ES_Q = {"question": "What does Lucía have?", "options": ["A new bike", "A dog", "A ball"], "answer": 0}
JA_BAD = [
    "にちようびに、こうえんへ いきました。",
    # 好き takes が: unambiguous. (The first seed, いぬが あいました, turned out to be
    # grammatical - "the dog met someone" - so the model's "ok" was defensible.)
    "こうえんで ねこを みました。わたしは ねこを すきです。とても かわいいでした。",
    "それから、ともだちと ジュースを のみました。",
]
JA_GOOD = [p.replace("ねこを すきです", "ねこが すきです").replace("かわいいでした", "かわいかったです") for p in JA_BAD]
JA_Q_JA = {"question": "どこへ いきましたか？", "options": ["こうえん", "がっこう", "みせ"], "answer": 0}
JA_Q_EN = {"question": "Where did they go?", "options": ["A park", "A school", "A shop"], "answer": 0}


async def check_proofread(llm: OpenAICompatLLM, runs: int = 3) -> None:
    """Seeded errors must be fixed; clean text must come back untouched."""
    from app.tutor.proofread import proofread

    cases = [
        ("es_seeded_errors", ES, "A2", _seeded(ES, ES_BAD, ES_Q, "Un sábado en el parque"),
         ["bicicleta nueva", "hermano juega"], ["bicicleta nuevo", "hermano juegan"], None),
        ("es_clean", ES, "A2", _seeded(ES, ES_GOOD, ES_Q, "Un sábado en el parque"), [], [], None),
        ("ja_seeded_errors", JA, "A1", _seeded(JA, JA_BAD, JA_Q_JA, "にちようび"),
         ["ねこが すきです", "かわいかったです"], ["ねこを すきです", "かわいいでした"], True),
        ("ja_clean", JA, "A1", _seeded(JA, JA_GOOD, JA_Q_EN, "にちようび"), [], [], None),
    ]
    for name, lang, level, story, must_have, must_not, quiz_en in cases:
        for run in range(runs):
            t0 = time.monotonic()
            fixed, report = await proofread(llm, lang, level, story.model_copy(deep=True))
            body = " ".join(fixed.paragraphs)
            by_llm = [f for f in report.fixes if f["by"] == "proofreader"]
            if must_have:
                ok = all(x in body for x in must_have) and not any(x in body for x in must_not)
            else:
                ok = not report.fixes and fixed.paragraphs == story.paragraphs
            if quiz_en:
                ok = ok and report.questions_translated
            record(
                "proofread",
                f"{name}_{run + 1}",
                ok,
                ms_since(t0),
                fixes=[f"{f['original']} -> {f['corrected']} ({f['by']})" for f in report.fixes],
                llm_fixes=len(by_llm),
                quiz=fixed.questions[0].question,
            )

    # Fresh stories, as a learner would get them: what does proofreading change?
    from app.tutor.ja_grammar import find_errors
    from app.tutor.proofread import in_english

    from app.tutor.proofread import review

    for lang, level, topic in (
        (ES, "A2", "a birthday party"),
        (ES, "A2", "a lost cat"),
        (JA, "A1", "a rainy day"),
        (JA, "A1", "a visit to grandma"),
    ):
        messages = reading.build_story_messages(lang, level, topic, [], None)
        t0 = time.monotonic()
        story = await reading.generate(llm, messages, lang)
        gen_ms = ms_since(t0)
        if story is None:
            record("proofread", f"fresh_{lang.code}", False, gen_ms, error="generation failed")
            continue

        async def rewrite(problem: str, messages=messages, lang=lang):
            note = f"\n\nAn earlier draft was rejected because: {problem}. Write a new one in which every event follows logically."
            return await reading.generate(llm, [*messages[:-1], {**messages[-1], "content": messages[-1]["content"] + note}], lang)

        t1 = time.monotonic()
        fixed, report = await review(llm, lang, level, story, rewrite)
        leftover = [f.original for p in fixed.paragraphs for f in find_errors(p)] if lang is JA else []
        quiz_ok = level not in ("A1", "A2") or all(in_english(q.question, lang) for q in fixed.questions)
        record(
            "proofread",
            f"fresh_{lang.code}_{level}_{topic.replace(' ', '_')}",
            not leftover and quiz_ok and report.sense_ok is not False,
            ms_since(t1),
            generate_ms=round(gen_ms),
            sense_ok=report.sense_ok,
            rewrites=report.rewrites,
            problem=report.sense_problem,
            fixes=[f"{f['original']} -> {f['corrected']} ({f['by']})" for f in report.fixes],
            rejected=report.rejected,
            quiz_translated=report.questions_translated,
            text=" ".join(fixed.paragraphs)[:400],
            english=report.translation[:400],
        )


async def check_memory(llm: OpenAICompatLLM) -> None:
    convo = (
        "Learner: Hola, me llamo Marta y soy enfermera en Sevilla.\n"
        "Kai: ¡Qué bonito! ¿Te gusta tu trabajo?\n"
        "Learner: Sí, pero es muy cansado. Los fines de semana yo jugo al tenis.\n"
        "Kai: ¡Juegas al tenis! ¿Con quién juegas?"
    )
    t0 = time.monotonic()
    summary = await llm.complete(
        temperature=TEMP_SUMMARY,
        messages=[
            {"role": "system", "content": PROFILE_SYSTEM},
            {
                "role": "user",
                "content": PROFILE_TEMPLATE.format(
                    existing="(none yet)", language="Spanish", convo=convo
                ),
            },
        ],
    )
    summary = drop_invented_numbers(summary, convo)  # the app's own guard
    words = len(summary.split())
    low = summary.lower()
    invented_numbers = [n for n in re.findall(r"\d+", summary) if n not in convo]
    checks = {
        "length": 5 <= words <= 80,
        "plain_text": not MARKDOWN.search(summary),
        "kept_interest": "tenis" in low or "tennis" in low,
        "no_invented_numbers": not invented_numbers,  # e.g. an age never stated
        "noted_real_mistake": "jugo" in low,  # the one error in the conversation
    }
    record(
        "memory",
        "profile_summary",
        all(checks.values()),
        ms_since(t0),
        failed=[k for k, v in checks.items() if not v],
        summary=summary,
    )


# --------------------------------------------------------------------------- speech


def normalize(text: str, lang_code: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    if lang_code == "ja":
        import pykakasi

        kks = pykakasi.kakasi()
        text = "".join(item["hira"] for item in kks.convert(text))
        return re.sub(r"[^\u3040-\u309f]", "", text)
    text = "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c))
    return re.sub(r"[^a-z ]", "", text).strip()


def similarity(a: str, b: str, lang_code: str) -> float:
    return difflib.SequenceMatcher(None, normalize(a, lang_code), normalize(b, lang_code)).ratio()


def check_speech(settings: Settings) -> dict[str, bytes]:
    import io
    import wave

    from app.providers.stt_faster_whisper import FasterWhisperSTT
    from app.providers.tts_kokoro import KokoroTTS

    t0 = time.monotonic()
    tts = KokoroTTS(settings)
    record("speech", "kokoro_load", True, ms_since(t0))
    t0 = time.monotonic()
    stt = FasterWhisperSTT(settings)
    record("speech", "whisper_load", True, ms_since(t0), model=settings.stt_model)

    samples = {
        "es": [
            "Hola, ¿qué tal tu día? Yo fui al mercado esta mañana.",
            "El vendedor me dio una manzana gratis, ¡qué amable!",
        ],
        "ja": [
            "こんにちは。今日は何をしましたか。",
            "毎週土曜日に市場へ行きます。",
            "私はお母さんと日本へ行きました。",
        ],
    }
    clips: dict[str, bytes] = {}
    for code, sentences in samples.items():
        lang = LANGUAGES[code]
        for i, text in enumerate(sentences):
            t0 = time.monotonic()
            wav = asyncio.run(tts.synthesize(text, lang, tts_speed("A2")))
            synth_ms = ms_since(t0)
            with wave.open(io.BytesIO(wav)) as w:
                audio_s = w.getnframes() / w.getframerate()
            clips.setdefault(code, wav)
            t0 = time.monotonic()
            heard = asyncio.run(stt.transcribe(wav, lang.stt_code))
            stt_ms = ms_since(t0)
            sim = similarity(text, heard, code)
            record(
                "speech",
                f"roundtrip_{code}_{i}",
                sim >= 0.8,
                synth_ms,
                audio_s=round(audio_s, 2),
                rtf=round(synth_ms / 1000 / audio_s, 2),
                stt_ms=round(stt_ms),
                similarity=round(sim, 2),
                said=text,
                heard=heard,
            )
    # Baseline: what Kokoro's built-in espeak phonemizer does with Japanese.
    kokoro = tts._kokoro
    text = samples["ja"][0]
    samples_, sr = kokoro.create(text, voice=JA.tts_voice, speed=0.85, lang="ja")
    from app.providers.tts_kokoro import pcm_float_to_wav

    heard = asyncio.run(stt.transcribe(pcm_float_to_wav(samples_, sr), "ja"))
    record(
        "speech",
        "ja_espeak_baseline",
        True,
        None,
        similarity=round(similarity(text, heard, "ja"), 2),
        heard=heard,
        note="Kokoro's default phonemizer, for comparison only",
    )
    return clips


# --------------------------------------------------------------------------- pronunciation

PRON_ES = [
    "El perro de mi hermano corre rápido por la calle.",
    "Hola, hoy hace mucho calor en la ciudad.",
    "Me llamo Cecilia y vivo cerca de la playa.",
]
PRON_JA = [
    ("おばあさんに あいました。", "obaasan ni aimashita"),
    ("ちょっと まって ください。", "chotto matte kudasai"),
    ("がっこうへ いきました。", "gakkou e ikimashita"),
    ("きってを かいました。", "kitte o kaimashita"),
]


def check_pronunciation(settings: Settings) -> None:
    """Native voices must come back clear (no false alarms); English-accented and
    targeted mistakes must be found and named."""
    from app.providers.phonemes import get_phoneme_recognizer
    from app.providers.stt_faster_whisper import FasterWhisperSTT
    from app.providers.tts_kokoro import KokoroTTS, pcm_float_to_wav
    from app.pronunciation.service import assess
    from app.providers.ja_phonemes import japanese_phonemes

    tts, stt = KokoroTTS(settings), FasterWhisperSTT(settings)
    recognizer = get_phoneme_recognizer(settings.model_copy(update={"providers": "local"}))
    kokoro = tts._kokoro
    if recognizer is None:
        record("pron", "recognizer_loaded", False, None, path=settings.phoneme_model_dir)

    def speak(phonemes: str, voice: str, lang_code: str) -> bytes:
        samples, sr = kokoro.create(phonemes, voice=voice, speed=1.0, lang=lang_code, is_phonemes=True)
        return pcm_float_to_wav(samples, sr)

    def run(name, audio, text, lang, ok_fn):
        t0 = time.monotonic()
        a = asyncio.run(assess(audio, text, lang, stt, recognizer))
        ids = [i["id"] for i in a.issues]
        record(
            "pron",
            name,
            ok_fn(a, ids),
            ms_since(t0),
            clear=f"{a.clear}/{a.total}",
            issues={i["id"]: i["words"] for i in a.issues},
            heard=a.heard,
        )
        return a

    real_issue = lambda ids: [i for i in ids if not i.endswith("_sound")]  # noqa: E731
    for text in PRON_ES:
        es_ph = kokoro.tokenizer.phonemize(text, "es")
        en_ph = kokoro.tokenizer.phonemize(text, "en-us")
        for voice in ("ef_dora", "em_alex", "em_santa"):
            run(f"es_native_{voice}_{text[:12]}", speak(es_ph, voice, "es"), text, ES,
                lambda a, ids: a.clear >= a.total - 1 and not real_issue(ids))
        for voice in ("af_heart", "am_adam"):
            run(f"es_american_{voice}_{text[:12]}", speak(en_ph, voice, "en-us"), text, ES,
                lambda a, ids: a.clear <= a.total * 0.7 and bool(real_issue(ids)))
        if "r" in text.lower():
            # Good Spanish vowels, English r only.
            only_r = es_ph.replace("ɾ", "ɹ").replace("r", "ɹ")
            run(f"es_only_r_{text[:12]}", speak(only_r, "af_heart", "en-us"), text, ES,
                lambda a, ids: "es_r" in ids)

    for text, romaji in PRON_JA:
        ph = japanese_phonemes(text)
        for voice in ("jf_alpha", "jm_kumo"):
            run(f"ja_native_{voice}_{text[:6]}", speak(ph, voice, "ja"), text, JA,
                lambda a, ids: a.clear == a.total and not ids)
        en_ph = kokoro.tokenizer.phonemize(romaji, "en-us")
        run(f"ja_american_{text[:6]}", speak(en_ph, "am_adam", "en-us"), text, JA,
            lambda a, ids: a.clear < a.total and bool(ids))
        if "ː" in ph:
            run(f"ja_no_long_vowel_{text[:6]}", speak(ph.replace("ː", ""), "jf_alpha", "ja"), text, JA,
                lambda a, ids: "ja_long_vowel" in ids)
        if "ʔ" in ph:
            run(f"ja_no_small_tsu_{text[:6]}", speak(ph.replace("ʔ", ""), "jf_alpha", "ja"), text, JA,
                lambda a, ids: "ja_small_tsu" in ids)


# --------------------------------------------------------------------------- end to end


def make_clips(settings: Settings) -> dict[str, bytes]:
    """Learner utterances for the voice test, spoken by Kokoro (no Whisper load, so
    this fits beside a running backend and LLM on a small machine)."""
    from app.providers.tts_kokoro import KokoroTTS

    tts = KokoroTTS(settings)
    lines = {"es": "Hola, ayer fui al mercado con mi hermana.", "ja": "きのう、ともだちと えいがを みました。"}
    return {
        code: asyncio.run(tts.synthesize(text, LANGUAGES[code], 1.0)) for code, text in lines.items()
    }


FOLLOW_UPS = {
    "es": [
        "Compramos frutas y pan. El vendedor fue muy simpático.",
        "Me gusta cocinar con verduras frescas. ¿Tú cocinas?",
    ],
    "ja": [
        "アクションえいがでした。とても おもしろかったです。",
        "しゅうまつは よく えいがを みます。",
    ],
}


def wav_seconds(data: bytes) -> float:
    return max(0, len(data) - 44) / (24000 * 2)  # Kokoro: 24 kHz, 16-bit mono


async def check_ws(base: str, clips: dict[str, bytes], think_s: float = 4.0) -> None:
    """A real conversation: the learner answers `think_s` after Kai stops talking,
    whether or not the previous turn's analysis has finished."""
    import websockets

    for code, level in (("es", "A2"), ("ja", "A1")):
        url = f"{base}/ws?lang={code}&level={level}&user=eval-{code}-{int(time.time())}"
        async with websockets.connect(url, max_size=None) as ws:
            inbox: asyncio.Queue = asyncio.Queue()

            async def pump() -> None:
                async for msg in ws:
                    await inbox.put((time.monotonic(), msg))

            pump_task = asyncio.create_task(pump())
            analyses: list[float] = []

            async def until(kind: str, t0: float) -> dict:
                """Collect one exchange until a message of `kind` arrives."""
                marks: dict = {"audio_s": 0.0}
                while True:
                    at, msg = await asyncio.wait_for(inbox.get(), timeout=600)
                    if isinstance(msg, bytes):
                        marks.setdefault("first_audio_at", at)
                        marks["audio_s"] += wav_seconds(msg)
                        continue
                    data = json.loads(msg)
                    t = data.get("type")
                    if t == "analysis":
                        analyses.append(at)
                        continue
                    if t == "stt":
                        marks["heard"] = data["text"]
                    elif t == "reply_delta":
                        marks.setdefault("first_text_at", at)
                    elif t in ("reply", "greeting"):
                        marks["reply"] = data["text"]
                    elif t == "error":
                        marks["error"] = data["message"]
                        return marks
                    if t == kind:
                        for k in ("first_audio_at", "first_text_at"):
                            if k in marks:
                                marks[k.replace("_at", "_ms")] = round((marks.pop(k) - t0) * 1000)
                        marks["done_at"] = at
                        return marks

            async def listen_and_think(marks: dict, t0: float) -> None:
                """Wait until Kai's audio would have finished playing, then think."""
                start = t0 + marks.get("first_audio_ms", 0) / 1000
                end = start + marks["audio_s"]
                await asyncio.sleep(max(0.0, end - time.monotonic()) + think_s)

            t0 = time.monotonic()
            g = await until("ready", t0)
            record(
                "ws",
                f"{code}_greeting",
                "error" not in g,
                g.get("first_audio_ms"),
                first_text_ms=g.get("first_text_ms"),
                reply=g.get("reply"),
            )
            await listen_and_think(g, t0)

            turns = [clips[code], *FOLLOW_UPS[code]]
            for i, utterance in enumerate(turns):
                pending = i - len(analyses)  # earlier analyses still running
                t0 = time.monotonic()
                if isinstance(utterance, bytes):
                    await ws.send(utterance)
                else:
                    await ws.send(json.dumps({"type": "user_text", "text": utterance}))
                m = await until("timing", t0)
                record(
                    "ws",
                    f"{code}_turn{i + 1}{'_voice' if isinstance(utterance, bytes) else ''}",
                    "error" not in m and m.get("first_audio_ms", 1e9) < 15000,
                    m.get("first_audio_ms"),
                    first_text_ms=m.get("first_text_ms"),
                    analyses_pending_at_send=pending,
                    heard=m.get("heard"),
                    reply=m.get("reply"),
                )
                await listen_and_think(m, t0)

            t_wait = time.monotonic()
            while len(analyses) < len(turns) and time.monotonic() - t_wait < 600:
                at, msg = await asyncio.wait_for(inbox.get(), timeout=600)
                if not isinstance(msg, bytes) and json.loads(msg).get("type") == "analysis":
                    analyses.append(at)
            record(
                "ws",
                f"{code}_all_analyses_arrived",
                len(analyses) == len(turns),
                None,
                count=len(analyses),
                extra_wait_s=round(time.monotonic() - t_wait, 1),
            )
            pump_task.cancel()


# --------------------------------------------------------------------------- main


async def run_llm(settings: Settings) -> None:
    llm = OpenAICompatLLM(settings)
    await check_thinking(settings)
    await check_conversation(llm)
    await check_analysis(llm)
    await check_goals(llm)
    await check_placement(llm)
    await check_reading(llm)
    await check_proofread(llm)
    await check_memory(llm)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", default="llm,speech", help="comma list: llm, speech, pron, ws")
    ap.add_argument("--ws", default="ws://localhost:8000", help="backend base URL for --only ws")
    ap.add_argument("--out", help="write results as JSON here")
    ap.add_argument("--think", type=float, default=4.0, help="learner pause between turns (s)")
    args = ap.parse_args()
    only = set(args.only.split(","))
    settings = Settings()
    print(f"LLM {settings.llm_model} @ {settings.llm_base_url} | Whisper {settings.stt_model}")

    if "llm" in only:
        asyncio.run(run_llm(settings))
    clips: dict[str, bytes] = {}
    if "speech" in only:
        clips = check_speech(settings)
    if "pron" in only:
        check_pronunciation(settings)
    if "ws" in only:
        asyncio.run(check_ws(args.ws, clips or make_clips(settings), args.think))

    passed = sum(r["ok"] for r in results)
    print(f"\n{passed}/{len(results)} checks passed")
    if args.out:
        Path(args.out).write_text(
            json.dumps(
                {"model": settings.llm_model, "stt": settings.stt_model, "results": results},
                ensure_ascii=False,
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
