"""Container entry point: fetch missing models, then run the server.

One worker on purpose: fair-use counters and the analysis queue live in
process memory (see app/auth.py, app/tutor/session.py). Access logs are off,
because the privacy page promises IP addresses are never written to disk.
"""

import os
import subprocess
import sys

here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, os.path.join(here, "fetch_models.py")], check=False)
os.execvp(
    sys.executable,
    [
        sys.executable, "-m", "uvicorn", "app.main:app",
        "--host", "0.0.0.0", "--port", os.environ.get("PORT", "8000"),
        "--workers", "1", "--no-access-log", "--no-server-header",
        "--proxy-headers", "--forwarded-allow-ips", "*",
    ],
)
