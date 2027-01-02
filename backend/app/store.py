import json
import sqlite3
import uuid
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone

from app import card_media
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
CREATE TABLE IF NOT EXISTS reviews (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    card_id INTEGER NOT NULL,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    rating INTEGER NOT NULL,
    reviewed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS texts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    level TEXT NOT NULL,
    kind TEXT NOT NULL,
    topic TEXT,
    title TEXT NOT NULL,
    content_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS missions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    scenario TEXT NOT NULL,
    completed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS level_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    level TEXT NOT NULL,
    source TEXT NOT NULL,
    changed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    username TEXT UNIQUE,              -- NULL for guest accounts
    password_hash TEXT,
    recovery_hash TEXT,
    created_at TEXT NOT NULL,
    last_seen TEXT NOT NULL            -- a date, not a timestamp: enough to tidy up
);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,       -- only a hash of the cookie is stored
    user_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions (user_id);
-- Paid plans, one row per course (a bundle writes one per course). Kept apart from
-- learning data: "delete my data" leaves a subscription alone; deleting the account
-- removes it. `ref` is the payment provider's subscription id; `source_at` its
-- last update time, so webhooks that arrive out of order can't undo a newer state.
CREATE TABLE IF NOT EXISTS entitlements (
    user_id TEXT NOT NULL,
    course TEXT NOT NULL,
    plan TEXT NOT NULL,
    expires_at TEXT NOT NULL,
    ref TEXT NOT NULL,
    source_at TEXT NOT NULL,
    PRIMARY KEY (user_id, course)
);
-- Webhook deliveries already handled (providers retry and may send twice).
CREATE TABLE IF NOT EXISTS billing_events (
    event_id TEXT PRIMARY KEY,
    received_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS course_settings (
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    variant TEXT,
    gift_unit TEXT,                    -- the free unit of a learner placed past the free ones, once used
    goal TEXT,                         -- why they learn: course/goals.py
    pace TEXT,                         -- new review cards a day: course/deck.py
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, language)
);
CREATE TABLE IF NOT EXISTS pron_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    text TEXT NOT NULL,
    clear INTEGER NOT NULL,
    total INTEGER NOT NULL,
    issues_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_pron_user ON pron_attempts (user_id, language, id);
CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    item TEXT NOT NULL,                -- "es-01/words1", "kana/h3"
    correct INTEGER NOT NULL,
    total INTEGER NOT NULL,
    completed_at TEXT NOT NULL,
    helped INTEGER                     -- lines of its scene they needed explained; NULL: no scene, or not known
);
CREATE TABLE IF NOT EXISTS listens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    talk TEXT NOT NULL,                -- course/talks.py: "es-01/words1", "story/es-s1"
    seconds REAL NOT NULL,
    helped INTEGER NOT NULL,           -- lines they stopped at to have them explained
    heard_at TEXT NOT NULL             -- to the end; one they skip isn't kept
);
CREATE INDEX IF NOT EXISTS idx_listens_user ON listens (user_id, language, talk);
-- Units and kana sets the learner knew already, by the placement test (or their own word).
CREATE TABLE IF NOT EXISTS known_items (
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    item TEXT NOT NULL,                -- "es-01", "h3"
    PRIMARY KEY (user_id, language, item)
);
-- Lessons the learner chose to pass over; they stay open and can be brought back.
CREATE TABLE IF NOT EXISTS skipped (
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    item TEXT NOT NULL,                -- "es-05/words1", "kana/h3"
    PRIMARY KEY (user_id, language, item)
);
CREATE INDEX IF NOT EXISTS idx_lessons_user ON lessons (user_id, language, item);
CREATE INDEX IF NOT EXISTS idx_turns_user ON turns (user_id, language, id);
CREATE TABLE IF NOT EXISTS decks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    language TEXT NOT NULL,
    name TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cards_due ON cards (user_id, language, due);
