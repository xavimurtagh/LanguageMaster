"""Where the recordings, models and results go: never inside the repository."""
import os
import sys
from pathlib import Path

W = os.environ.get("TONGUE_WORK", "/tmp/tongue")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # backend/, for app.*
