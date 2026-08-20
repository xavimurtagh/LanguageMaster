import json
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.languages import LANGUAGES, LEVELS
from app.models import GradeIn
from app.providers import get_providers
from app.store import Store
from app.tutor.session import run_turn, send_greeting

STATIC_DIR = Path(__file__).parent / "static"

@asynccontextmanager
async def _lifespan(app: FastAPI):
    app.state.store = Store(settings.db_path)
    app.state.providers = get_providers(settings)
    yield


app = FastAPI(title="LanguageMaster", lifespan=_lifespan)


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
    ws: WebSocket, lang: str = "es", level: str = "A2", user: str = "default"
) -> None:
    if lang not in LANGUAGES or level not in LEVELS:
        await ws.close(code=4000)
        return
    await ws.accept()
    lang_cfg = LANGUAGES[lang]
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
    )
    try:
        await send_greeting(**common)
        while True:
            message = await ws.receive()
            if message.get("type") == "websocket.disconnect":
                break
            if message.get("bytes") is not None:
                await run_turn(stt=stt, audio=message["bytes"], **common)
            elif message.get("text") is not None:
                data = json.loads(message["text"])
                if data.get("type") == "user_text":
                    await run_turn(stt=stt, text=data.get("text", ""), **common)
    except WebSocketDisconnect:
        pass
