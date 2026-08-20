#!/usr/bin/env bash
# Installs backend deps so tests/lint run in Claude Code web sessions. Idempotent.
set -e
cd "$(dirname "$0")/../backend"
if [ ! -d .venv ]; then
  python3 -m venv .venv
fi
.venv/bin/pip install -q -e ".[dev]"
echo "LanguageMaster backend ready: cd backend && .venv/bin/pytest"
