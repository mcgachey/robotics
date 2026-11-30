"""Zip of student source for the instructor.

Layout: <lessonId>/<username>/revisions/<n>/<Class>.java and <lessonId>/<username>/current/<Class>.java
(`current` is the auto-saved working copy, whether or not it was ever built or submitted).
"""
from __future__ import annotations

import tempfile
import zipfile
from pathlib import Path
from typing import IO

from .accounts import Accounts
from .lessons import Lessons
from .projects import Projects
from .storage import read_json

SPOOL_BYTES = 8 * 1024 * 1024  # larger zips go to a temp file instead of memory


def _add(zf: zipfile.ZipFile, path: Path, name: str) -> None:
    # strict_timestamps=False: a Pi without a clock battery can stamp files before 1980.
    info = zipfile.ZipInfo.from_file(path, name, strict_timestamps=False)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o100644 << 16  # revisions are read-only on disk; don't extract them that way
    zf.writestr(info, path.read_bytes())


def _lessons_with_work(projects: Projects) -> set[str]:
    return {p.parent.name for p in projects.workspaces.glob("*/*/project.json")}


def export_zip(accounts: Accounts, lessons: Lessons, projects: Projects, lesson_id: str | None = None) -> IO[bytes]:
    """One lesson, or every lesson (including any that has student work but is no longer defined).
    Returns an open file positioned at the start."""
    if lesson_id is None:
        ids = sorted({m["id"] for m in lessons.list()} | _lessons_with_work(projects))
    else:
        ids = [lesson_id]
    students = sorted(accounts.students(), key=lambda s: s["login"])
    out = tempfile.SpooledTemporaryFile(max_size=SPOOL_BYTES)
    with zipfile.ZipFile(out, "w") as zf:
        for lid in ids:
            zf.writestr(f"{lid}/", b"")  # present even if nobody has started it
            for s in students:
                sid = s["id"]
                pj = read_json(projects.dir(sid, lid) / "project.json")
                if not pj:
                    continue
                cls, base = pj["className"], f"{lid}/{s['login']}"
                for rev in projects.revisions(sid, lid):
                    path = projects.revision_path(sid, lid, cls, rev)
                    if path.is_file():
                        _add(zf, path, f"{base}/revisions/{rev}/{cls}.java")
                current = projects.source_path(sid, lid, cls)
                if current.is_file():
                    _add(zf, current, f"{base}/current/{cls}.java")
    out.seek(0)
    return out
