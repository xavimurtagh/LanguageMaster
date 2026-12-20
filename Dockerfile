# LanguageMaster web app: the backend (FastAPI) serving the built frontend, so
# pages, API and WebSocket share one origin. The LLM runs in its own container
# (deploy/llm.Dockerfile); models are downloaded into a volume on first start.

# ---- 1. frontend: static export -> /web/out
FROM node:20-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ENV NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# ---- 2. Python wheels (pyopenjtalk has no wheel and must be compiled)
FROM python:3.11-slim AS wheels
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY backend/pyproject.toml ./
COPY backend/app ./app
RUN pip wheel --no-cache-dir --wheel-dir /wheels ".[local]"

# ---- 3. runtime: no compilers
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=wheels /wheels /wheels
RUN pip install --no-index --find-links=/wheels "languagemaster-backend[local]" && rm -rf /wheels
# pyopenjtalk downloads its dictionary into its own package folder on first use;
# do it now, while that folder is still writable.
RUN python -c "import pyopenjtalk; pyopenjtalk.g2p('テスト')"
COPY backend/scripts ./scripts
COPY --from=web /web/out ./frontend
RUN useradd --system --uid 10001 lm && mkdir -p /data /models && chown lm /data /models
USER lm

ENV LM_PROVIDERS=local \
    LM_FRONTEND_DIR=/app/frontend \
    LM_DB_PATH=/data/languagemaster.db \
    LM_AUDIO_CACHE_DIR=/data/audio-cache \
    LM_KOKORO_MODEL_PATH=/models/kokoro-v1.0.onnx \
    LM_KOKORO_VOICES_PATH=/models/voices-v1.0.bin \
    LM_PHONEME_MODEL_DIR=/models/phoneme \
    LM_STT_DEVICE=cpu \
    LM_STT_COMPUTE_TYPE=int8 \
    HF_HOME=/models/hf
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=300s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=4)"
ENTRYPOINT ["python", "/app/scripts/serve.py"]
