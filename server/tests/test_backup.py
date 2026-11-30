"""bin/backup.sh and the server command it runs."""
import io
import os
import subprocess
import sys
import zipfile

from server.tests.conftest import REPO


def cli(env, *args):
    return subprocess.run([sys.executable, "-B", "-m", "server.backupcli", *args], cwd=REPO, capture_output=True,
                          env={**os.environ, **env})


def test_cli_writes_zip_without_touching_running_jobs(app, env, ada):
    ada.get("/api/me/projects/lesson0")
    data = app.robotics.cfg.data_dir
    job = data / "builds" / "1-abc" / "build.json"
    job.parent.mkdir(parents=True)
    job.write_text('{"status": "running"}')
    r = cli({"ROBOTICS_DATA_DIR": str(data), "SECRET_KEY": ""}, "2026-01-31_09_05")
    assert r.returncode == 0, r.stderr
    with zipfile.ZipFile(io.BytesIO(r.stdout)) as z:
        assert "2026-01-31_09_05/submissions/lesson0/ada/current/HelloWorld.java" in z.namelist()
        assert z.read("2026-01-31_09_05/restore/data/builds/1-abc/build.json") == b'{"status": "running"}'
    assert job.read_text() == '{"status": "running"}'


def test_cli_refuses_a_missing_data_dir(tmp_path):
    r = cli({"ROBOTICS_DATA_DIR": str(tmp_path / "nope")})
    assert r.returncode != 0 and not r.stdout and not (tmp_path / "nope").exists()


def test_cli_refuses_a_bad_root_name(app):
    r = cli({"ROBOTICS_DATA_DIR": str(app.robotics.cfg.data_dir)}, "../x")
    assert r.returncode != 0 and not r.stdout


def run_script(tmp_path, fake_ssh, *args, **env):
    """bin/backup.sh with a stand-in `ssh` on PATH."""
    (tmp_path / "bin").mkdir(exist_ok=True)
    ssh = tmp_path / "bin" / "ssh"
    ssh.write_text(f"#!/bin/sh\necho \"$@\" >'{tmp_path}/args'\n{fake_ssh}\n")
    ssh.chmod(0o755)
    return subprocess.run([str(REPO / "bin" / "backup.sh"), *args], capture_output=True, text=True,
                          env={**os.environ, "PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}", **env})


def test_script_saves_a_private_timestamped_zip(tmp_path):
    src = tmp_path / "src.zip"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("README.txt", "hi")
    out = tmp_path / "out dir"
    r = run_script(tmp_path, f"cat '{src}'", str(out), "me@pi", ROBOTICS_SSH_KEY="/k")
    assert r.returncode == 0, r.stderr
    [saved] = out.iterdir()
    assert r.stdout.strip() == str(saved) and saved.read_bytes() == src.read_bytes()
    assert len(saved.name) == len("2026-01-31_09_05.zip") and saved.stat().st_mode & 0o077 == 0
    args = (tmp_path / "args").read_text()
    assert "-i /k" in args
    assert args.endswith(f"-- me@pi sudo -n /opt/robotics/app/scripts/backup-export {saved.stem}\n")


def test_script_leaves_nothing_behind_on_failure(tmp_path):
    out = tmp_path / "out"
    for fake in ("echo partial; exit 255", "echo not-a-zip"):
        r = run_script(tmp_path, fake, str(out), "me@pi")
        assert r.returncode != 0 and not list(out.iterdir()), fake
