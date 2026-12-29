import asyncio
import json
import mimetypes
import uuid
from contextlib import asynccontextmanager
from typing import Annotated, Literal
from urllib.parse import urlparse
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app import auth, billing
from app.auth import current_user, fair_use
from app.course import api as learn
from app.course import exercises
from app.config import settings
from app.languages import LANGUAGES, LEVELS, LanguageConfig, Voice, language_config, tts_speed, variant_state, variants
from app.models import GradeIn, OnboardingIn
from app.providers import get_providers
from app.store import Store
from app.pronunciation import service as pronunciation
from app.pronunciation.issues import ISSUES
from app.providers.phonemes import get_phoneme_recognizer
from app.tutor import onboarding, proofread, reading, topics
from app.tutor.level import suggest_level
from app.tutor.memory import update_profile_summary
from app.tutor.scenarios import SCENARIOS
from app.tutor.ruby import annotate
from app.tutor.session import SessionContext, run_turn, send_greeting

MAX_AUDIO_BYTES = 10 * 1024 * 1024

# The signed-in learner, from the session cookie (see app/auth.py).
User = Annotated[str, Depends(current_user)]


@asynccontextmanager
async def _lifespan(app: FastAPI):
    app.state.store = Store(settings.db_path)
    app.state.providers = get_providers(settings)
    app.state.phonemes = get_phoneme_recognizer(settings)
    app.state.analysis_gate = asyncio.Semaphore(max(1, settings.analysis_concurrency))
    if settings.auth_mode == "accounts":
        app.state.store.purge_stale_guests(settings.guest_retention_days)
    yield


app = FastAPI(title="LanguageMaster", lifespan=_lifespan)


def origin_allowed(origin: str | None, host: str | None) -> bool:
    """Same origin as this server, or an explicitly allowed one (the Next.js dev
    server). Requests without an Origin header (curl, server-to-server) pass;
    browsers always send one on cross-site requests."""
    if not origin:
        return True
    return origin in settings.allowed_origins or urlparse(origin).netloc == host


@app.middleware("http")
async def guard(request: Request, call_next):
    # Cookie sessions + SameSite=Lax already keep other sites' forms out; this
    # also refuses state-changing requests from pages on other origins.
    if request.method not in ("GET", "HEAD", "OPTIONS") and not origin_allowed(
        request.headers.get("origin"), request.headers.get("host")
    ):
        return JSONResponse({"detail": "Cross-site request refused."}, status_code=403)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
    if settings.cookie_secure:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000")
    return response


# The Next.js dev server (:3000) talks to this backend directly, with cookies.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(learn.router)
app.include_router(billing.router)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": settings.providers,
        "languages": {code: cfg.name_en for code, cfg in LANGUAGES.items()},
        "levels": LEVELS,
    }


KAI_AWAY = "Kai isn't available right now. Lessons, Review and Speak all work without Kai."


KAI_LATER = "Kai isn't ready yet. Lessons, Stories, Review and Speak are."


async def _why_no_kai(llm) -> str | None:
    if not settings.kai:
        return KAI_LATER
    return None if await llm.available() else KAI_AWAY


@app.get("/api/kai")
async def kai() -> dict:
    """Whether Kai (the language model behind Talk and stories) can answer now."""
    _stt, llm, _tts = app.state.providers
    return {"available": await _why_no_kai(llm) is None, "later": not settings.kai}


class LevelIn(BaseModel):
    lang: str
    level: str
    source: Literal["manual", "suggestion"] = "manual"


def _cfg(user: str, lang: str) -> LanguageConfig:
    """The language as this learner studies it: their variant's accent and Kai's notes."""
    return language_config(lang, app.state.store.get_variant(user, lang))


@app.get("/api/profile")
def profile(user: User, lang: str = "es") -> dict:
    store: Store = app.state.store
    row = store.get_profile(user, lang)
    level = row["level"] if row else "A1"
    return {
        "level": level,
        "summary": row["summary"] if row else None,
        "onboarded": bool(row and row["onboarded"]),
        "suggested_level": suggest_level(level, store.level_estimates(user, lang)),
        **variant_state(lang, store.get_variant(user, lang)),
    }


class VariantIn(BaseModel):
    lang: str
    variant: str


@app.put("/api/profile/variant")
def set_variant(body: VariantIn, user: User) -> dict:
    if body.variant not in {v.code for v in variants(body.lang)}:
        raise HTTPException(400, "Unknown variant for that language.")
    app.state.store.set_variant(user, body.lang, body.variant)
    return {"ok": True, "variant": body.variant}


