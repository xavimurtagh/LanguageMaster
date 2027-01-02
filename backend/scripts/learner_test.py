"""Run the app with real voices on this laptop, for docs/PHONE_TEST.md, docs/LEARNER_TEST.md and
docs/METHOD_TEST.md.

    python scripts/learner_test.py            (with the .venv's python)
    python scripts/learner_test.py --phone    also opens it to phones, at an https address
    python scripts/learner_test.py --sounds   with the Sounds page (docs/SOUNDS.md), for the owner to try
    python scripts/learner_test.py --plus     everyone has Plus: all units are open, and lessons can be saved (docs/OFFLINE.md)

The same on Windows, Mac and Linux. Downloads the speech models the first time,
then serves the built app at http://localhost:8000, and the page that starts and times
testers at http://localhost:8000/test/. Stop it with Ctrl+C.

A phone may use its microphone only at an https address. --phone gets one from Cloudflare, free and
without an account (`cloudflared`, a "quick tunnel"): it passes everything on to this laptop, so it works
only while this runs, and it is another address each time.
"""

import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from importlib.util import find_spec
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
PORT = 8000
PUBLIC = re.compile(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com")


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


def open_to_phones(app, port: int) -> subprocess.Popen:
    """Starts the tunnel; once the app answers, says where to go and lets the /test/ page make links."""
    from app.config import settings

    tunnel = subprocess.Popen(["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{port}"], stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")

    def announce(address: str) -> None:
        _wait_until_up(port)
        print(f"\n{'=' * 70}\nOn your phone:          {address}/es/\n"
              f"Links for your testers: http://localhost:{port}/test/  (on this laptop)\n{'=' * 70}\n"
              "Anyone with the address can open the app while this window is open.\n", flush=True)

    def follow() -> None:
        said, address = [], None
        for line in tunnel.stdout:  # to the end, or the program stops when nobody reads what it says
            said.append(line)
            found = PUBLIC.search(line)
            if found and not address:
                address = found[0]
                settings.allowed_origins.append(address)
                app.state.public_url = address
                threading.Thread(target=announce, args=(address,), daemon=True).start()
        time.sleep(3)  # after Ctrl+C everything ends anyway: nothing to report
        print("\nPhones can't reach the app any more: the tunnel has stopped. Close this with Ctrl+C and start it again."
              + ("" if address else "\nWhat it said:\n" + "".join(said[-8:])), file=sys.stderr, flush=True)

    threading.Thread(target=follow, daemon=True).start()
    return tunnel


def _wait_until_up(port: int) -> None:
    for _ in range(600):  # the first start downloads the speech recogniser
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2).close()
            return
        except OSError:
            time.sleep(1)


def main(phone: bool = False, sounds: bool = False, plus: bool = False) -> int:
    site = BACKEND.parent / "frontend" / "out"
    found = problems(site, PORT)
    if phone and not shutil.which("cloudflared"):
        found.append("The program that opens the app to phones isn't installed. On Windows run: "
                     "winget install --id Cloudflare.cloudflared  Then close this window, open a new one and try again.")
    if found:
        print("\n".join(f"- {p}" for p in found), file=sys.stderr)
        return 1

    os.chdir(BACKEND)  # models, the test database and saved voices live here
    os.environ.update(LM_PROVIDERS="local", LM_FRONTEND_DIR=str(site), LM_DB_PATH="learner-test.db")
    if sounds:  # all may be given together; never this one with testers
        os.environ["LM_SOUNDS"] = "true"
    if plus:  # without it, whoever opens the plain address is a free learner (testers' links bring Plus)
        os.environ["LM_PAYWALL"] = "false"
    if phone:  # everyone comes through the tunnel: tell them apart by the address it passes on
        os.environ["LM_TRUST_PROXY"] = "true"
    # Windows only, harmless, and alarming to read.
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    import fetch_models  # beside this file

    if fetch_models.main():
        print("- A speech model didn't download. Check the internet connection and run this again.", file=sys.stderr)
        return 1

    sys.path.insert(0, str(BACKEND))
    from app.config import settings

    there = Path(settings.recorded_voices_path).is_file()
    print("The Colombian voices are there." if there else
          "The Colombian voices aren't there, so the older ones speak. To add them, put voices-colombia.zip in backend\\models "
          "(don't unzip it) and start again.")

    import uvicorn

    print(f"\nStarting. When it says 'startup complete', open http://localhost:{PORT}/es/ in a private window.")
    print(f"To test unit 5 with people (docs/METHOD_TEST.md), open http://localhost:{PORT}/test/ there instead.")
    print("The first start also downloads the speech recogniser (about 500 MB), so give it a few minutes.")
    print("Keep this window open. Ctrl+C stops the app.\n", flush=True)
    import tester_page  # beside this file
    from app.main import app

    tester_page.add_to(app)
    tunnel = open_to_phones(app, PORT) if phone else None
    try:
        uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="info", access_log=False)
    finally:
        if tunnel:
            tunnel.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main(phone="--phone" in sys.argv[1:], sounds="--sounds" in sys.argv[1:], plus="--plus" in sys.argv[1:]))
