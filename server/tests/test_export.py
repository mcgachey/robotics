import io
import zipfile

from server.tests.conftest import Api, GOOD, STARTER


def files(client, path):
    r = client.call("GET", path, status=200)
    assert r.mimetype == "application/zip" and "attachment" in r.headers["Content-Disposition"]
    with zipfile.ZipFile(io.BytesIO(r.data)) as z:
        return {n: z.read(n).decode() for n in z.namelist() if not n.endswith("/")}


def test_lesson_zip_has_revisions_and_current_by_username(app, instructor, ada):
    sid = ada.get("/api/me")["id"]
    ada.get("/api/me/projects/lesson0")
    app.robotics.projects.snapshot(sid, "lesson0")
    ada.put("/api/me/projects/lesson0/source", {"source": GOOD})  # saved, never built or submitted
    want = {"lesson0/ada/revisions/1/HelloWorld.java": STARTER, "lesson0/ada/current/HelloWorld.java": GOOD}
    assert files(instructor, "/api/instructor/lessons/lesson0/download") == want
    assert files(instructor, "/api/instructor/download") == want


def test_disabled_lessons_and_students_are_still_included(app, instructor, ada):
    ada.get("/api/me/projects/lesson0")
    sid = ada.get("/api/me")["id"]
    instructor.patch(f"/api/instructor/students/{sid}", {"enabled": False})
    instructor.patch("/api/instructor/lessons/lesson0", {"enabled": False})
    assert list(files(instructor, "/api/instructor/download")) == ["lesson0/ada/current/HelloWorld.java"]


def test_empty_unknown_and_forbidden(app, instructor, ada):
    assert files(instructor, "/api/instructor/lessons/lesson0/download") == {}
    instructor.call("GET", "/api/instructor/lessons/nope/download", status=404)
    for path in ("/api/instructor/download", "/api/instructor/lessons/lesson0/download"):
        ada.call("GET", path, status=403)
        Api(app).call("GET", path, status=401)
