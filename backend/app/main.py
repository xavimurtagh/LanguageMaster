import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import settings
from app.languages import LANGUAGES, LEVELS
from app.models import GradeIn, OnboardingIn
from app.providers import get_providers
from app.store import Store
from app.tutor import onboarding
from app.tutor.level import suggest_level
from app.tutor.memory import update_profile_summary
from app.tutor.scenarios import SCENARIOS
from app.tutor.session import run_turn, send_greeting

MAX_AUDIO_BYTES = 10 * 1024 * 1024

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def _lifespan(app: FastAPI):
    app.state.store = Store(settings.db_path)
    app.state.providers = get_providers(settings)
    yield


app = FastAPI(title="LanguageMaster", lifespan=_lifespan)

# The Next.js dev server runs on :3000 and talks to this backend directly.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/review")
def review_page() -> FileResponse:
    return FileResponse(STATIC_DIR / "review.html")


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": settings.providers,
        "languages": {code: cfg.name_en for code, cfg in LANGUAGES.items()},
        "levels": LEVELS,
    }


class LevelIn(BaseModel):
    user: str = "default"
    lang: str
    level: str


@app.get("/api/profile")
def profile(user: str = "default", lang: str = "es") -> dict:
    store: Store = app.state.store
    row = store.get_profile(user, lang)
    level = row["level"] if row else "A1"
    return {
        "level": level,
        "summary": row["summary"] if row else None,
        "onboarded": bool(row and row["onboarded"]),
        "suggested_level": suggest_level(level, store.level_estimates(user, lang)),
    }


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
async def onboarding_submit(body: OnboardingIn) -> dict:
    if body.lang not in LANGUAGES:
        return {"ok": False, "error": "unknown language"}
    lang_cfg = LANGUAGES[body.lang]
    _stt, llm, _tts = app.state.providers
    can_do_level = onboarding.level_from_can_do(body.can_do)
    prompts = [p["prompt"] for p in onboarding.PROMPTS[body.lang]]
    sample_level = await onboarding.estimate_from_samples(
        llm, lang_cfg, prompts, body.answers
    )
    level = onboarding.combine_levels(can_do_level, sample_level)
    summary = onboarding.seed_summary(body.goal, body.interests)
    app.state.store.complete_onboarding(body.user, body.lang, level, summary)
    return {
        "ok": True,
        "level": level,
        "can_do_level": can_do_level,
        "sample_level": sample_level,
        "summary": summary,
    }


@app.post("/api/transcribe")
async def transcribe(request: Request, lang: str = "es") -> dict:
    if lang not in LANGUAGES:
        return {"ok": False, "error": "unknown language"}
    audio = await request.body()
    if not audio or len(audio) > MAX_AUDIO_BYTES:
        return {"ok": False, "error": "empty or oversized audio"}
    stt, _llm, _tts = app.state.providers
    text = await stt.transcribe(audio, LANGUAGES[lang].stt_code)
    return {"ok": True, "text": text}


@app.get("/api/scenarios")
def scenarios(lang: str = "es") -> dict:
    return {"scenarios": [s.to_api(lang) for s in SCENARIOS.values()]}


@app.post("/api/profile/level")
def set_level(body: LevelIn) -> dict:
    if body.lang not in LANGUAGES or body.level not in LEVELS:
        return {"ok": False, "error": "unknown language or level"}
    app.state.store.upsert_profile(body.user, body.lang, body.level)
    return {"ok": True, "level": body.level}


@app.get("/api/review/due")
def review_due(user: str = "default", lang: str = "es", limit: int = 20) -> dict:
    return {"cards": app.state.store.due_cards(user, lang, limit=limit)}


@app.post("/api/review/grade")
def review_grade(grade: GradeIn) -> dict:
    due = app.state.store.grade_card(grade.card_id, grade.rating)
    if due is None:
        return {"ok": False, "error": "unknown card"}
    return {"ok": True, "due": due}


@app.get("/api/cards/recent")
def cards_recent(user: str = "default", lang: str = "es") -> dict:
    return {"cards": app.state.store.recent_cards(user, lang)}


@app.websocket("/ws")
async def conversation_ws(
    ws: WebSocket,
    lang: str = "es",
    level: str = "A2",
    user: str = "default",
    scenario: str | None = None,
) -> None:
    if lang not in LANGUAGES or level not in LEVELS or (
        scenario and scenario not in SCENARIOS
    ):
        await ws.close(code=4000)
        return
    await ws.accept()
    lang_cfg = LANGUAGES[lang]
    scen = SCENARIOS.get(scenario) if scenario else None
    session_id = uuid.uuid4().hex
    goals_done: set[int] = set()
    stt, llm, tts = app.state.providers
    store: Store = app.state.store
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
        scenario=scen,
        session_id=session_id,
    )

    async def report_progress(analysis) -> None:
        if scen is None or analysis is None:
            return
        goals_done.update(analysis.goals_met)
        await ws.send_json(
            {
                "type": "scenario_progress",
                "goals_met": sorted(goals_done),
                "total": len(scen.goals),
                "complete": len(goals_done) == len(scen.goals),
            }
        )

    turns_done = 0
    try:
        await send_greeting(**common)
        while True:
            message = await ws.receive()
            if message.get("type") == "websocket.disconnect":
                break
            analysis = None
            if message.get("bytes") is not None:
                analysis = await run_turn(stt=stt, audio=message["bytes"], **common)
                turns_done += 1
            elif message.get("text") is not None:
                data = json.loads(message["text"])
                if data.get("type") == "user_text":
                    analysis = await run_turn(stt=stt, text=data.get("text", ""), **common)
                    turns_done += 1
            await report_progress(analysis)
    except WebSocketDisconnect:
        pass
    finally:
        # Roleplay is fiction: only free-chat sessions update the learner profile.
        if turns_done and scen is None:
            await update_profile_summary(llm, store, lang_cfg, user)
