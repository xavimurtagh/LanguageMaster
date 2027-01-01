"""The page at /test/ for whoever runs docs/PHONE_TEST.md or docs/METHOD_TEST.md: starts each person
in the right place and times their lessons. Only scripts/learner_test.py adds it; the real app never
has it. People are letters here, never names.

/test/ answers only on this laptop. Someone on their own phone gets a link, /go/<code>, that opens
one person's one part and nothing else."""

import secrets
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app import auth
from app.course import content, exercises, review
from app.languages import variants

TRY_OUT = "Try-out"  # for rehearsing: a new start each time
PEOPLE = [TRY_OUT, "A", "B", "C", "D", "E"]
PARTS = {"5": "Unit 5", "6": "Unit 6", "then": "Then and now"}
FIRST = {"A": "5", "B": "6", "C": "5", "D": "6", "E": "5"}  # half in each order, so order can't decide it



def _on_this_laptop(request: Request) -> None:
    """A tunnel keeps the public host name and says who is asking; a browser here does neither."""
    if request.url.hostname not in ("localhost", "127.0.0.1") or \
            {"cf-connecting-ip", "x-forwarded-for"} & set(request.headers):
        raise HTTPException(404, "Not found")


router = APIRouter(prefix="/test", dependencies=[Depends(_on_this_laptop)])
links = APIRouter(prefix="/go")
lessons_only = APIRouter()