@app.get("/api/onboarding")
def onboarding_info(lang: str = "es") -> dict:
    if lang not in LANGUAGES:
        return {"error": "unknown language"}
    return {
        "can_do": onboarding.can_do_items(),
        "prompts": onboarding.PROMPTS[lang],
        "goals": onboarding.GOALS,
    }


@app.post("/api/onboarding")
async def onboarding_submit(body: OnboardingIn, user: User) -> dict:
    if body.lang not in LANGUAGES:
        return {"ok": False, "error": "unknown language"}
    fair_use("onboarding", user)
    lang_cfg = _cfg(user, body.lang)
    _stt, llm, _tts = app.state.providers
    can_do_level = onboarding.level_from_can_do(body.can_do)
    prompts = [p["prompt"] for p in onboarding.PROMPTS[body.lang]]
    sample_level = None if await _why_no_kai(llm) else await onboarding.estimate_from_samples(
        llm, lang_cfg, prompts, body.answers
    )
    level = onboarding.combine_levels(can_do_level, sample_level)
    summary = onboarding.seed_summary(body.goal, body.interests)
    app.state.store.complete_onboarding(user, body.lang, level, summary)
    return {
        "ok": True,
        "level": level,
        "can_do_level": can_do_level,
        "sample_level": sample_level,
        "summary": summary,
    }


@app.post("/api/transcribe")
async def transcribe(request: Request, user: User, lang: str = "es") -> dict:
    if lang not in LANGUAGES:
        return {"ok": False, "error": "unknown language"}
    fair_use("transcribe", user)
    audio = await request.body()
    if not audio or len(audio) > MAX_AUDIO_BYTES:
        return {"ok": False, "error": "empty or oversized audio"}
    stt, _llm, _tts = app.state.providers
    text = await stt.transcribe(audio, LANGUAGES[lang].stt_code)
    return {"ok": True, "text": text}


# -- pronunciation coach -----------------------------------------------------


def _pron_method(lang: str) -> str:
    if lang == "ja":
        return "beats"
    return "sounds+words" if app.state.phonemes is not None else "words"


@app.post("/api/pronunciation/assess")
async def pronunciation_assess(
    request: Request, text: str, user: User, lang: str = "es"
) -> dict:
    if lang not in LANGUAGES:
        raise HTTPException(400, "Unknown language.")
    text = text.strip()
    if not text or len(text) > pronunciation.MAX_TEXT_CHARS:
        raise HTTPException(400, "Pick a sentence of up to 200 characters.")
    audio = await request.body()
    if not audio or len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(400, "Empty or oversized recording.")
    fair_use("assess", user)
    stt, _llm, _tts = app.state.providers
    result = await pronunciation.assess(audio, text, _cfg(user, lang), stt, app.state.phonemes)
    if result.total:
        app.state.store.add_pron_attempt(
            user, lang, text, result.clear, result.total, [i["id"] for i in result.issues]
        )
    return result.to_dict()


@app.get("/api/pronunciation/practice")
def pronunciation_practice(user: User, lang: str = "es") -> dict:
    if lang not in LANGUAGES:
        raise HTTPException(400, "Unknown language.")
    return pronunciation.practice(app.state.store, user, _cfg(user, lang), _pron_method(lang))


@app.get("/api/ruby")
def ruby(text: str, lang: str = "ja") -> dict:
    """Reading help for any short sentence (furigana + romaji for Japanese)."""
    return {"ruby": annotate(text[: pronunciation.MAX_TEXT_CHARS], lang)}


class SpeakIn(BaseModel):
    text: str
    lang: str = "es"
    level: str = "A2"
    slow: bool = False
    voice: Voice | None = None


@app.post("/api/speak")
async def speak(body: SpeakIn, user: User) -> Response:
    """Kai says any short sentence: the model to copy when practising."""
    _require(body.lang, body.level)
    fair_use("speak", user)
    text = body.text.strip()
    if not text or len(text) > pronunciation.MAX_TEXT_CHARS:
        raise HTTPException(400, "Pick a sentence of up to 200 characters.")
    _stt, _llm, tts = app.state.providers
    speed = 0.7 if body.slow else tts_speed(body.level)
    wav = await tts.synthesize(text, replace(_cfg(user, body.lang), voice=body.voice), speed)
    return Response(content=wav, media_type="audio/wav")


@app.get("/api/scenarios")
def scenarios(lang: str = "es") -> dict:
    return {"scenarios": [s.to_api(lang) for s in SCENARIOS.values()]}


