"""Consistent online backup of the SQLite database (safe while the app runs).

  python scripts/backup_db.py /backups [--keep 14]

Uses SQLite's backup API, so readers and writers aren't blocked and the copy
is never half-written. Keeps the newest --keep backups.
"""

import argparse
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dest", type=Path)
    ap.add_argument("--db", default=os.environ.get("LM_DB_PATH", "languagemaster.db"))
    ap.add_argument("--keep", type=int, default=14)
    args = ap.parse_args()
    # Backups hold every learner's data: readable by the app user only.
    args.dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.dest.chmod(0o700)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    target = args.dest / f"languagemaster-{stamp}.db"
    src, dst = sqlite3.connect(args.db), sqlite3.connect(target)
    with dst:
        src.backup(dst)
    src.close()
    dst.close()
    target.chmod(0o600)
    backups = sorted(args.dest.glob("languagemaster-*.db"))
    for old in backups[: -args.keep]:
        old.unlink()
    print(f"backup written: {target} ({target.stat().st_size // 1024} KB); kept {min(len(backups), args.keep)}")


if __name__ == "__main__":
    main()
