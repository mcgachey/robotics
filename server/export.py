"""Zips for the instructor: one lesson's student source, or a full backup of the server.

Student source is <lessonId>/<username>/revisions/<n>/<Class>.java and <lessonId>/<username>/current/<Class>.java
(`current` is the auto-saved working copy, whether or not it was ever built or submitted).

Lesson zip: that tree. Full backup, all inside one YYYY-MM-DD_HH_MM/ directory:
    README.txt                  what is here and how to restore it
    submissions/<that tree>     for people to read; not used by a restore
    notes/<lessonId>.txt        the instructor notes, for reading; not used by a restore
    restore/data/               the server's data directory (all but caches and temp files)
    restore/controller/         the board controller's registered boards and firmware (not its logs)
    restore/droids.yml          the droid list
Lessons are not included: they are source, in the repo.
"""
from __future__ import annotations

import os
import tempfile
import time
import zipfile
from pathlib import Path
from typing import IO

from .accounts import Accounts
from .config import Config
from .lessons import Lessons
from .notes import NOTES_DIR
from .projects import Projects
from .storage import read_json

STAMP_FORMAT = "%Y-%m-%d_%H_%M"  # names the backup's root directory; bin/backup.sh uses the same
SPOOL_BYTES = 8 * 1024 * 1024  # larger zips go to a temp file instead of memory

README = """Robotics server backup, {created}

KEEP THIS PRIVATE: it holds student work, names and password hashes.

Paths here are inside the {root}/ directory.

submissions/<lesson>/<username>/   each student's revisions and current code, for reading
notes/<lesson>.txt                 the instructor notes, for reading
restore/                           what a server needs; not meant to be edited

To restore onto a Raspberry Pi
------------------------------
1. Provision it: sudo bin/init_rp.sh <branch>   (see the repo; skip creating an instructor)
2. Copy this zip to the Pi, then run the following with ZIP set to its path.
   The existing data directory is kept as data.before-restore.

   ZIP=backup.zip
   TMP=$(mktemp -d)
   python3 -m zipfile -e "$ZIP" "$TMP"
   SRC="$TMP/{root}"
   sudo systemctl stop robotics robotics-controller
   sudo mv /var/lib/robotics/data /var/lib/robotics/data.before-restore
   sudo cp -r "$SRC/restore/data" /var/lib/robotics/data
   sudo chmod 750 /var/lib/robotics/data
   sudo mkdir -p /var/lib/robotics/controller/firmware
   [ ! -d "$SRC/restore/controller" ] || sudo cp -r "$SRC/restore/controller/." /var/lib/robotics/controller/
   [ ! -f /var/lib/robotics/controller/boards.json ] || sudo chmod 600 /var/lib/robotics/controller/boards.json
   [ ! -f "$SRC/restore/droids.yml" ] || sudo install -m 644 "$SRC/restore/droids.yml" /etc/robotics/droids.yml
   sudo chown -R robotics:robotics /var/lib/robotics/data /var/lib/robotics/controller
   sudo systemctl start robotics robotics-controller
   rm -rf "$TMP"

Accounts and passwords are as they were; everyone has to log in again.

Not in this backup: lessons and code (in the git repo) and /etc/robotics/server.env, which provisioning
recreates. Reapply any changes you had made to it (port, build limits).
"""


def _add(zf: zipfile.ZipFile, path: Path, name: str) -> None:
    # strict_timestamps=False: a Pi without a clock battery can stamp files before 1980.
    info = zipfile.ZipInfo.from_file(path, name, strict_timestamps=False)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16  # revisions are read-only on disk; don't extract them that way
    zf.writestr(info, path.read_bytes())