@app.post("/api/profile/level")
def set_level(body: LevelIn, user: User) -> dict:
    if body.lang not in LANGUAGES or body.level not in LEVELS:
        return {"ok": False, "error": "unknown language or level"}
    app.state.store.upsert_profile(user, body.lang, body.level, source=body.source)
    return {"ok": True, "level": body.level}


@app.get("/api/review/due")
def review_due(user: User, lang: str = "es", limit: int = 20) -> dict:
    pictures = exercises.pictures(lang) if lang in LANGUAGES else {}
    cards = app.state.store.due_cards(user, lang, limit=limit)
    return {"cards": [{**c, "picture": pictures.get(c["term"])} for c in cards]}


@app.post("/api/review/grade")
def review_grade(grade: GradeIn, user: User) -> dict:
    due = app.state.store.grade_card(grade.card_id, grade.rating, user)
    if due is None:
        return {"ok": False, "error": "unknown card"}
    return {"ok": True, "due": due}


@app.get("/api/cards/recent")
def cards_recent(user: User, lang: str = "es") -> dict:
    return {"cards": app.state.store.recent_cards(user, lang)}


class StoryIn(BaseModel):
    lang: str
    level: str
    topic: str = ""


class AdaptIn(BaseModel):
    lang: str
    level: str
    text: str


class GlossIn(BaseModel):
    lang: str
    level: str = "A2"
    word: str
    sentence: str = ""


class CardIn(BaseModel):
    lang: str
    term: str
    reading: str | None = None
    meaning_en: str = ""
    example: str = ""


def _require(lang: str, level: str | None = None) -> None:
    if lang not in LANGUAGES:
        raise HTTPException(400, "unknown language")
    if level is not None and level not in LEVELS:
        raise HTTPException(400, "unknown level")


def _text_payload(text: dict) -> dict:
    """A stored text plus reading aids (furigana) for its paragraphs."""
    content = text["content"]
    ruby = [annotate(p, text["language"]) for p in content["paragraphs"]]
    return {
        "id": text["id"],
        "language": text["language"],
        "level": text["level"],
        "kind": text["kind"],
        "topic": text["topic"],
        "title": text["title"],
        "created_at": text["created_at"],
        **content,
        "ruby": ruby if text["language"] == "ja" else None,
    }


async def _create_text(user: str, lang: str, level: str, kind: str, topic, messages) -> dict:
    _stt, llm, _tts = app.state.providers
    if problem := await _why_no_kai(llm):
        raise HTTPException(503, problem)
    fair_use("text", user)
    result = await reading.generate(llm, messages, _cfg(user, lang))
    if result is None:
        raise HTTPException(502, "Kai couldn't write that one - please try again.")
    content = result.model_dump(exclude={"title"})
    if settings.proofread_texts:

        async def rewrite(problem: str) -> reading.Reading | None:
            note = (
                f"\n\nAn earlier draft was rejected because: {problem or 'it did not make sense'}. "
                "Write a new one in which every event follows logically."
            )
            retry = [*messages[:-1], {**messages[-1], "content": messages[-1]["content"] + note}]
            return await reading.generate(llm, retry, _cfg(user, lang))

        result, report = await proofread.review(llm, _cfg(user, lang), level, result, rewrite)
        if report.sense_ok is False:
            # Still nonsense after a rewrite: a broken text teaches nothing, so
            # it is never saved or shown (measured: one A1 Japanese draft in four).
            raise HTTPException(
                502,
                "Kai couldn't write a version that makes sense - please try again, "
                "or pick another topic.",
            )
        content = result.model_dump(exclude={"title"}) | {"proofread": report.to_dict()}
    store: Store = app.state.store
    text_id = store.add_text(user, lang, level, kind, topic, result.title, content)
    return _text_payload(store.get_text(text_id, user))


@app.post("/api/reading/story")
async def reading_story(body: StoryIn, user: User) -> dict:
    _require(body.lang, body.level)
    store: Store = app.state.store
    topic = body.topic.strip()[: reading.MAX_TOPIC_CHARS] or topics.daily_topic(
        user, datetime.now(timezone.utc).date()
    )
    profile = store.get_profile(user, body.lang)
    messages = reading.build_story_messages(
        _cfg(user, body.lang),
        body.level,
        topic,
        store.practice_terms(user, body.lang),
        profile["summary"] if profile else None,
    )
    return await _create_text(user, body.lang, body.level, "story", topic, messages)