CREATE INDEX IF NOT EXISTS idx_reviews_user ON reviews (user_id, language, reviewed_at);
CREATE INDEX IF NOT EXISTS idx_reviews_card ON reviews (card_id);
"""

_MIGRATIONS = [
    "ALTER TABLE cards ADD COLUMN term_key TEXT",
    "ALTER TABLE turns ADD COLUMN level_estimate TEXT",
    "ALTER TABLE turns ADD COLUMN session_id TEXT",
    "ALTER TABLE turns ADD COLUMN scenario TEXT",
    "ALTER TABLE profiles ADD COLUMN onboarded INTEGER NOT NULL DEFAULT 0",
    "ALTER TABLE course_settings ADD COLUMN gift_unit TEXT",
    "ALTER TABLE course_settings ADD COLUMN goal TEXT",
    # Cards from the learner's own Anki deck, let in a few a day (see Store.let_in).
    "ALTER TABLE cards ADD COLUMN deck_id INTEGER",
    "ALTER TABLE cards ADD COLUMN image TEXT",
    "ALTER TABLE cards ADD COLUMN sound TEXT",
    "ALTER TABLE cards ADD COLUMN feed TEXT",  # "new" or "known", until its first review here
    "ALTER TABLE cards ADD COLUMN let_in_at TEXT",
    "ALTER TABLE lessons ADD COLUMN helped INTEGER",
    "ALTER TABLE cards ADD COLUMN phrase TEXT",  # the id of a phrase card (course/phrases.py)
    "ALTER TABLE cards ADD COLUMN phrase_at TEXT",  # when it was first met
    "ALTER TABLE course_settings ADD COLUMN pace TEXT",
    "ALTER TABLE cards ADD COLUMN given_at TEXT",  # when the course gave it, a few a day (see Store.give)
    "ALTER TABLE course_settings ADD COLUMN placed_at TEXT",  # when they last chose where to start
]

_USER_TABLES = [
    "profiles", "turns", "cards", "reviews", "texts", "missions", "level_history", "pron_attempts",
    "lessons", "listens", "course_settings", "known_items", "skipped", "decks",
]

# Imported cards due now, let in per day: new ones, and ones Anki had already taught. A deck
# of thousands must not become a day of thousands.
FEED = {"new": 10, "known": 20}
FEED_REST = timedelta(hours=18)  # between two lots; a day, for someone who reviews a bit earlier than yesterday
# With this many cards already due, the course gives no new ones: first the old ones, in peace.
ENOUGH = 40
LEARN_AHEAD = timedelta(minutes=20)  # a card still being learned may come back this much early
WAITING = "9999-12-31T00:00:00+00:00"  # `due` of a card not let in yet

FSRS_STATE_REVIEW = 2  # py-fsrs State.Review: the card has graduated from learning

# Leading articles ignored when deciding whether two terms are the same card:
# "el vendedor" (with the gender cue we want learners to see) == "vendedor".
_ARTICLES = {"es": ("el ", "la ", "los ", "las ", "un ", "una ", "unos ", "unas ")}


def term_key(term: str, language: str) -> str:
    key = " ".join(term.lower().split())
    for article in _ARTICLES.get(language, ()):
        if key.startswith(article) and len(key) > len(article):
            return key[len(article):]
    return key


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _local_date(iso: str, tz_offset_minutes: int) -> date:
    return (datetime.fromisoformat(iso) + timedelta(minutes=tz_offset_minutes)).date()


class Store:
    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        with self._conn() as conn:
            # WAL: readers don't block the writer, so many learners can use one file.
            if db_path != ":memory:":
                conn.execute("PRAGMA journal_mode=WAL")
            conn.executescript(_SCHEMA)
            for migration in _MIGRATIONS:  # bring older spike databases up to date
                try:
                    conn.execute(migration)
                except sqlite3.OperationalError:
                    pass  # column already exists
            for row in conn.execute(
                "SELECT id, term, language FROM cards WHERE term_key IS NULL"
            ).fetchall():
                conn.execute(
                    "UPDATE cards SET term_key=? WHERE id=?",
                    (term_key(row["term"], row["language"]), row["id"]),
                )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_cards_key ON cards (user_id, language, term_key)"
            )

    @contextmanager
    def _conn(self):
        conn = sqlite3.connect(self._db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 10000")
        try:
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()

    # -- profile / memory ---------------------------------------------------

    def get_profile(self, user_id: str, language: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM profiles WHERE user_id=? AND language=?",
                (user_id, language),
            ).fetchone()
        return dict(row) if row else None

    def upsert_profile(
        self,
        user_id: str,
        language: str,
        level: str,
        summary: str | None = None,
        source: str = "manual",
    ) -> None:
        with self._conn() as conn:
            current = conn.execute(
                "SELECT level FROM profiles WHERE user_id=? AND language=?",
                (user_id, language),
            ).fetchone()
            conn.execute(
                """INSERT INTO profiles (user_id, language, level, summary, updated_at)
                   VALUES (?,?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     level=excluded.level,
                     summary=COALESCE(excluded.summary, profiles.summary),
                     updated_at=excluded.updated_at""",
                (user_id, language, level, summary, _now_iso()),
            )
            if current is None or current["level"] != level:
                self._log_level(conn, user_id, language, level, source)

    def get_variant(self, user_id: str, language: str) -> str | None:
        """The learner's chosen variant (e.g. "es-ES"), or None if they haven't chosen."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT variant FROM course_settings WHERE user_id=? AND language=?",
                (user_id, language),
            ).fetchone()
        return row["variant"] if row else None

    def set_variant(self, user_id: str, language: str, variant: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO course_settings (user_id, language, variant, updated_at)
                   VALUES (?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     variant=excluded.variant, updated_at=excluded.updated_at""",
                (user_id, language, variant, _now_iso()),
            )

    def get_goal(self, user_id: str, language: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT goal FROM course_settings WHERE user_id=? AND language=?", (user_id, language)
            ).fetchone()
        return row["goal"] if row else None

    def set_goal(self, user_id: str, language: str, goal: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO course_settings (user_id, language, goal, updated_at)
                   VALUES (?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     goal=excluded.goal, updated_at=excluded.updated_at""",
                (user_id, language, goal, _now_iso()),
            )

    def used_gift(self, user_id: str, language: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT gift_unit FROM course_settings WHERE user_id=? AND language=?",
                (user_id, language),
            ).fetchone()
        return row["gift_unit"] if row else None

    def use_gift(self, user_id: str, language: str, unit_id: str) -> None:
        """One per course: the first one used stays."""
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO course_settings (user_id, language, gift_unit, updated_at)
                   VALUES (?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     gift_unit=COALESCE(course_settings.gift_unit, excluded.gift_unit)""",
                (user_id, language, unit_id, _now_iso()),
            )

    def update_summary(self, user_id: str, language: str, summary: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """UPDATE profiles SET summary=?, updated_at=?
                   WHERE user_id=? AND language=?""",
                (summary, _now_iso(), user_id, language),
            )

    def complete_onboarding(
        self, user_id: str, language: str, level: str, summary: str | None = None
    ) -> None:
        """The placement test (or a redo) decides the level. What is known about the
        learner stays, unless there is a new `summary`."""
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO profiles (user_id, language, level, summary, onboarded,
                                         updated_at)
                   VALUES (?,?,?,?,1,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET
                     level=excluded.level,
                     summary=COALESCE(excluded.summary, profiles.summary), onboarded=1,
                     updated_at=excluded.updated_at""",
                (user_id, language, level, summary, _now_iso()),
            )
            self._log_level(conn, user_id, language, level, "placement")

    @staticmethod
    def _log_level(conn, user_id: str, language: str, level: str, source: str) -> None:
        conn.execute(
            """INSERT INTO level_history (user_id, language, level, source, changed_at)
               VALUES (?,?,?,?,?)""",
            (user_id, language, level, source, _now_iso()),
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
    ) -> int:
        with self._conn() as conn:
            cur = conn.execute(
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
            return cur.lastrowid

    def set_turn_analysis(
        self, turn_id: int, corrections: list[Correction], level_estimate: str | None
    ) -> None:
        """Fill in a turn's analysis, which finishes after the turn itself is stored."""
        with self._conn() as conn:
            conn.execute(
                "UPDATE turns SET corrections_json = ?, level_estimate = ? WHERE id = ?",
                (json.dumps([c.model_dump() for c in corrections]), level_estimate, turn_id),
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

    def _recent_correction_rows(self, conn, user_id: str, language: str, turns: int):
        return conn.execute(
            """SELECT corrections_json FROM turns
               WHERE user_id=? AND language=? ORDER BY id DESC LIMIT ?""",
            (user_id, language, turns),
        ).fetchall()

    def recent_corrections(
        self, user_id: str, language: str, limit: int = 8
    ) -> list[Correction]:
        with self._conn() as conn:
            rows = self._recent_correction_rows(conn, user_id, language, 20)
        out: list[Correction] = []
        for r in rows:
            for c in json.loads(r["corrections_json"]):
                out.append(Correction.model_validate(c))
                if len(out) >= limit:
                    return out
        return out

    def error_focus(
        self, user_id: str, language: str, turns: int = 100, top: int = 4
    ) -> list[dict]:
        """Recurring error types, most frequent first, each with recent examples.
        'other' is excluded: it is a catch-all, not something to practise."""
        with self._conn() as conn:
            rows = self._recent_correction_rows(conn, user_id, language, turns)
        counts: Counter[str] = Counter()
        examples: dict[str, list[dict]] = defaultdict(list)
        for r in rows:  # newest first, so examples are the most recent ones
            for c in json.loads(r["corrections_json"]):
                kind = c.get("error_type") or "other"
                if kind == "other":
                    continue
                counts[kind] += 1
                example = {"original": c.get("original", ""), "corrected": c.get("corrected", "")}
                if len(examples[kind]) < 2 and example not in examples[kind]:
                    examples[kind].append(example)
        return [
            {"error_type": kind, "count": n, "examples": examples[kind]}
            for kind, n in counts.most_common(top)
        ]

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
        """Create a new FSRS card; returns False if the deck already has this term
        (compared without leading articles: el vendedor == vendedor). One still waiting
        from an imported deck comes into review now: the learner has just asked for it."""
        state = scheduler.new_card_state()
        key = term_key(term, language)
        try:
            with self._conn() as conn:
                exists = conn.execute(
                    "SELECT id, due FROM cards WHERE user_id=? AND language=? AND term_key=?",
                    (user_id, language, key),
                ).fetchone()
                if exists:
                    if exists["due"] == WAITING:
                        conn.execute("UPDATE cards SET due=?, feed=NULL WHERE id=?", (_now_iso(), exists["id"]))
                        return True
                    return False
                conn.execute(
                    """INSERT INTO cards (user_id, language, term, term_key, reading,
                                          meaning_en, example, fsrs_json, due, created_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?)""",
                    (
                        user_id,
                        language,
                        term,
                        key,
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
        ahead: bool = False,
    ) -> list[dict]:
        """The cards to review now, with how each has gone so far (`knew`: times remembered, `last`:
        the latest grade). `ahead`: instead, the course's own cards still being learned today."""
        now = now or datetime.now(timezone.utc)
        until = now + LEARN_AHEAD if ahead else now
        with self._conn() as conn:
            rows = conn.execute(
                f"""SELECT id, term, reading, meaning_en, example, due, image, sound, deck_id, phrase,
                          (SELECT count(*) FROM reviews r WHERE r.card_id=cards.id AND r.rating>=3) AS knew,
                          (SELECT rating FROM reviews r WHERE r.card_id=cards.id ORDER BY r.id DESC LIMIT 1) AS last
                   FROM cards WHERE user_id=? AND language=? AND due<=?
                   {"AND deck_id IS NULL AND json_extract(fsrs_json, '$.state')<>?" if ahead else ""}
                   ORDER BY due, id LIMIT ?""",
                (user_id, language, until.isoformat(), *([FSRS_STATE_REVIEW] if ahead else []), limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def due_count(self, user_id: str, language: str) -> int:
        with self._conn() as conn:
            return conn.execute(
                "SELECT count(*) FROM cards WHERE user_id=? AND language=? AND due<=?", (user_id, language, _now_iso())
            ).fetchone()[0]

    def keep_phrase(self, user_id: str, language: str, phrase_id: str, text: str, en: str) -> None:
        """Put a phrase the learner has met into review. If the deck has the same words already
        (a line kept from a story), that card becomes the phrase and keeps its dates."""
        self.add_card(user_id, language, text, None, en, "")
        with self._conn() as conn:
            conn.execute(
                """UPDATE cards SET phrase=?, phrase_at=? WHERE user_id=? AND language=? AND term_key=? AND phrase IS NULL""",
                (phrase_id, _now_iso(), user_id, language, term_key(text, language)),
            )

    def kept_phrases(self, user_id: str, language: str, since: datetime) -> tuple[set[str], int]:
        """The phrases met so far, and how many of them since `since`."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT phrase, phrase_at FROM cards WHERE user_id=? AND language=? AND phrase IS NOT NULL",
                (user_id, language),
            ).fetchall()
        return {r["phrase"] for r in rows}, sum(datetime.fromisoformat(r["phrase_at"]) >= since for r in rows)

    def grade_card(self, card_id: int, rating: int, user_id: str, ago: float | None = None) -> str | None:
        """Apply an FSRS review; returns the new due date, or None if the card
        doesn't exist or belongs to someone else. `ago`: seconds since it was answered, for a card answered
        without a connection. Sent twice, or answered again elsewhere since, it changes nothing."""
        at = datetime.now(timezone.utc) - timedelta(seconds=ago or 0)
        with self._conn() as conn:
            if ago is not None:
                conn.execute("BEGIN IMMEDIATE")  # the same answers sent by two pages at once
            row = conn.execute(
                "SELECT fsrs_json, due, user_id, language FROM cards WHERE id=? AND user_id=?",
                (card_id, user_id),
            ).fetchone()
            if row is None:
                return None
            # A forgotten card comes back after a minute at the soonest: nearer than this it is the same answer.
            if ago is not None and conn.execute("SELECT 1 FROM reviews WHERE card_id=? AND reviewed_at>=?",
                                                (card_id, (at - timedelta(seconds=20)).isoformat())).fetchone():
                return row["due"]
            state = scheduler.review(json.loads(row["fsrs_json"]), rating, at)
            due = scheduler.due_iso(state)
            conn.execute(
                "UPDATE cards SET fsrs_json=?, due=?, feed=NULL WHERE id=?",
                (json.dumps(state), due, card_id),
            )
            conn.execute(
                """INSERT INTO reviews (card_id, user_id, language, rating, reviewed_at)
                   VALUES (?,?,?,?,?)""",
                (card_id, row["user_id"], row["language"], rating, at.isoformat()),
            )
        return due

    def recent_cards(self, user_id: str, language: str, limit: int = 30) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT id, term, reading, meaning_en, example, due FROM cards
                   WHERE user_id=? AND language=? AND due<? ORDER BY id DESC LIMIT ?""",
                (user_id, language, WAITING, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    # -- cards from the course -------------------------------------------------

    def give(
        self, user_id: str, language: str, cards: list[tuple[str, str | None, str, str]], per_day: int,
        more: int = 0, now: datetime | None = None,
    ) -> int:
        """Today's new cards from the course: the first of `cards` (term, reading, meaning, example)
        they don't have, once a day, and fewer when some of their own are still unseen.
        `more`: the learner asked for that many now."""
        now = now or datetime.now(timezone.utc)
        args = (user_id, language)
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")  # two pages at once must not each give a day's worth
            if not more:
                last = conn.execute("SELECT max(given_at) FROM cards WHERE user_id=? AND language=?", args).fetchone()[0]
                if last and datetime.fromisoformat(last) > now - FEED_REST:
                    return 0
                due, unseen = conn.execute(
                    """SELECT count(*), coalesce(sum(deck_id IS NULL AND phrase IS NULL
                                AND NOT EXISTS (SELECT 1 FROM reviews r WHERE r.card_id=cards.id)), 0)
                       FROM cards WHERE user_id=? AND language=? AND due<=?""", (*args, now.isoformat()),
                ).fetchone()
                if due >= ENOUGH:
                    return 0
            room = more or max(0, per_day - unseen)
            have = {r[0] for r in conn.execute("SELECT term_key FROM cards WHERE user_id=? AND language=?", args)}
            rows, blank = [], scheduler.new_card_state()  # one for all: py-fsrs waits a millisecond for each new id
            for term, reading, meaning, example in cards:
                if len(rows) >= room:
                    break
                key = term_key(term, language)
                if key in have:
                    continue
                have.add(key)
                state = {**blank, "card_id": blank["card_id"] + len(rows), "due": now.isoformat()}
                rows.append((user_id, language, term, key, reading, meaning, example, json.dumps(state),
                             now.isoformat(), now.isoformat(), now.isoformat()))
            conn.executemany(
                """INSERT OR IGNORE INTO cards (user_id, language, term, term_key, reading, meaning_en, example,
                                      fsrs_json, due, created_at, given_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                rows,
            )
        return len(rows)

    def learned(self, user_id: str, language: str) -> list[dict]:
        """Every card that isn't from their own deck and has been answered: its text and how it went."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT c.term, sum(r.rating>=3) AS knew,
                          (SELECT rating FROM reviews l WHERE l.card_id=c.id ORDER BY l.id DESC LIMIT 1) AS last
                   FROM cards c JOIN reviews r ON r.card_id=c.id
                   WHERE c.user_id=? AND c.language=? AND c.deck_id IS NULL GROUP BY c.id ORDER BY max(r.id) DESC""",
                (user_id, language),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_pace(self, user_id: str, language: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT pace FROM course_settings WHERE user_id=? AND language=?", (user_id, language)
            ).fetchone()
        return row["pace"] if row else None

    def set_pace(self, user_id: str, language: str, pace: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO course_settings (user_id, language, pace, updated_at) VALUES (?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET pace=excluded.pace, updated_at=excluded.updated_at""",
                (user_id, language, pace, _now_iso()),
            )

    # -- the learner's own Anki decks ----------------------------------------

    def term_keys(self, user_id: str, language: str) -> set[str]:
        with self._conn() as conn:
            rows = conn.execute("SELECT term_key FROM cards WHERE user_id=? AND language=?", (user_id, language))
            return {r["term_key"] for r in rows}

    def add_deck(self, user_id: str, language: str, name: str, cards: list[dict]) -> tuple[int, int]:
        """Add a whole deck; returns its id and how many cards were new. Cards wait until `let_in`,
        except those whose own date (`due`, from Anki) is still to come."""
        now = _now_iso()
        with self._conn() as conn:
            deck_id = conn.execute(
                "INSERT INTO decks (user_id, language, name, created_at) VALUES (?,?,?,?)",
                (user_id, language, name, now),
            ).lastrowid
            have = {
                r["term_key"]
                for r in conn.execute(
                    "SELECT term_key FROM cards WHERE user_id=? AND language=?", (user_id, language)
                )
            }
            rows = []
            blank = scheduler.new_card_state()  # one for all: py-fsrs waits a millisecond for each new id
            for n, c in enumerate(cards):
                key = term_key(c["term"], language)
                if key in have:
                    continue
                have.add(key)
                state = c["state"] or {**blank, "card_id": blank["card_id"] + n}
                later = c["state"] is not None and scheduler.due_iso(state) > now
                rows.append((
                    user_id, language, c["term"], key, c["reading"], c["meaning_en"], c["example"],
                    json.dumps(state), scheduler.due_iso(state) if later else WAITING, now, deck_id,
                    c["image"], c["sound"], None if later else "known" if c["state"] else "new",
                ))
            conn.executemany(
                """INSERT OR IGNORE INTO cards (user_id, language, term, term_key, reading, meaning_en, example,
                                      fsrs_json, due, created_at, deck_id, image, sound, feed)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                rows,
            )
            added = conn.execute("SELECT count(*) FROM cards WHERE deck_id=?", (deck_id,)).fetchone()[0]
            if not added:
                conn.execute("DELETE FROM decks WHERE id=?", (deck_id,))
        return deck_id, added

    def let_in(self, user_id: str, language: str, more: bool = False, now: datetime | None = None) -> int:
        """Let today's imported cards into review: once a day, and only as many as were
        reviewed since, so a week away doesn't pile them up. `more`: the learner asked for more."""
        now = now or datetime.now(timezone.utc)
        args = (user_id, language)
        count = 0
        with self._conn() as conn:
            waiting = conn.execute(
                "SELECT 1 FROM cards WHERE user_id=? AND language=? AND due=? LIMIT 1", (*args, WAITING)
            ).fetchone()
            if waiting is None:
                return 0
            conn.execute("BEGIN IMMEDIATE")  # two pages at once must not each let in a day's worth
            last = conn.execute(
                "SELECT max(let_in_at) FROM cards WHERE user_id=? AND language=?", args
            ).fetchone()[0]
            if not more and last and datetime.fromisoformat(last) > now - FEED_REST:
                return 0
            for feed, per_day in FEED.items():
                unseen = 0
                if not more:
                    unseen = conn.execute(
                        "SELECT count(*) FROM cards WHERE user_id=? AND language=? AND feed=? AND due<?",
                        (*args, feed, WAITING),
                    ).fetchone()[0]
                count += conn.execute(
                    """UPDATE cards SET due=?, let_in_at=? WHERE id IN (
                         SELECT id FROM cards WHERE user_id=? AND language=? AND feed=? AND due=?
                         ORDER BY id LIMIT ?)""",
                    (now.isoformat(), now.isoformat(), *args, feed, WAITING, max(0, per_day - unseen)),
                ).rowcount
        return count

    def decks(self, user_id: str, language: str) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT d.id, d.name, d.created_at, count(c.id) AS cards, coalesce(sum(c.due=?), 0) AS waiting
                   FROM decks d LEFT JOIN cards c ON c.deck_id=d.id AND c.user_id=d.user_id
                   WHERE d.user_id=? AND d.language=? GROUP BY d.id ORDER BY d.id DESC""",
                (WAITING, user_id, language),
            ).fetchall()
        return [dict(r) for r in rows]

    def delete_deck(self, user_id: str, deck_id: int) -> set[str] | None:
        """Take a deck and its cards out again. Returns the media nothing uses any more, or
        None if there is no such deck."""
        media = "SELECT image FROM cards WHERE user_id=? {0} UNION SELECT sound FROM cards WHERE user_id=? {0}"
        with self._conn() as conn:
            if not conn.execute("DELETE FROM decks WHERE id=? AND user_id=?", (deck_id, user_id)).rowcount:
                return None
            had = conn.execute(media.format("AND deck_id=?"), (user_id, deck_id, user_id, deck_id)).fetchall()
            conn.execute("DELETE FROM cards WHERE deck_id=? AND user_id=?", (deck_id, user_id))
            left = conn.execute(media.format(""), (user_id, user_id)).fetchall()
        return {r[0] for r in had if r[0]} - {r[0] for r in left}

    def practice_terms(self, user_id: str, language: str, limit: int = 6) -> list[str]:
        """Deck words worth meeting again in reading: due ones first, then newest. No whole sentences:
        a new text can't be woven around those."""
        now_iso = _now_iso()
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT term FROM cards WHERE user_id=? AND language=? AND due<?
                     AND substr(term, -1) NOT IN ('.', '?', '!', '。', '？', '！')
                   ORDER BY (due<=?) DESC, id DESC LIMIT ?""",
                (user_id, language, WAITING, now_iso, limit),
            ).fetchall()
        return [r["term"] for r in rows]

    # -- reading texts -----------------------------------------------------

    def add_text(
        self,
        user_id: str,
        language: str,
        level: str,
        kind: str,
        topic: str | None,
        title: str,
        content: dict,
    ) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO texts (user_id, language, level, kind, topic, title,
                                      content_json, created_at)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (
                    user_id,
                    language,
                    level,
                    kind,
                    topic,
                    title,
                    json.dumps(content, ensure_ascii=False),
                    _now_iso(),
                ),
            )
            return int(cur.lastrowid)

    def get_text(self, text_id: int, user_id: str) -> dict | None:
        """Scoped by user: one learner can never open another's texts by id."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM texts WHERE id=? AND user_id=?", (text_id, user_id)
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["content"] = json.loads(data.pop("content_json"))
        return data

    def list_texts(self, user_id: str, language: str, limit: int = 20) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT id, level, kind, topic, title, created_at FROM texts
                   WHERE user_id=? AND language=? ORDER BY id DESC LIMIT ?""",
                (user_id, language, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    # -- missions ------------------------------------------------------------

    def record_mission(self, user_id: str, language: str, scenario: str) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO missions (user_id, language, scenario, completed_at)
                   VALUES (?,?,?,?)""",
                (user_id, language, scenario, _now_iso()),
            )

    # -- pronunciation -------------------------------------------------------

    def add_pron_attempt(
        self, user_id: str, language: str, text: str, clear: int, total: int, issues: list[str]
    ) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT INTO pron_attempts (user_id, language, text, clear, total,
                                              issues_json, created_at)
                   VALUES (?,?,?,?,?,?,?)""",
                (user_id, language, text, clear, total, json.dumps(issues), _now_iso()),
            )

    def pron_summary(self, user_id: str, language: str, last: int = 30) -> dict:
        """Recurring sounds over the learner's recent attempts (an issue counts
        once per attempt), plus how clear those attempts were."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT clear, total, issues_json FROM pron_attempts
                   WHERE user_id=? AND language=? ORDER BY id DESC LIMIT ?""",
                (user_id, language, last),
            ).fetchall()
        counts: dict[str, int] = {}
        for row in rows:
            for issue in set(json.loads(row["issues_json"])):
                counts[issue] = counts.get(issue, 0) + 1
        clear = sum(r["clear"] for r in rows)
        total = sum(r["total"] for r in rows)
        return {
            "attempts": len(rows),
            "clear_words": clear,
            "total_words": total,
            "issues": sorted(
                ({"id": k, "count": v} for k, v in counts.items()),
                key=lambda d: -d["count"],
            ),
        }

    # -- course ------------------------------------------------------------

    def complete_lesson(
        self, user_id: str, language: str, item: str, correct: int, total: int, helped: int | None = None,
        ago: float | None = None,
    ) -> None:
        """`ago`: seconds since it was finished, for a lesson done without a connection. Sent twice, because the
        first answer never arrived, it still counts once."""
        at = _now_iso()
        with self._conn() as conn:
            if ago is not None:
                done = datetime.now(timezone.utc) - timedelta(seconds=ago)
                at = done.isoformat()
                around = [(done + timedelta(seconds=s)).isoformat() for s in (-60, 60)]
                if conn.execute("SELECT 1 FROM lessons WHERE user_id=? AND language=? AND item=? AND completed_at BETWEEN ? AND ?",
                                (user_id, language, item, *around)).fetchone():
                    return
            conn.execute(
                """INSERT INTO lessons (user_id, language, item, correct, total, completed_at, helped)
                   VALUES (?,?,?,?,?,?,?)""",
                (user_id, language, item, correct, total, at, helped),
            )

    def first_helped(self, user_id: str, language: str) -> dict[str, int | None]:
        """Per lesson: how many lines of its scene they needed explained the first time."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT item, helped FROM lessons WHERE id IN
                   (SELECT MIN(id) FROM lessons WHERE user_id=? AND language=? GROUP BY item)""",
                (user_id, language),
            ).fetchall()
        return {r["item"]: r["helped"] for r in rows}

    def lesson_progress(self, user_id: str, language: str) -> dict[str, dict]:
        """Per lesson: how often it was finished, the best score, and when it was
        first and last finished."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT item, COUNT(*) AS times, MAX(CAST(correct AS REAL) / MAX(total, 1)) AS best,
                          MIN(completed_at) AS first, MAX(completed_at) AS last
                   FROM lessons WHERE user_id=? AND language=? GROUP BY item""",
                (user_id, language),
            ).fetchall()
        return {
            r["item"]: {"times": r["times"], "best": round(r["best"], 3), "first": r["first"], "last": r["last"]}
            for r in rows
        }

    def add_listen(self, user_id: str, language: str, talk: str, seconds: float, helped: int) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO listens (user_id, language, talk, seconds, helped, heard_at) VALUES (?,?,?,?,?,?)",
                (user_id, language, talk, seconds, helped, _now_iso()),
            )

    def listened(self, user_id: str, language: str) -> dict[str, dict]:
        """Per talk heard to its end in Listen: how often, when last, and for how long in all."""
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT talk, COUNT(*) AS times, MAX(heard_at) AS last, SUM(seconds) AS seconds
                   FROM listens WHERE user_id=? AND language=? GROUP BY talk""",
                (user_id, language),
            ).fetchall()
        return {r["talk"]: {"times": r["times"], "last": r["last"], "seconds": r["seconds"]} for r in rows}

    def known_items(self, user_id: str, language: str) -> set[str]:
        """Units and kana sets the learner knew before taking them here."""
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT item FROM known_items WHERE user_id=? AND language=?", (user_id, language)
            ).fetchall()
        return {r["item"] for r in rows}

    def set_known_items(self, user_id: str, language: str, items: list[str]) -> None:
        """Replaces them: the last placement counts, and what was skipped before it is forgotten."""
        with self._conn() as conn:
            now = _now_iso()
            conn.execute(
                """INSERT INTO course_settings (user_id, language, placed_at, updated_at) VALUES (?,?,?,?)
                   ON CONFLICT(user_id, language) DO UPDATE SET placed_at=excluded.placed_at""",
                (user_id, language, now, now),
            )
            conn.execute("DELETE FROM skipped WHERE user_id=? AND language=?", (user_id, language))
            conn.execute("DELETE FROM known_items WHERE user_id=? AND language=?", (user_id, language))
            conn.executemany(
                "INSERT INTO known_items (user_id, language, item) VALUES (?,?,?)",
                [(user_id, language, i) for i in dict.fromkeys(items)],
            )

    def placed_at(self, user_id: str, language: str) -> str | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT placed_at FROM course_settings WHERE user_id=? AND language=?", (user_id, language)
            ).fetchone()
        return row["placed_at"] if row else None

    def skipped(self, user_id: str, language: str) -> set[str]:
        with self._conn() as conn:
            rows = conn.execute("SELECT item FROM skipped WHERE user_id=? AND language=?", (user_id, language))
            return {r["item"] for r in rows}

    def set_skipped(self, user_id: str, language: str, items: list[str], on: bool) -> None:
        sql = ("INSERT OR IGNORE INTO skipped (user_id, language, item) VALUES (?,?,?)" if on
               else "DELETE FROM skipped WHERE user_id=? AND language=? AND item=?")
        with self._conn() as conn:
            conn.executemany(sql, [(user_id, language, i) for i in items])

    def practised_days(
        self, user_id: str, language: str, tz_offset_minutes: int = 0, days: int = 7,
        now: datetime | None = None,
    ) -> list[str]:
        """The learner's local dates (ISO, oldest first) among the last `days` with
        any practice: a lesson, a review, a talk heard, a conversation turn or a text."""
        now = now or datetime.now(timezone.utc)
        today = (now + timedelta(minutes=tz_offset_minutes)).date()
        start = today - timedelta(days=days - 1)
        since_iso = (now - timedelta(days=days + 1)).isoformat()
        stamps: list[str] = []
        with self._conn() as conn:
            for table, column in (("lessons", "completed_at"), ("reviews", "reviewed_at"),
                                  ("listens", "heard_at"), ("turns", "created_at"), ("texts", "created_at")):
                stamps += [r[0] for r in conn.execute(
                    f"SELECT {column} FROM {table} WHERE user_id=? AND language=? AND {column}>=?",
                    (user_id, language, since_iso),
                )]
        local = {_local_date(s, tz_offset_minutes) for s in stamps}
        return sorted(d.isoformat() for d in local if start <= d <= today)

    # -- progress ----------------------------------------------------------

    def progress(
        self,
        user_id: str,
        language: str,
        tz_offset_minutes: int = 0,
        days: int = 35,
        now: datetime | None = None,
    ) -> dict:
        """Everything the progress page shows. Days are bucketed in the learner's
        local time (tz_offset_minutes east of UTC), so late-evening practice lands
        on the right day."""
        now = now or datetime.now(timezone.utc)
        today = (now + timedelta(minutes=tz_offset_minutes)).date()
        window_start = today - timedelta(days=days - 1)
        since_iso = (now - timedelta(days=days + 1)).isoformat()
        args = (user_id, language)

        with self._conn() as conn:
            turn_rows = conn.execute(
                """SELECT created_at, session_id, scenario, corrections_json FROM turns
                   WHERE user_id=? AND language=? ORDER BY id""",
                args,
            ).fetchall()
            review_rows = conn.execute(
                """SELECT rating, reviewed_at FROM reviews
                   WHERE user_id=? AND language=? AND reviewed_at>=?""",
                (*args, since_iso),
            ).fetchall()
            text_rows = conn.execute(
                "SELECT created_at FROM texts WHERE user_id=? AND language=?", args
            ).fetchall()
            card_rows = conn.execute(
                "SELECT fsrs_json, due FROM cards WHERE user_id=? AND language=? AND due<?", (*args, WAITING)
            ).fetchall()
            level_rows = conn.execute(
                """SELECT level, source, changed_at FROM level_history
                   WHERE user_id=? AND language=? ORDER BY id""",
                args,
            ).fetchall()
            lesson_rows = conn.execute(
                "SELECT item, completed_at FROM lessons WHERE user_id=? AND language=?", args
            ).fetchall()
            listen_rows = conn.execute(
                "SELECT seconds, heard_at FROM listens WHERE user_id=? AND language=?", args
            ).fetchall()
            mission_rows = conn.execute(
                """SELECT scenario, completed_at FROM missions
                   WHERE user_id=? AND language=? ORDER BY id DESC""",
                args,
            ).fetchall()

        # Activity calendar: one bucket per local day in the window.
        buckets = {
            window_start + timedelta(days=i): {"turns": 0, "reviews": 0, "texts": 0, "lessons": 0, "listens": 0}
            for i in range(days)
        }
        for r in turn_rows:
            d = _local_date(r["created_at"], tz_offset_minutes)
            if d in buckets:
                buckets[d]["turns"] += 1
        for r in review_rows:
            d = _local_date(r["reviewed_at"], tz_offset_minutes)
            if d in buckets:
                buckets[d]["reviews"] += 1
        for r in text_rows:
            d = _local_date(r["created_at"], tz_offset_minutes)
            if d in buckets:
                buckets[d]["texts"] += 1
        for r in lesson_rows:
            d = _local_date(r["completed_at"], tz_offset_minutes)
            if d in buckets:
                buckets[d]["lessons"] += 1
        for r in listen_rows:
            d = _local_date(r["heard_at"], tz_offset_minutes)
            if d in buckets:
                buckets[d]["listens"] += 1
        activity = [{"date": d.isoformat(), **c} for d, c in sorted(buckets.items())]
        active = {d for d, c in buckets.items() if any(c.values())}

        # Sessions journal (newest first).
        sessions: dict[str, dict] = {}
        for r in turn_rows:
            sid = r["session_id"]
            if sid is None:
                continue
            s = sessions.setdefault(
                sid,
                {
                    "session_id": sid,
                    "started_at": r["created_at"],
                    "scenario": r["scenario"],
                    "turns": 0,
                    "corrections": 0,
                },
            )
            s["ended_at"] = r["created_at"]
            s["turns"] += 1
            s["corrections"] += len(json.loads(r["corrections_json"]))
        journal = sorted(sessions.values(), key=lambda s: s["started_at"], reverse=True)

        recalled = sum(1 for r in review_rows if r["rating"] >= 2)
        now_iso = now.isoformat()
        established = sum(
            1 for r in card_rows if json.loads(r["fsrs_json"]).get("state") == FSRS_STATE_REVIEW
        )

        return {
            "today": today.isoformat(),
            "activity": activity,
            "days_active_7": sum(1 for d in active if (today - d).days < 7),
            "days_active_30": sum(1 for d in active if (today - d).days < 30),
            "totals": {
                "turns": len(turn_rows),
                "sessions": len(sessions),
                "texts": len(text_rows),
                "cards": len(card_rows),
                "cards_established": established,
                "cards_due": sum(1 for r in card_rows if r["due"] <= now_iso),
                "missions": len({r["scenario"] for r in mission_rows}),
                "lessons": len({r["item"] for r in lesson_rows}),
                "listened": round(sum(r["seconds"] for r in listen_rows)),  # seconds of talk heard in Listen
            },
            "retention": {
                "reviews": len(review_rows),
                "recalled": recalled,
                "rate": round(recalled / len(review_rows), 3) if review_rows else None,
            },
            "level_history": [dict(r) for r in level_rows],
            "focus": self.error_focus(user_id, language),
            "missions": [dict(r) for r in mission_rows],
            "journal": journal[:15],
        }

    # -- accounts --------------------------------------------------------------

    def create_user(self) -> str:
        user_id = uuid.uuid4().hex
        now = _now_iso()
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO users (id, created_at, last_seen) VALUES (?,?,?)",
                (user_id, now, now[:10]),
            )
        return user_id

    def get_user(self, user_id: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()
        return dict(row) if row else None

    def user_by_username(self, username: str) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM users WHERE username=?", (username,)).fetchone()
        return dict(row) if row else None

    def set_credentials(
        self, user_id: str, username: str, password_hash: str, recovery_hash: str
    ) -> bool:
        """Name a guest account. False if the username is taken."""
        try:
            with self._conn() as conn:
                conn.execute(
                    """UPDATE users SET username=?, password_hash=?, recovery_hash=?
                       WHERE id=?""",
                    (username, password_hash, recovery_hash, user_id),
                )
        except sqlite3.IntegrityError:
            return False
        return True

    def set_password(self, user_id: str, password_hash: str, recovery_hash: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "UPDATE users SET password_hash=?, recovery_hash=? WHERE id=?",
                (password_hash, recovery_hash, user_id),
            )

    def create_session(self, user_id: str, token_hash: str, expires_at: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO sessions (token_hash, user_id, created_at, expires_at) VALUES (?,?,?,?)",
                (token_hash, user_id, _now_iso(), expires_at),
            )

    def session_user(self, token_hash: str) -> str | None:
        """The user behind a live session; also marks the account as seen today."""
        now = _now_iso()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT user_id FROM sessions WHERE token_hash=? AND expires_at > ?",
                (token_hash, now),
            ).fetchone()
            if row is None:
                return None
            conn.execute(
                "UPDATE users SET last_seen=? WHERE id=? AND last_seen < ?",
                (now[:10], row["user_id"], now[:10]),
            )
        return row["user_id"]

    def delete_session(self, token_hash: str) -> None:
        with self._conn() as conn:
            conn.execute("DELETE FROM sessions WHERE token_hash=?", (token_hash,))

    def delete_sessions(self, user_id: str, keep: str | None = None) -> int:
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM sessions WHERE user_id=? AND token_hash IS NOT ?",
                (user_id, keep),
            )
        return cur.rowcount

    def has_learning_data(self, user_id: str) -> bool:
        with self._conn() as conn:
            for table in ("turns", "cards", "texts", "pron_attempts", "lessons", "known_items"):
                if conn.execute(f"SELECT 1 FROM {table} WHERE user_id=? LIMIT 1", (user_id,)).fetchone():
                    return True
        return False

    def delete_account(self, user_id: str) -> dict[str, int]:
        """Everything: learning data in every language, the account, its sessions."""
        deleted = self.delete_user(user_id)
        with self._conn() as conn:
            deleted["entitlements"] = conn.execute("DELETE FROM entitlements WHERE user_id=?", (user_id,)).rowcount
            deleted["sessions"] = conn.execute("DELETE FROM sessions WHERE user_id=?", (user_id,)).rowcount
            deleted["users"] = conn.execute("DELETE FROM users WHERE id=?", (user_id,)).rowcount
        return deleted

    def purge_stale_guests(self, days: int = 180) -> int:
        """Guest accounts nobody has used for `days` (and expired sessions) are
        removed with all their data - a guest can't come back without a cookie."""
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date().isoformat()
        with self._conn() as conn:
            conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (_now_iso(),))
            stale = [
                r["id"]
                for r in conn.execute(
                    "SELECT id FROM users WHERE username IS NULL AND last_seen < ?", (cutoff,)
                ).fetchall()
            ]
        for user_id in stale:
            self.delete_account(user_id)
        return len(stale)

    # -- plans ---------------------------------------------------------------

    def plan(self, user_id: str, course: str, now: datetime | None = None) -> str:
        """"plus" while a paid plan for `course` hasn't expired, else "free"."""
        at = (now or datetime.now(timezone.utc)).isoformat()
        with self._conn() as conn:
            row = conn.execute(
                "SELECT plan FROM entitlements WHERE user_id=? AND course=? AND expires_at > ?",
                (user_id, course, at),
            ).fetchone()
        return row["plan"] if row else "free"

    def set_entitlement(
        self, user_id: str, course: str, plan: str, expires_at: str, ref: str, source_at: str
    ) -> bool:
        """Record a plan from the payment provider. Ignored (False) if the stored row
        came from a newer update of the same subscription, or from another
        subscription that lasts longer (a late event for an old plan can't cut short
        a new one)."""
        with self._conn() as conn:
            row = conn.execute(
                "SELECT ref, source_at, expires_at FROM entitlements WHERE user_id=? AND course=?",
                (user_id, course),
            ).fetchone()
            if row and row["ref"] == ref and row["source_at"] > source_at:
                return False
            if row and row["ref"] != ref and row["expires_at"] > expires_at:
                return False
            conn.execute(
                """INSERT INTO entitlements (user_id, course, plan, expires_at, ref, source_at)
                   VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT (user_id, course) DO UPDATE SET plan=excluded.plan,
                   expires_at=excluded.expires_at, ref=excluded.ref, source_at=excluded.source_at""",
                (user_id, course, plan, expires_at, ref, source_at),
            )
        return True

    def billing_event_seen(self, event_id: str) -> bool:
        with self._conn() as conn:
            return conn.execute("SELECT 1 FROM billing_events WHERE event_id=?", (event_id,)).fetchone() is not None

    def mark_billing_event(self, event_id: str) -> None:
        """Called after an event was handled, so a failure part way is retried."""
        with self._conn() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO billing_events (event_id, received_at) VALUES (?, ?)",
                (event_id, _now_iso()),
            )

    # -- privacy -------------------------------------------------------------

    def delete_user(self, user_id: str) -> dict[str, int]:
        """Erase every row belonging to a learner, in every language."""
        deleted: dict[str, int] = {}
        with self._conn() as conn:
            for table in _USER_TABLES:
                cur = conn.execute(f"DELETE FROM {table} WHERE user_id=?", (user_id,))
                deleted[table] = cur.rowcount
        card_media.remove_all(user_id)
        return deleted
