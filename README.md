# robotics

Phase 0: a classroom server on a Raspberry Pi where students write Java in a browser, build and test it, and submit.
Plans: `docs/plans/phase_0/` (`plan.md`, `build_server.md`).

## Layout

| Path | What |
|------|------|
| `api/` | `robotics-api.jar` (Program, Robot, MockRobot, ProgramRunner) and the JUnit harness (Java 8 target) |
| `server/` | Flask app: accounts, lessons, projects, build/test jobs, submit queue |
| `web/` | npm workspaces: `common`, `ide` (student, Monaco), `instructor` |
| `lessons/lesson0/` | Hello World lesson: `lesson.json`, `starter/`, `tests/` |
| `scripts/` | `deploy`, `self-check`, `acceptance-test` |
| `deps/astromech.env` | Pinned `astromech_server` commit; `scripts/controller-build` fetches it and builds the ESP32 board controller (UI on port 5050, service `robotics-controller`) |
| `bin/` | `init_rp.sh`, `update_rp.sh` (Pi provisioning) |

## Develop on a laptop

Needs JDK 11+ (with `--release 8`), Python 3, Node 22.

```bash
make deps build test PREFIX=$PWD/.local     # downloads JUnit, builds jars, venv, web; runs all tests
scripts/acceptance-test                     # end-to-end check against a throw-away server
```

Run the server by hand (data in `data-dev/`), then open <http://127.0.0.1:5000/ide/> or `/instructor/`:

```bash
ROBOTICS_INSTRUCTOR_PASSWORD=pw .local/venv/bin/flask --app server.app bootstrap-instructor instructor   # once
make run PREFIX=$PWD/.local
```

Create students and lessons in the instructor page (Lesson 0 can be pasted from `lessons/lesson0`).
Web dev server with hot reload: `cd web/ide && npx vite` (proxies `/api` to port 5000).

## Running student code on a droid

The instructor page's **Run** tab lists the droid boards the Pi's board controller (`CONTROLLER_URL`, default
`http://127.0.0.1:5050`) knows about. Each droid has zero or one assigned program: pick a student, pick one of their
lessons and a built revision of it (latest first), press **Deploy**. Below the pickers, that revision's code (read-only)
sits beside its build output, or the run's output once deployed. The server runs that build in its own JVM
(`robotics.DeployRunner`, at most `DEPLOY_MAX_SEC`, default 600 s) whose `DroidRobot` drives that one board through the
controller's loopback-only `motor` / `rotate_head` / `stop` commands. **Stop** kills the run, and a stop is always sent
to the droid afterwards. Output streams to the tab like a build's. Any successful build of a revision (the student's or
the instructor's) can be deployed. This needs the droid firmware and controller from astromech_server with the `motor`
and `rotate_head` commands; bump `deps/astromech.env` to a commit that has them and reflash the boards.

## Instructor notes

Each lesson has a plain-text note, edited on the instructor page's **Instructor Notes** tab and shown read-only on the
student IDE's tab of the same name (enabled lessons only). The notes live on the server, in
`<data dir>/notes/<lessonId>.txt`, not in the repo (`lessons/<id>/notes.txt` is unrelated). Both pages poll every 5 s
while the notes are on screen. Students see a save by themselves; an instructor is offered an **Update** button, and a
save over a newer version is refused.

## On the Pi

`sudo bin/init_rp.sh [branch]` once, then `sudo bin/update_rp.sh [branch]` to update.
See `docs/plans/phase_0/build_server.md`.

## Backing up the server

```bash
bin/backup.sh <directory> <user>@<pi-address>    # from another computer, over SSH
bin/backup.sh <directory>                        # on the Pi
```

No instructor login is needed: access is by SSH and `sudo` (over SSH the user needs passwordless `sudo`). Set
`ROBOTICS_SSH_KEY` to use a particular key. It writes `<directory>/YYYY-MM-DD_HH_MM.zip`, holding one `YYYY-MM-DD_HH_MM/` directory, with the same contents as
**Download all** on the instructor's Lessons tab. It holds student work and password hashes, so keep it private.

Inside that directory:

- `submissions/<lesson>/<username>/`: `revisions/<n>/` and `current/` source, for reading.
- `notes/<lesson>.txt`: the instructor notes, for reading.
- `restore/`: accounts, projects, builds, queue, lesson and droid state. `README.txt` in the zip has the restore steps.
