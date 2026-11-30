"""Write the full backup zip to stdout: python -m server.backupcli [YYYY-MM-DD_HH_MM] (see scripts/backup-export).

The argument names the root directory in the zip; the default is the server's time now.

Deliberately does not create the Flask app: starting that marks running jobs as interrupted, and the
server may be running while this is.
"""
import os
import re
import shutil
import sys

from .accounts import Accounts
from .config import load_config
from .export import backup_zip
from .lessons import Lessons
from .projects import Projects


def main() -> None:
    root = sys.argv[1] if len(sys.argv) > 1 else None
    if root and not re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d_\d\d", root):
        sys.exit(f"ERROR: not a YYYY-MM-DD_HH_MM timestamp: {root!r}")
    data = os.environ.get("ROBOTICS_DATA_DIR")
    if not data or not os.path.isdir(data):  # never produce an empty "backup" of the wrong place
        sys.exit(f"ERROR: ROBOTICS_DATA_DIR is not a directory: {data!r}")
    # Nothing here signs cookies; a placeholder stops load_config from writing a key file.
    cfg = load_config({"SECRET_KEY": os.environ.get("SECRET_KEY") or "unused"})
    lessons = Lessons(cfg.lessons_dir, cfg.data_dir)
    projects = Projects(cfg.data_dir, lessons, cfg.max_source_kb)
    with backup_zip(cfg, Accounts(cfg.data_dir), lessons, projects, root) as f:
        shutil.copyfileobj(f, sys.stdout.buffer)


if __name__ == "__main__":
    main()
