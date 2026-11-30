import io
import re
import zipfile

from server.app import create_app

from server.tests.conftest import Api, GOOD, STARTER


def unrooted(names):
    """Names of a full backup without its timestamp directory (which everything must be under)."""
    roots = {n.split("/", 1)[0] for n in names}
    assert len(roots) == 1 and re.fullmatch(r"\d{4}-\d\d-\d\d_\d\d_\d\d", min(roots)), roots
    return {n.split("/", 1)[1]: n for n in names}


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
    full = files(instructor, "/api/instructor/download")
    inner = unrooted(full)
    assert {n[len("submissions/"):]: full[full_name] for n, full_name in inner.items()
            if n.startswith("submissions/")} == want


def test_disabled_lessons_and_students_are_still_included(app, instructor, ada):
    ada.get("/api/me/projects/lesson0")
    sid = ada.get("/api/me")["id"]
    instructor.patch(f"/api/instructor/students/{sid}", {"enabled": False})
    instructor.patch("/api/instructor/lessons/lesson0", {"enabled": False})
    names = [n for n in unrooted(files(instructor, "/api/instructor/download")) if n.startswith("submissions/")]
    assert names == ["submissions/lesson0/ada/current/HelloWorld.java"]


def test_empty_unknown_and_forbidden(app, instructor, ada):
    assert files(instructor, "/api/instructor/lessons/lesson0/download") == {}
    instructor.call("GET", "/api/instructor/lessons/nope/download", status=404)
    for path in ("/api/instructor/download", "/api/instructor/lessons/lesson0/download"):
        ada.call("GET", path, status=403)
        Api(app).call("GET", path, status=401)


def test_backup_restores_into_an_empty_server(app, env, instructor, ada, tmp_path):
    cfg = app.robotics.cfg
    sid = ada.get("/api/me")["id"]
    ada.put("/api/me/projects/lesson0/source", {"source": GOOD})
    app.robotics.projects.snapshot(sid, "lesson0")
    # Stand-ins for a finished build and its submission (a real one needs a JDK).
    (cfg.data_dir / "builds" / "1-abc").mkdir(parents=True)
    (cfg.data_dir / "builds" / "1-abc" / "artifact.jar").write_bytes(b"jar")
    (cfg.data_dir / "queue").mkdir()
    (cfg.data_dir / "queue" / f"{sid}_lesson0.json").write_text(
        f'{{"studentId": "{sid}", "lessonId": "lesson0", "submittedAt": "x"}}')
    (cfg.data_dir / "cache").mkdir()
    (cfg.data_dir / "cache" / "junk").write_text("junk")
    (tmp_path / "secret").write_text("outside")
    (cfg.data_dir / "builds" / "1-abc" / "link").symlink_to(tmp_path / "secret")
    cfg.controller_data_dir.mkdir()
    (cfg.controller_data_dir / "boards.json").write_text("{}")

    r = instructor.call("GET", "/api/instructor/download", status=200)
    with zipfile.ZipFile(io.BytesIO(r.data)) as z:
        names = set(unrooted(z.namelist()))
        z.extractall(tmp_path / "out")
    [root] = (tmp_path / "out").iterdir()
    assert {"README.txt", "restore/controller/boards.json", "restore/data/builds/1-abc/artifact.jar"} <= names
    assert not any("cache" in n or ".secret_key" in n or n.endswith("link") for n in names)

    new = create_app({**env, "ROBOTICS_DATA_DIR": str(root / "restore" / "data")})
    Api(new).login("teach", "secret1")
    again = Api(new)
    again.login("ada", "pw1234")
    assert again.get("/api/me/projects/lesson0")["source"] == GOOD  # lesson is still enabled
    assert new.robotics.projects.revisions(sid, "lesson0") == [1]
    assert [e["studentId"] for e in new.robotics.projects.queue()] == [sid]