@app.post("/api/reading/adapt")
async def reading_adapt(body: AdaptIn, user: User) -> dict:
    _require(body.lang, body.level)
    source = body.text.strip()
    if len(source) < 20:
        raise HTTPException(400, "Paste a little more text (at least a sentence or two).")
    messages = reading.build_adapt_messages(_cfg(user, body.lang), body.level, source)
    return await _create_text(user, body.lang, body.level, "adapted", None, messages)


@app.get("/api/reading")
def reading_list(user: User, lang: str = "es") -> dict:
    _require(lang)
    return {"texts": app.state.store.list_texts(user, lang)}


@app.get("/api/reading/{text_id}")
def reading_get(text_id: int, user: User) -> dict:
    text = app.state.store.get_text(text_id, user)
    if text is None:
        raise HTTPException(404, "text not found")
    return _text_payload(text)


@app.get("/api/reading/{text_id}/audio")
async def reading_audio(text_id: int, user: User, p: int = 0) -> Response:
    text = app.state.store.get_text(text_id, user)
    if text is None:
        raise HTTPException(404, "text not found")
    paragraphs = text["content"]["paragraphs"]
    if not 0 <= p < len(paragraphs):
        raise HTTPException(404, "paragraph not found")
    _stt, _llm, tts = app.state.providers
    wav = await tts.synthesize(
        paragraphs[p], _cfg(user, text["language"]), tts_speed(text["level"])
    )
    return Response(content=wav, media_type="audio/wav")


@app.post("/api/gloss")
async def gloss_word(body: GlossIn, user: User) -> dict:
    _require(body.lang, body.level)
    fair_use("gloss", user)
    word = body.word.strip()
    if not word or len(word) > 60:
        raise HTTPException(400, "pick a single word or short phrase")
    _stt, llm, _tts = app.state.providers
    result = await reading.gloss(llm, _cfg(user, body.lang), body.level, word, body.sentence)
    if result is None:
        raise HTTPException(502, "Couldn't look that up - please try again.")
    return result.model_dump()


@app.post("/api/cards")
def add_card(body: CardIn, user: User) -> dict:
    _require(body.lang)
    term = body.term.strip()
    if not term:
        raise HTTPException(400, "term is required")
    added = app.state.store.add_card(
        user, body.lang, term, body.reading, body.meaning_en, body.example
    )
    return {"ok": True, "added": added}


def _local_today(tz: int) -> date:
    return (datetime.now(timezone.utc) + timedelta(minutes=tz)).date()


@app.get("/api/topics")
def daily_topics(user: User, tz: int = 0) -> dict:
    today = _local_today(tz)
    return {
        "daily": topics.daily_topic(user, today),
        "suggestions": topics.topic_suggestions(user, today),
    }


@app.get("/api/progress")
def progress(user: User, lang: str = "es", tz: int = 0) -> dict:
    _require(lang)
    if not -14 * 60 <= tz <= 14 * 60:
        raise HTTPException(400, "tz must be minutes east of UTC")
    data = app.state.store.progress(user, lang, tz_offset_minutes=tz)
    pron = app.state.store.pron_summary(user, lang)
    pron["issues"] = [
        {**i, "title": ISSUES[i["id"]].title}
        for i in pron["issues"]
        if i["id"] in ISSUES and ISSUES[i["id"]].drills
    ][:4]
    data["pronunciation"] = pron
    return data


@app.delete("/api/account")
def delete_account(user: User, response: Response) -> dict:
    """Erase everything: learning data in every language, and (with accounts)
    the account itself and its sessions."""
    store: Store = app.state.store
    if settings.auth_mode == "single":
        return {"ok": True, "deleted": store.delete_user(user)}
    deleted = store.delete_account(user)
    response.delete_cookie(auth.COOKIE, path="/")
    return {"ok": True, "deleted": deleted}


_TURN_LIMIT = "You've reached today's fair-use limit for conversation - it resets tomorrow."


def _turn_allowed(user: str) -> bool:
    try:
        fair_use("turn", user)
    except HTTPException:
        return False
    return True