def _db(request: Request) -> sqlite3.Connection:
    conn = sqlite3.connect(request.app.state.store._db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS test_people (
        person TEXT NOT NULL, part TEXT NOT NULL, user_id TEXT NOT NULL, opened_at TEXT NOT NULL,
        PRIMARY KEY (person, part))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS test_links (
        code TEXT PRIMARY KEY, person TEXT NOT NULL, part TEXT NOT NULL, variant TEXT NOT NULL,
        UNIQUE (person, part, variant))""")
    return conn


def _link(request: Request, person: str, part: str, variant: str) -> str:
    with closing(_db(request)) as conn, conn:
        conn.execute("INSERT OR IGNORE INTO test_links VALUES (?,?,?,?)",
                     (secrets.token_urlsafe(9), person, part, variant))
        [code] = conn.execute("SELECT code FROM test_links WHERE person=? AND part=? AND variant=?",
                              (person, part, variant)).fetchone()
    return f"{request.app.state.public_url}/go/{code}"


def _opened_by(request: Request, code: str) -> sqlite3.Row:
    with closing(_db(request)) as conn:
        row = conn.execute("SELECT * FROM test_links WHERE code=?", (code,)).fetchone()
    if row is None:
        raise HTTPException(404, "This link isn't right. Ask for a new one.")
    return row


def _started(request: Request) -> dict[tuple[str, str], sqlite3.Row]:
    with closing(_db(request)) as conn:
        return {(r["person"], r["part"]): r for r in conn.execute("SELECT * FROM test_people")}


def _prepare(store, part: str, variant: str) -> str:
    """A learner who has just come to this part of the course."""
    user = store.create_user()
    store.set_variant(user, "es", variant)
    before = [u.id for u in content.units("es") if u.order < (6 if part == "then" else int(part))]
    store.set_known_items(user, "es", before)
    now = datetime.now(timezone.utc)
    store.set_entitlement(user, "es", "plus", (now + timedelta(days=60)).isoformat(), "learner-test", now.isoformat())
    if part == "then":  # as if done here, but nothing was counted: the app will claim no number
        for unit, opened_by in exercises.REPLAYS.items():
            for lesson in exercises.LESSON_IDS:
                store.complete_lesson(user, "es", f"{unit}/{lesson}", 1, 1)
                store.complete_lesson(user, "es", f"{opened_by}/{lesson}", 1, 1)
    return user


@router.post("/start/{person}/{part}")
def start(person: str, part: str, variant: str, request: Request) -> Response:
    if person not in PEOPLE or part not in PARTS or variant not in {v.code for v in variants("es")}:
        raise HTTPException(404, "No such person or part.")
    row = _started(request).get((person, part))
    if row and person != TRY_OUT:
        user = row["user_id"]  # a second click carries on
    else:
        user = _prepare(request.app.state.store, part, variant)
        with closing(_db(request)) as conn, conn:
            conn.execute("INSERT OR REPLACE INTO test_people VALUES (?,?,?,?)",
                         (person, part, user, datetime.now(timezone.utc).isoformat(timespec="seconds")))
    place = "then=es-01" if part == "then" else f"unit=es-0{part}&lesson={_next_lesson(request, user, part)}"
    response = RedirectResponse(f"/es/learn/?{place}", status_code=303)
    response.headers["Clear-Site-Data"] = '"storage"'  # the last person's voice, sound and speed settings
    auth.start_session(request, response, user)
    return response


def _next_lesson(request: Request, user: str, part: str) -> str:
    done = request.app.state.store.lesson_progress(user, "es")
    return next((l for l in exercises.LESSON_IDS if f"es-0{part}/{l}" not in done), exercises.LESSON_IDS[0])


def _minutes(since: str, until: str) -> int:
    return round((datetime.fromisoformat(until) - datetime.fromisoformat(since)).total_seconds() / 60)


def _result(request: Request, row: sqlite3.Row) -> str:
    """Minutes per lesson, each counted from the end of the one before."""
    store = request.app.state.store
    done, helped = store.lesson_progress(row["user_id"], "es"), store.first_helped(row["user_id"], "es")
    if row["part"] == "then":
        item = "then/es-01"
        if item not in done:
            return "not finished"
        return f"{_minutes(row['opened_at'], done[item]['first'])} min, {helped[item]} lines explained"
    at, minutes = row["opened_at"], []
    for lesson in exercises.LESSON_IDS:
        p = done.get(f"es-0{row['part']}/{lesson}")
        if p:
            minutes.append(max(0, _minutes(at, p["first"])))
            at = max(at, p["first"])
    each = " + ".join(map(str, minutes))
    return f"{len(minutes)} of 5 lessons" + (f", {each} = {_minutes(row['opened_at'], at)} min" if minutes else "")


STYLE = """body{font:17px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem;color:#1e2a3b;background:#fdf6ea}
table{border-collapse:collapse;width:100%}th,td{border:1px solid #b9ad97;padding:.6rem;text-align:left;vertical-align:top}
button{font:inherit;min-height:44px;padding:.4rem .9rem;cursor:pointer}input{font:inherit;width:100%;box-sizing:border-box;margin-top:.4rem}small{display:block;color:#5b6472}form{margin:0}"""


@router.get("", response_class=HTMLResponse)
@router.get("/", response_class=HTMLResponse)
def page(request: Request, variant: str = "") -> str:
    known = {v.code: v.region for v in variants("es")}
    if variant not in known:
        links = "".join(f'<li><a href="/test/?variant={code}">{escape(region)}</a></li>' for code, region in known.items())
        return f"<!doctype html><meta charset=utf-8><title>Test</title><style>{STYLE}</style><h1>Which Spanish?</h1>" \
               f"<p>The same one for all five people.</p><ul>{links}</ul>"
    started, rows, public = _started(request), [], getattr(request.app.state, "public_url", None)
    sending = (f"<p>On your own phone, open <a href='{escape(public)}/es/'>{escape(public)}/es/</a>. To let someone test on "
               "theirs, send them the link under their button. The links change each time you start the app.</p>") if public else ""
    for person in PEOPLE:
        cells = []
        for part, name in PARTS.items():
            row = started.get((person, part))
            when = "day 2, at the end" if part == "then" and person in FIRST else f"day {1 if FIRST[person] == part else 2}" if person in FIRST else ""
            label = "Carry on" if row and person != TRY_OUT else "Start"
            result = f"<small>{escape(_result(request, row))}</small>" if row else ""
            if public and part != "then":
                result += (f'<input readonly onclick="this.select()" aria-label="Link for {person}, {name}" '
                           f'value="{escape(_link(request, person, part, variant))}">')
            cells.append(f'<td><form method="post" action="/test/start/{person}/{part}?variant={variant}">'
                         f'<button>{label}: {name}</button></form><small>{when}</small>{result}</td>')
        rows.append(f"<tr><th>{person}</th>{''.join(cells)}</tr>")
    return (f"<!doctype html><html lang=en><meta charset=utf-8><title>Test</title><style>{STYLE}</style>"
            f"<h1>Unit 5 test</h1><p>Spanish from {escape(known[variant])} (<a href='/test/'>change</a>). Press the button, "
            f"then hand over the laptop. Come back to this page to see the times.</p>{sending}<table>{''.join(rows)}</table>"
            "<p>Minutes run from pressing Start and include breaks.</p></html>")


@links.get("/{code}", response_class=HTMLResponse)
def invited(code: str, request: Request) -> str:
    """Asks for a tap first: a chat app opens every link by itself to show a preview of it, and that
    mustn't start anyone's clock."""
    part = PARTS[_opened_by(request, code)["part"]]
    return (f"<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width'>"
            f"<meta name=robots content=noindex><title>{part}</title><style>{STYLE}</style><h1>Thank you for helping!</h1>"
            "<p>You'll do one unit of a Spanish course: five short lessons, in one go if you can.</p>"
            "<ul><li>Find a quiet place and turn the sound up. You'll speak out loud.</li>"
            "<li>Your phone will ask if the app may use the microphone. Say yes. What you say is checked and "
            "then thrown away, never kept.</li>"
            "<li>No microphone? Open this link in Safari or Chrome, not inside another app.</li>"
            "<li>We're testing the app, not you. If something confuses you, that's what we want to know.</li></ul>"
            f"<p>Press Next after each lesson, and stop after the fifth.</p><form method=post><button>Start</button></form></html>")


@links.post("/{code}")
def go(code: str, request: Request) -> Response:
    row = _opened_by(request, code)
    return start(row["person"], row["part"], row["variant"], request)


@lessons_only.get("/api/review/today")
def cards_today(request: Request, user: review.User, lang: str = "es", tz: review.Minutes = 0) -> dict:
    """No cards for someone testing a unit: the end of a lesson would send them there first, and the
    minutes and the phrases met would no longer be the unit's."""
    if any(row["user_id"] == user for (_, part), row in _started(request).items() if part != "then"):
        return {"due": 0, "new": 0, "peek": None}
    return review.today(request, user, lang, tz)


def add_to(app: FastAPI) -> None:
    app.router.routes[:0] = [*router.routes, *links.routes, *lessons_only.routes]  # before the website, which answers every other address
