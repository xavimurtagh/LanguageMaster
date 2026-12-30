"""Run the app with real voices on this laptop, for docs/LEARNER_TEST.md and docs/METHOD_TEST.md.

    python scripts/learner_test.py            (with the .venv's python)

The same on Windows, Mac and Linux. Downloads the speech models the first time,
then serves the built app at http://localhost:8000, and the page that starts and times
testers at http://localhost:8000/test/. Stop it with Ctrl+C.
"""

import os
import socket
import sys
from importlib.util import find_spec
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
PORT = 8000


def problems(site: Path, port: int) -> list[str]:
    """What would stop the test, each with what to do about it."""
    found = []
    needed = ["uvicorn", "faster_whisper", "kokoro_onnx"]
    if sys.version_info < (3, 14):  # built in from 3.14
        needed += ["backports", "backports.zstd"]
    if not all(find_spec(m) for m in needed):  # stops at the first one missing
        found.append("The speech parts aren't installed. Run the set-up's pip install line, "
                     "and start this with the .venv's python.")
    if not (site / "es" / "index.html").is_file():
        found.append("The app isn't built. In the frontend folder run: npm install, then npm run build")
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            found.append(f"Something is already running on port {port}. Is the app open in another window?")
    return found


def main() -> int:
    site = BACKEND.parent / "frontend" / "out"
    found = problems(site, PORT)
    if found:
        print("\n".join(f"- {p}" for p in found), file=sys.stderr)
        return 1

    os.chdir(BACKEND)  # models, the test database and saved voices live here
    os.environ.update(LM_PROVIDERS="local", LM_FRONTEND_DIR=str(site), LM_DB_PATH="learner-test.db")
    # Windows only, harmless, and alarming to read.
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    import fetch_models  # beside this file

    if fetch_models.main():
        print("- A speech model didn't download. Check the internet connection and run this again.", file=sys.stderr)
        return 1

    import uvicorn

    print(f"\nStarting. When it says 'startup complete', open http://localhost:{PORT}/es/ in a private window.")
    print(f"To test unit 5 with people (docs/METHOD_TEST.md), open http://localhost:{PORT}/test/ there instead.")
    print("The first start also downloads the speech recogniser (about 500 MB), so give it a few minutes.")
    print("Keep this window open. Ctrl+C stops the app.\n", flush=True)
    sys.path.insert(0, str(BACKEND))
    import tester_page  # beside this file
    from app.main import app

    tester_page.add_to(app)
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info", access_log=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