@app.websocket("/ws")
async def conversation_ws(
    ws: WebSocket,
    lang: str = "es",
    level: str = "A2",
    scenario: str | None = None,
    text_id: int | None = None,
    topic: str | None = None,
) -> None:
    store: Store = app.state.store
    # Browsers send cookies with WebSocket handshakes from any page, so check
    # the page's origin as well as the session.
    if not origin_allowed(ws.headers.get("origin"), ws.headers.get("host")):
        await ws.close(code=4403)
        return
    user = auth.session_user(ws)
    if user is None:
        await ws.close(code=4401)
        return
    text = store.get_text(text_id, user) if text_id is not None else None
    if (
        lang not in LANGUAGES
        or level not in LEVELS
        or (scenario and scenario not in SCENARIOS)
        or (text_id is not None and (text is None or text["language"] != lang))
    ):
        await ws.close(code=4000)
        return
    await ws.accept()
    lang_cfg = _cfg(user, lang)
    scen = SCENARIOS.get(scenario) if scenario else None
    ctx = SessionContext(
        scenario=scen,
        session_id=uuid.uuid4().hex,
        discussion=reading.discussion_context(text) if text else None,
        topic=(topic or "").strip()[: reading.MAX_TOPIC_CHARS] or None,
    )
    goals_done: set[int] = set()
    stt, llm, tts = app.state.providers
    if problem := await _why_no_kai(llm):
        await ws.send_json({"type": "error", "message": problem})
        await ws.close()
        return
    store.upsert_profile(user, lang, level)

    common = dict(
        send_json=ws.send_json,
        send_bytes=ws.send_bytes,
        llm=llm,
        tts=tts,
        store=store,
        lang=lang_cfg,
        level=level,
        user_id=user,
        ctx=ctx,
    )

    async def report_progress(analysis) -> None:
        if scen is None or analysis is None:
            return
        was_complete = len(goals_done) == len(scen.goals)
        goals_done.update(analysis.goals_met)
        complete = len(goals_done) == len(scen.goals)
        if complete and not was_complete:
            store.record_mission(user, lang, scen.id)
        await ws.send_json(
            {
                "type": "scenario_progress",
                "goals_met": sorted(goals_done),
                "total": len(scen.goals),
                "complete": complete,
            }
        )

    pending: set[asyncio.Task] = set()

    def follow_up(analysis_task: asyncio.Task | None) -> None:
        """Mission progress waits for the analysis; listening must not."""
        if analysis_task is None:
            return

        async def run() -> None:
            analysis = await analysis_task
            try:
                await report_progress(analysis)
            except Exception:
                pass  # socket closed meanwhile; the mission is recorded regardless

        task = asyncio.create_task(run())
        pending.add(task)
        task.add_done_callback(pending.discard)

    turns_done = 0
    try:
        await send_greeting(**common)
        while True:
            message = await ws.receive()
            if message.get("type") == "websocket.disconnect":
                break
            if message.get("bytes") is not None:
                audio = message["bytes"]
                if len(audio) > MAX_AUDIO_BYTES:
                    await ws.send_json({"type": "error", "message": "That clip is too long."})
                    continue
                if not _turn_allowed(user):
                    await ws.send_json({"type": "error", "message": _TURN_LIMIT})
                    continue
                follow_up(
                    await run_turn(
                        stt=stt,
                        audio=audio,
                        analysis_parallel=settings.analysis_parallel,
                        analysis_gate=app.state.analysis_gate,
                        **common,
                    )
                )
                turns_done += 1
            elif message.get("text") is not None:
                try:
                    data = json.loads(message["text"])
                except json.JSONDecodeError:
                    continue  # ignore malformed frames rather than dropping the session
                if isinstance(data, dict) and data.get("type") == "user_text":
                    if not _turn_allowed(user):
                        await ws.send_json({"type": "error", "message": _TURN_LIMIT})
                        continue
                    follow_up(
                        await run_turn(
                            stt=stt,
                            text=str(data.get("text", "")),
                            analysis_parallel=settings.analysis_parallel,
                            analysis_gate=app.state.analysis_gate,
                            **common,
                        )
                    )
                    turns_done += 1
    except WebSocketDisconnect:
        pass
    finally:
        # Let in-flight analyses land (cards, corrections, missions) before the
        # profile summary reads the session.
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        # Roleplay is fiction: only free-chat sessions update the learner profile.
        if turns_done and scen is None:
            await update_profile_summary(llm, store, lang_cfg, user)


# -- the web app itself --------------------------------------------------------
# Production serves the built frontend (Next.js static export) from here, so the
# pages, API and WebSocket share one origin and the session cookie just works.
if settings.frontend_dir:
    # Python takes file types from the Windows registry, which often calls .js plain
    # text; with "nosniff" the browser then refuses to run the page.
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    app.mount("/", StaticFiles(directory=settings.frontend_dir, html=True), name="frontend")
else:

    @app.get("/", response_class=HTMLResponse)
    def api_root() -> str:
        return (
            "<!doctype html><title>LanguageMaster API</title>"
            "<p>The LanguageMaster API is running. Open the web app with "
            "<code>npm run dev</code> in <code>frontend/</code>, or build it and set "
            "<code>LM_FRONTEND_DIR</code> to serve it from here.</p>"
        )