def _add_source(zf, accounts: Accounts, projects: Projects, ids: list[str], prefix: str = "") -> None:
    students = sorted(accounts.students(), key=lambda s: s["login"])
    for lid in ids:
        zf.writestr(f"{prefix}{lid}/", b"")  # present even if nobody has started it
        for s in students:
            sid = s["id"]
            pj = read_json(projects.dir(sid, lid) / "project.json")
            if not pj:
                continue
            cls, base = pj["className"], f"{prefix}{lid}/{s['login']}"
            for rev in projects.revisions(sid, lid):
                path = projects.revision_path(sid, lid, cls, rev)
                if path.is_file():
                    _add(zf, path, f"{base}/revisions/{rev}/{cls}.java")
            current = projects.source_path(sid, lid, cls)
            if current.is_file():
                _add(zf, current, f"{base}/current/{cls}.java")


def _add_tree(zf: zipfile.ZipFile, root: Path, prefix: str) -> None:
    """Every regular file under root. Symlinks are skipped: student code runs as the server's user, so a
    link planted in the data directory must not pull other files into the download."""
    for dirpath, dirs, names in os.walk(root):
        dirs.sort()
        for name in sorted(names):
            path = Path(dirpath) / name
            if name.endswith(".tmp") or path.is_symlink() or not path.is_file():
                continue
            try:
                _add(zf, path, f"{prefix}/{path.relative_to(root).as_posix()}")
            except FileNotFoundError:
                pass  # removed by a running job since it was listed


def _add_data(zf: zipfile.ZipFile, data_dir: Path, prefix: str) -> None:
    # The server stays up while this runs. Copy things before what they point to (queue -> projects ->
    # builds), so everything referred to in the backup is also in it.
    first, last = ["queue"], ["workspaces", "builds"]
    skip = {"cache", ".secret_key"}  # rebuilt on demand / only signs login cookies
    present = {p.name for p in data_dir.iterdir()} - skip
    for name in sorted(present, key=lambda n: (0 if n in first else 2 + last.index(n) if n in last else 1, n)):
        path = data_dir / name
        if path.is_symlink():
            continue
        if path.is_dir():
            zf.writestr(f"{prefix}/{name}/", b"")
            _add_tree(zf, path, f"{prefix}/{name}")
        elif path.is_file() and not name.endswith(".tmp"):
            _add(zf, path, f"{prefix}/{name}")


def lesson_zip(accounts: Accounts, projects: Projects, lesson_id: str) -> IO[bytes]:
    """Every student's source for one lesson. Returns an open file positioned at the start."""
    out = tempfile.SpooledTemporaryFile(max_size=SPOOL_BYTES)
    with zipfile.ZipFile(out, "w") as zf:
        _add_source(zf, accounts, projects, [lesson_id])
    out.seek(0)
    return out


def backup_zip(cfg: Config, accounts: Accounts, lessons: Lessons, projects: Projects,
               root: str | None = None) -> IO[bytes]:
    """The full backup, under the directory `root` (default: the time now). Returns an open file at the start."""
    root = root or time.strftime(STAMP_FORMAT)
    # Include lessons with student work that are no longer defined.
    ids = sorted({m["id"] for m in lessons.list()} | {p.parent.name for p in projects.workspaces.glob("*/*/project.json")})
    out = tempfile.SpooledTemporaryFile(max_size=SPOOL_BYTES)
    with zipfile.ZipFile(out, "w") as zf:
        zf.writestr(f"{root}/README.txt", README.format(created=time.strftime("%Y-%m-%d %H:%M %Z"), root=root))
        _add_data(zf, cfg.data_dir, f"{root}/restore/data")
        boards = cfg.controller_data_dir / "boards.json"
        if boards.is_file():
            _add(zf, boards, f"{root}/restore/controller/boards.json")
        _add_tree(zf, cfg.controller_data_dir / "firmware", f"{root}/restore/controller/firmware")
        if cfg.droids_config.is_file():
            _add(zf, cfg.droids_config, f"{root}/restore/droids.yml")
        _add_source(zf, accounts, projects, ids, f"{root}/submissions/")
        notes = cfg.data_dir / NOTES_DIR
        if not notes.is_symlink():  # as in _add_tree
            _add_tree(zf, notes, f"{root}/notes")
    out.seek(0)
    return out
