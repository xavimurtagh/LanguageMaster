#!/bin/bash
# Browser checks of the built app, in Chromium, with made-up voices (no models needed).
#   cd frontend && npm run build && bash e2e/run.sh          everything, about 2 minutes
#   bash e2e/run.sh then place                               only these
# Needs `playwright` and its Chromium; the backend's .venv. Results and screenshots: e2e/out/.
here="$(cd "$(dirname "$0")" && pwd)"; out="$here/out"; cd "$here/../../backend" || exit 1
[ -d ../frontend/out ] || { echo "Build first: cd frontend && npm run build"; exit 1; }
rm -rf "$out"; mkdir -p "$out"; pids=()
for port in 8765 8766 8767 8768; do
  if curl -s -o /dev/null "localhost:$port/"; then echo "Port $port is in use: stop that server first."; exit 1; fi
done
# --timeout-keep-alive: a busy server that hangs up after 5 quiet seconds (the default) can do so just as a script asks again: ECONNRESET.
start() { # port, Kai on, paywall on, drafts and trials on
  env LM_PROVIDERS=mock LM_KAI=$2 LM_PAYWALL=$3 LM_FAIR_USE=false LM_DRAFTS=${4:-false} LM_NATURAL=${4:-false} LM_FRONTEND_DIR=../frontend/out \
    LM_DB_PATH="$out/$1.db" LM_MEDIA_DIR="$out/media" LM_AUDIO_CACHE_DIR="$out/audio" \
    .venv/bin/uvicorn app.main:app --port "$1" --timeout-keep-alive 75 >"$out/server-$1.log" 2>&1 & pids+=($!)
}
start 8765 false true; start 8766 true true; start 8767 false false; start 8768 false true true
trap 'kill "${pids[@]}" 2>/dev/null; wait "${pids[@]}" 2>/dev/null' EXIT
for port in 8765 8766 8767 8768; do
  for _ in $(seq 60); do curl -sf -o /dev/null "localhost:$port/api/health" && break; sleep 0.5; done
done
run() {
  case $1 in notes | place2) port=8766 ;; known | trip2 | grammar | numbers | offline | typed) port=8767 ;; book | sounds | natural) port=8768 ;; *) port=8765 ;; esac
  # the two oldest scripts take only the folder
  case $1 in unit1 | player) set -- "$1" "$out" ;; *) set -- "$1" "http://localhost:$port" "$out" ;; esac
  timeout 180 node "$here/$1.js" "${@:2}" >"$out/$1.txt" 2>&1; code=$?
  echo "$1: exit $code, $(grep -c PASS "$out/$1.txt") passed, $(grep -c FAIL "$out/$1.txt") failed"
  grep FAIL "$out/$1.txt" | head -5; [ $code = 0 ] && ! grep -q FAIL "$out/$1.txt" || touch "$out/failed"
}
all=(look done edge st unit1 player notes tap place goal gift known anki trip2 place2 now episode then phrases review listen book grammar sounds phone mic skip natural numbers offline typed)
names=("${@:-${all[@]}}"); [ $# = 0 ] && names=("${all[@]}")
for ((i = 0; i < ${#names[@]}; i += 6)); do
  tests=(); for n in "${names[@]:i:6}"; do run "$n" & tests+=($!); done; wait "${tests[@]}"
done
[ ! -e "$out/failed" ] && echo "All good." || { echo "Something failed: see $out"; exit 1; }
