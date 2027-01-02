# Deploying LanguageMaster

One server runs everything: **Caddy** (HTTPS) → **app** (the web pages, API and
voice WebSocket, all on one origin) → **llm** (llama.cpp serving Qwen3). Speech
models (Whisper, Kokoro, the phoneme recognizer) run inside the app container.
No third-party AI APIs, no per-token costs: the server is the whole bill.

## 1. Pick a machine

Measured on a 4-vCPU, 15 GB RAM VM with no GPU (`docs/REAL_MODELS.md`):

| | 4 vCPU / 16 GB, no GPU (measured) | 1 GPU with 16–24 GB VRAM (estimate) |
|---|---|---|
| Kai's first spoken word | 5–13 s | ~1–2 s |
| A graded story (with review) | 1.5–3.5 min | ~10–20 s |
| Pronunciation check | ~2 s | <1 s |
| Learners at once, comfortably | 1–3 | dozens (with vLLM, see below) |
| RAM used | ~9 GB (LLM 6–7 GB, app ~2 GB) | |

- **Trying it out / a family or classroom**: the CPU box works. Use 8 cores if you
  can; generation speed is mostly memory bandwidth.
- **A public site**: a GPU server. llama.cpp works on a GPU too (use the CUDA image,
  below); for many concurrent learners, vLLM batches better.
