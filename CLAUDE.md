# Mono (repository: LanguageMaster)

A web app for learning Spanish and Japanese. **Read `docs/HANDOFF.md` first**: what is decided, what is going on now, and where things are. Then
only the docs your task needs:

| Task | Read |
|---|---|
| What to build next, and why | `docs/COURSE_PLAN.md` (Spanish), `docs/COURSE_PLAN_JA.md`, `docs/FLUENCY.md` |
| How a lesson works, and the evidence | `docs/METHOD.md` |
| Sounds, rr, the pronunciation coach | `docs/SOUNDS.md`, `docs/REAL_MODELS.md` |
| Grammar page, cards, phrasebook | `docs/GRAMMAR.md`, `docs/PHRASES.md` |
| Lessons without a connection | `docs/OFFLINE.md` |
| Testing with people, the app on a phone | `docs/PHONE_TEST.md`, `docs/LEARNER_TEST.md` |
| Checking the Spanish or Japanese | `docs/CONTENT_REVIEW.md`, `docs/review/` |
| How it looks | `docs/UI_OVERHAUL.md` |
| Prices and plans | `docs/BUSINESS_MODEL.md` |

## Branches
- **The trunk is `project/wonderful-turing-k6hea3`.** Finished work ends up there. Start from it: `git fetch origin project/wonderful-turing-k6hea3`, and merge it
  into your branch before you begin and again before you finish.
- Don't name another "newest branch". If something finished isn't in the trunk yet, say so to the owner.
- Look at `git branch -r` for work by other threads in the same files before you start, and stay out of it.

## Before every commit
Set-up, if `backend/.venv` or `frontend/node_modules` is missing:

```bash
cd backend && python3 -m venv .venv && .venv/bin/pip install -q -e ".[dev]"
cd frontend && npm ci
```

```bash
cd backend && .venv/bin/pytest -q
cd frontend && npx tsc --noEmit && npm run build && bash e2e/run.sh   # or only the names you touched
```

Changed a screen? Look at it on a phone and a desktop, light and dark, at 320 px and with 200% text. Then read your own diff for bugs. A check that
fails now and then is a bug until you know why. Never loosen or skip a test to get it to pass.

## The owner
- Isn't a programmer. Plain language, short answers, no jargon. Reads in the Claude app, runs the app on a **Windows** laptop (Command Prompt).
  Each command goes in a code block of its own.
- Decides about the product. Ask one clear question with your recommendation; decide technical things yourself.
- Wants to know what wasn't checked. Real voices, real phones and Windows can't be tried from a cloud chat.

## Always
- Never write "checked by a native speaker" until one has. Drafts in `backend/drafts` stay hidden until the owner opens them.
- Before writing anything new for a course, run `backend/scripts/plan.py` (Spanish) or `backend/scripts/plan_ja.py` (Japanese): it may be drafted already.
- No paid AI services. Learners' recordings are never stored. Nothing from films, shows or other apps without a licence.
- Keep the docs true: when something is built or decided, change `docs/HANDOFF.md` and the doc it belongs to in the same commit, with the date.
