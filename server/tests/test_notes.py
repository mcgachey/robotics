import io
import zipfile

from server.notes import MAX_BYTES
from server.tests.conftest import Api

MINE = "/api/me/notes/lesson0"
THEIRS = "/api/instructor/notes/lesson0"


def save(client, text, status=200, path=THEIRS):
    base = client.get(path)["version"]
    return client.put(path, {"text": text, "baseVersion": base}, status)


def test_instructor_writes_and_student_reads(app, instructor, ada):
    assert ada.get(MINE)["text"] == ""
    saved = save(instructor, "Step 1\n  draw a robot \u2013 <b>not markup</b>\n")
    assert ada.get(MINE) == saved == instructor.get(THEIRS)
    assert (app.robotics.cfg.data_dir / "notes" / "lesson0.txt").read_text("utf-8") == saved["text"]


def test_stale_save_is_refused(app, instructor, ada):
    base = instructor.get(THEIRS)["version"]
    instructor.put(THEIRS, {"text": "first", "baseVersion": base})
    instructor.put(THEIRS, {"text": "second", "baseVersion": base}, 409)
    instructor.put(THEIRS, {"text": "no version"}, 409)
    assert ada.get(MINE)["text"] == "first"


def test_a_change_made_on_disk_changes_the_version(app, instructor):
    before = save(instructor, "one")["version"]
    (app.robotics.cfg.data_dir / "notes" / "lesson0.txt").write_text("two")
    after = instructor.get(THEIRS)
    assert after["text"] == "two" and after["version"] != before


def test_bad_input(instructor):
    base = instructor.get(THEIRS)["version"]
    for text in (None, 7, "x" * (MAX_BYTES + 1), "\ud800"):
        instructor.put(THEIRS, {"text": text, "baseVersion": base}, 400)
    instructor.get("/api/instructor/notes/nope", 404)
    instructor.put("/api/instructor/notes/nope", {"text": "x", "baseVersion": base}, 404)


def test_permissions_and_disabled_lessons(app, instructor, ada):
    save(instructor, "hello")
    ada.get(THEIRS, 403)
    ada.put(THEIRS, {"text": "mine now", "baseVersion": ada.get(MINE)["version"]}, 403)
    Api(app).get(MINE, 401)
    Api(app).get(THEIRS, 401)
    instructor.patch("/api/instructor/lessons/lesson0", {"enabled": False})
    ada.get(MINE, 404)
    assert instructor.get(THEIRS)["text"] == "hello"  # can be prepared before the lesson is enabled


def test_full_backup_has_the_notes(instructor, lesson0):
    save(instructor, "keep me")
    r = instructor.call("GET", "/api/instructor/download", status=200)
    with zipfile.ZipFile(io.BytesIO(r.data)) as z:
        got = {n.split("/", 1)[1]: z.read(n) for n in z.namelist() if n.endswith(".txt") and "notes" in n}
    assert got == {"notes/lesson0.txt": b"keep me", "restore/data/notes/lesson0.txt": b"keep me"}
