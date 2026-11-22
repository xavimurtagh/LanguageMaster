import json
import sqlite3
from datetime import datetime, timezone

from app.models import Correction
from app.srs import scheduler

_SCHEMA = """
CREATE TABLE IF NOT EXISTS profiles (
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    level TEXT NOT NULL DEFAULT 'A1',
    summary TEXT,
    onboarded INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, language)
);
CREATE TABLE IF NOT EXISTS turns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    created_at TEXT NOT NULL,
    user_text TEXT NOT NULL,
    reply_text TEXT NOT NULL,
    corrections_json TEXT NOT NULL DEFAULT '[]',
    level_estimate TEXT,
    session_id TEXT,
    scenario TEXT
);
CREATE TABLE IF NOT EXISTS cards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    term TEXT NOT NULL,
    reading TEXT,
    meaning_en TEXT NOT NULL DEFAULT '',
    example TEXT NOT NULL DEFAULT '',
    fsrs_json TEXT NOT NULL,
    due TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (user_id, language, term)
);
"""


_MIGRATIONS = [
    "ALTER TABLE turns ADD COLUMN level_estimate TEXT",
    "ALTER TABLE turns ADD COLUMN session_id TEXT",
    "ALTER TABLE turns ADD COLUMN scenario TEXT",
    "ALTER TABLE profiles ADD COLUMN onboarded INTEGER NOT NULL DEFAULT 0",
]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Store:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        with self._conn() as conn:
            conn.executescript(_SCHEMA)
            for migration in _MIGRATIONS:  # bring older spike databases up to date
                try:
                    conn.execute(migration)
                except sqlite3.OperationalError:
                    pass  # column already exists

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # -- profile / memory ---------------------------------------------------

    def get_profile(self, user_id: str, language: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM profiles WHERE user_id=? AND language=?",
                (user_id, language),
            ).fetchone()
        return dict(row) if row else None

    def upsert_profile(
        self, user_id: str, language: str, level: str, summary: str | None = None
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO profiles (user_id, language, level, summary, updated_at)
                   VALUES (?,?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     level=excluded.level,
                     summary=COALESCE(excluded.summary, profiles.summary),
                     updated_at=excluded.updated_at""",
                (user_id, language, level, summary, _now_iso()),
            )

    def update_summary(self, user_id: str, language: str, summary: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """UPDATE profiles SET summary=?, updated_at=?
                   WHERE user_id=? AND language=?""",
                (summary, _now_iso(), user_id, language),
            )

    def complete_onboarding(
        self, user_id: str, language: str, level: str, summary: str | None
    ) -> None:
        """Onboarding (or a redo) is authoritative: it replaces level and summary."""
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO profiles (user_id, language, level, summary, onboarded,
                                         updated_at)
                   VALUES (?,?,?,?,1,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     level=excluded.level, summary=excluded.summary, onboarded=1,
                     updated_at=excluded.updated_at""",
                (user_id, language, level, summary, _now_iso()),
            )

    # -- turns --------------------------------------------------------------

    def add_turn(
        self,
        user_id: str,
        language: str,
        user_text: str,
        reply_text: str,
        corrections: list[Correction],
        level_estimate: str | None = None,
        session_id: str | None = None,
        scenario: str | None = None,
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO turns (user_id, language, created_at, user_text,
                                      reply_text, corrections_json, level_estimate,
                                      session_id, scenario)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (
                    user_id,
                    language,
                    _now_iso(),
                    user_text,
                    reply_text,
                    json.dumps([c.model_dump() for c in corrections]),
                    level_estimate,
                    session_id,
                    scenario,
                ),
            )

    def level_estimates(self, user_id: str, language: str, limit: int = 10) -> list[str]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT level_estimate FROM turns
                   WHERE user_id=? AND language=? AND level_estimate IS NOT NULL
                   ORDER BY id DESC LIMIT ?""",
                (user_id, language, limit),
            ).fetchall()
        return [r["level_estimate"] for r in rows]

    def recent_turns(
        self,
        user_id: str,
        language: str,
        limit: int = 6,
        session_id: str | None = None,
        free_chat_only: bool = False,
    ) -> list[dict]:
        """session_id scopes to one connection (a roleplay scene starts fresh);
        free_chat_only keeps roleplay lines out of free-chat history."""
        query = "SELECT user_text, reply_text FROM turns WHERE user_id=? AND language=?"
        params: list = [user_id, language]
        if session_id is not None:
            query += " AND session_id=?"
            params.append(session_id)
        if free_chat_only:
            query += " AND scenario IS NULL"
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in reversed(rows)]

    def recent_corrections(
        self, user_id: str, language: str, limit: int = 8
    ) -> list[Correction]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT corrections_json FROM turns
                   WHERE user_id=? AND language=? ORDER BY id DESC LIMIT 20""",
                (user_id, language),
            ).fetchall()
        out: list[Correction] = []
        for r in rows:
            for c in json.loads(r["corrections_json"]):
                out.append(Correction.model_validate(c))
                if len(out) >= limit:
                    return out
        return out

    # -- vocabulary cards (FSRS) -------------------------------------------

    def add_card(
        self,
        user_id: str,
        language: str,
        term: str,
        reading: str | None,
        meaning_en: str,
        example: str,
    ) -> bool:
        """Create a new FSRS card; returns False if the term already exists."""
        state = scheduler.new_card_state()
        try:
            with self._conn() as conn:
                conn.execute(
                    """INSERT INTO cards (user_id, language, term, reading, meaning_en,
                                          example, fsrs_json, due, created_at)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (
                        user_id,
                        language,
                        term,
                        reading,
                        meaning_en,
                        example,
                        json.dumps(state),
                        scheduler.due_iso(state),
                        _now_iso(),
                    ),
                )
            return True
        except sqlite3.IntegrityError:
            return False

    def due_cards(
        self,
        user_id: str,
        language: str,
        now: datetime | None = None,
        limit: int = 20,
    ) -> list[dict]:
        now_iso = (now or datetime.now(timezone.utc)).isoformat()
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT id, term, reading, meaning_en, example, due FROM cards
                   WHERE user_id=? AND language=? AND due<=? ORDER BY due LIMIT ?""",
                (user_id, language, now_iso, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def grade_card(self, card_id: int, rating: int) -> str | None:
        """Apply an FSRS review; returns the new due date, or None if unknown card."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT fsrs_json FROM cards WHERE id=?", (card_id,)
            ).fetchone()
            if row is None:
                return None
            state = scheduler.review(json.loads(row["fsrs_json"]), rating)
            due = scheduler.due_iso(state)
            conn.execute(
                "UPDATE cards SET fsrs_json=?, due=? WHERE id=?",
                (json.dumps(state), due, card_id),
            )
        return due

    def recent_cards(self, user_id: str, language: str, limit: int = 30) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT id, term, reading, meaning_en, example, due FROM cards
                   WHERE user_id=? AND language=? ORDER BY id DESC LIMIT ?""",
                (user_id, language, limit),
            ).fetchall()
        return [dict(r) for r in rows]