- **Disk**: ~15 GB (models ~6 GB, images ~4 GB, data grows slowly, except for learners' own
  Anki pictures and sounds: up to `LM_ANKI_MEDIA_MB` each, in `/data/card-media`; `backup_db.py` doesn't copy those).

## 2. First deploy

Prerequisites: Docker with Compose, a domain whose DNS points at the server, ports
80 and 443 open.

```bash
git clone <this repo> && cd LanguageMaster
cp deploy/env.example .env      # set LM_DOMAIN (and optionally the model)
docker compose up -d --build
docker compose logs -f          # first start downloads ~6 GB of models
```

The Colombian voices of the Spanish course are not downloaded. Copy the file in once (`SOUNDS.md`, *The voices from Colombia*), then restart the app:

```bash
docker compose cp voices-colombia.zip app:/models/voices-colombia.zip
docker compose restart app
```

Caddy gets a Let's Encrypt certificate for `LM_DOMAIN` automatically. When
`docker compose ps` shows all three services healthy, open `https://LM_DOMAIN`.

To try it on your own machine first, leave `LM_DOMAIN=localhost`. Caddy then uses
a local certificate authority (your browser will warn once). Alternatively, set
`LM_COOKIE_SECURE=false` and publish the app's port 8000 directly.

## 3. What the settings mean

Everything is an `LM_` environment variable (`backend/app/config.py`). The ones that
matter for hosting:

| Setting | Compose default | Meaning |
|---|---|---|
| `LM_AUTH_MODE` | `accounts` | `accounts`: guests + optional username/password. `single`: one learner, no login (personal install). |
| `LM_KAI` | `false` | Talk with Kai and stories Kai writes. Off, the app says Kai comes later. |
| `LM_COOKIE_SECURE` | `true` | Session cookie over HTTPS only. |
| `LM_TRUST_PROXY` | `true` | Client IP from Caddy's `X-Forwarded-For` (used only for in-memory rate limits). |
| `LM_ANKI_UPLOAD_MB`, `LM_ANKI_MEDIA_MB` | `300`, `300` | The biggest Anki deck file, and the pictures and sounds kept per learner. |
| `LM_FAIR_USE` | `true` | Daily per-learner limits (`app/auth.py` → `LIMITS`). |
| `LM_GUEST_RETENTION_DAYS` | `180` | Unused guest accounts are deleted with their data. |
| `LM_ANALYSIS_CONCURRENCY` | `1` | Background analyses at once. The LLM needs this + 1 slots (`-np`). |
| `LM_PROOFREAD_TEXTS` | `true` | Review stories before learners see them. |

## 4. Accounts, in short

- First visit → a **guest account** (HttpOnly, SameSite=Lax session cookie; the DB
  stores only a SHA-256 of the token). No signup before learning.
- A guest can add a **username + password** (Argon2id) to keep progress and use other
  devices. Account recovery is a **one-time recovery code**, shown once, with no email.
- Sign-in attempts are throttled per IP and per username. Expensive endpoints have daily
  fair-use limits per learner. Cross-site writes and WebSockets are refused.
- **Delete my account** erases everything immediately (Account page, or `DELETE /api/account`).

## 5. Run it

**Backups.** The database is one SQLite file in the `data` volume, in WAL mode. Take
consistent online backups with SQLite's backup API, safe while the app runs:

```bash
# daily at 03:17, keep 14
17 3 * * * cd /path/to/LanguageMaster && docker compose exec -T app \
  python scripts/backup_db.py /data/backups --keep 14
```

Copy `/data/backups` off the server (e.g. `docker compose cp app:/data/backups ./backups`
then rsync / restic). To restore: stop `app`, put the backup in place as
`/data/languagemaster.db` (delete any `-wal`/`-shm` files next to it), start `app`.
`/data/audio-cache` holds spoken audio for the course; it rebuilds itself, so it
doesn't need backing up.

**Voices ahead of time.** A talk in Listen is made when the first learner opens it, which
takes that one person up to a minute or two; a line of the phrasebook takes a moment. To spare them that, run this once after installing
and after changing the course (it only makes what is missing):

```bash
docker compose exec app python scripts/make_sound.py
```

**Updates.** `git pull && docker compose up -d --build`. The database schema
migrates itself on start. Back up first.

**Logs and privacy.** Uvicorn runs with access logs off, and Caddy doesn't log
requests unless you add a `log` directive. Keep it that way: the privacy page
(`/privacy`) promises IP addresses are never written to disk. **If you change
something the privacy page describes** (an external LLM API instead of the
built-in models, analytics, longer retention), update `frontend/app/privacy/page.tsx`.

**Monitoring.** `GET /api/health` (both containers have Docker health checks).

## 6. GPU servers

The `llm` image here is CPU-only (built from llama.cpp source, so it builds
anywhere). On an NVIDIA GPU host with the container toolkit, replace the `llm`
service with the official CUDA image:

```yaml
  llm:
    image: ghcr.io/ggml-org/llama.cpp:server-cuda
    command: ["-hf", "Qwen/Qwen3-8B-GGUF:Q4_K_M", "--alias", "qwen3:8b", "-np", "4",
              "-c", "24576", "-ngl", "99", "--host", "0.0.0.0", "--port", "8080"]
    deploy:
      resources:
        reservations:
          devices: [{ driver: nvidia, count: 1, capabilities: [gpu] }]
```

…and in `app`, set `LM_ANALYSIS_CONCURRENCY` to the slots minus one, and consider a
larger Whisper (`LM_STT_MODEL=medium`). A GPU has headroom for a bigger LLM, which
helps most with Japanese stories (`docs/REAL_MODELS.md`, known limitations).
*Not tested here: the test machine has no GPU.*

## 7. What has been tested

On a 4-vCPU / 16 GB machine with no GPU:

- Both images built from these Dockerfiles. The app image is 1.8 GB; the llm image
  compiles llama.cpp from source.
- The full stack ran with `docker compose up`: Caddy (HTTPS, local CA for
  `localhost`) → app → llm on Qwen3-8B. It used ~7.8 GB RAM (llm 6.7 GB, app 1.1 GB,
  Caddy 15 MB).
- In a real browser through Caddy: a conversation (Kai's reply 2.5 s, first audio
  3.9 s), the background grammar analysis, a pronunciation attempt through the
  browser microphone, creating an account, and the progress page. No browser errors.
- HTTP→HTTPS redirect; Secure + HttpOnly + SameSite=Lax session cookie; HSTS;
  no server banner; the app runs as an unprivileged user.
- An online backup while running, and accounts and data surviving a container restart.

Not tested here:

- **Let's Encrypt with a real domain.** The test used Caddy's local CA.
- **The first-start model downloads inside the containers.** The test machine's
  containers had no internet, so models were mounted from disk. The download code
  is the same that fetched them on the host.
- **GPU images.** No GPU on the test machine.

## 8. Scaling past one server

The app keeps fair-use counters and the analysis queue in process memory and runs
one worker, so it scales up (bigger machine, faster LLM), not out. To scale out:
move counters to Redis, SQLite to Postgres, and run several app workers behind
Caddy. None of that is needed for a first public launch.
