"""Instructor notes: one plain-text file per lesson, data/notes/<lessonId>.txt.

Instructors edit them, students read them. They are runtime data on the server, not lesson source. The version
is a hash of the file's bytes, so a change made any way (even by hand on the Pi) is noticed.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from .storage import atomic_write_bytes, lock_for

NOTES_DIR = "notes"
MAX_BYTES = 64 * 1024


class NotesError(ValueError):
    """A user-facing validation problem."""


class NotesConflict(Exception):
    """The note changed since the version the caller was editing."""


class Notes:
    """Callers pass the id of a defined lesson; it becomes a file name."""

    def __init__(self, data_dir: Path):
        self.dir = Path(data_dir) / NOTES_DIR

    def _path(self, lesson_id: str) -> Path:
        return self.dir / f"{lesson_id}.txt"

    @staticmethod
    def _view(data: bytes) -> dict:
        return {"text": data.decode("utf-8", "replace"), "version": hashlib.sha256(data).hexdigest()[:16]}

    def read(self, lesson_id: str) -> dict:
        """{"text", "version"}; a note that was never written is empty."""
        try:
            return self._view(self._path(lesson_id).read_bytes())
        except FileNotFoundError:
            return self._view(b"")

    def save(self, lesson_id: str, text: object, base_version: object) -> dict:
        if not isinstance(text, str):
            raise NotesError("The notes must be text.")
        try:
            data = text.encode("utf-8")
        except UnicodeEncodeError:
            raise NotesError("The notes contain characters that cannot be saved.")
        if len(data) > MAX_BYTES:
            raise NotesError("The notes are too long.")
        with lock_for(f"notes:{lesson_id}"):
            if self.read(lesson_id)["version"] != base_version:
                raise NotesConflict()
            atomic_write_bytes(self._path(lesson_id), data)
        return self._view(data)
