"""Server configuration, read from the environment (see /etc/robotics/server.env)."""
import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from .storage import atomic_write_text

ROOT = Path(__file__).resolve().parent.parent  # the app dir when deployed, the repo root in development


@dataclass
class Config:
    data_dir: Path
    lessons_dir: Path  # lesson definitions: part of the source tree, read-only
    secret_key: str
    lib_dir: Path  # where robotics-api.jar etc. live
    api_jar: Path
    harness_jar: Path
    junit_jar: Path
    hamcrest_jar: Path
    web_ide: Path | None
    web_instructor: Path | None
    timeout_sec: int = 30
    max_heap_mb: int = 256
    max_output_kb: int = 256
    max_concurrent_jobs: int = 2
    max_source_kb: int = 256
    controller_url: str = "http://127.0.0.1:5050"  # the ESP32 board controller on this Pi
    controller_data_dir: Path = Path("/var/lib/robotics/controller")  # backed up with the server's data
    droids_config: Path = Path("/etc/robotics/droids.yml")
    deploy_max_sec: int = 600  # a droid run is stopped after this long
    javac: str = "javac"
    java: str = "java"
    session_cookie_secure: bool = False
    password_hash_method: str = "pbkdf2:sha256"  # tests lower the iteration count, e.g. "pbkdf2:sha256:1000"
    extra: dict = field(default_factory=dict)

    @property
    def classpath_libs(self) -> str:
        return os.pathsep.join(str(p) for p in (self.api_jar, self.junit_jar, self.hamcrest_jar))


def _find_libs(lib_dir: Path | None) -> tuple[Path, Path, Path, Path, Path]:
    """Deployed layout: everything flat in lib_dir. Development: api/build and .deps-cache."""
    if lib_dir is None:
        lib_dir = ROOT
    if (lib_dir / "robotics-api.jar").exists():
        return (lib_dir, lib_dir / "robotics-api.jar", lib_dir / "robotics-harness.jar",
                lib_dir / "junit-4.13.2.jar", lib_dir / "hamcrest-core-1.3.jar")
    return (lib_dir, lib_dir / "api/build/robotics-api.jar", lib_dir / "api/build/robotics-harness.jar",
            lib_dir / ".deps-cache/junit-4.13.2.jar", lib_dir / ".deps-cache/hamcrest-core-1.3.jar")


def _web_dir(lib_dir: Path, name: str) -> Path | None:
    """The built app: web/<name> when deployed, web/<name>/dist in a checkout (None if not built)."""
    app = lib_dir / "web" / name
    # A checkout's web/<name> has its own index.html, the unbuilt source page; package.json gives it away.
    built = app / "dist" if (app / "package.json").exists() else app
    return built if (built / "index.html").exists() else None


def load_config(overrides: dict | None = None) -> Config:
    env = dict(os.environ)
    env.update(overrides or {})
    data_dir = Path(env.get("ROBOTICS_DATA_DIR") or (ROOT / "data-dev")).resolve()
    data_dir.mkdir(parents=True, exist_ok=True)

    key = env.get("SECRET_KEY")
    if not key:  # development convenience: a persistent key beside the data (never in git)
        keyfile = data_dir / ".secret_key"
        if keyfile.exists():
            key = keyfile.read_text().strip()
        else:
            key = secrets.token_hex(32)
            atomic_write_text(keyfile, key, mode=0o600)

    lib_dir_env = env.get("ROBOTICS_LIB_DIR")
    lib_dir, api, harness, junit, hamcrest = _find_libs(Path(lib_dir_env) if lib_dir_env else None)

    def num(name: str, default: int) -> int:
        try:
            return int(env.get(name, default))
        except ValueError:
            return default

    return Config(
        data_dir=data_dir, lessons_dir=Path(env.get("ROBOTICS_LESSONS_DIR") or (ROOT / "lessons")).resolve(),
        secret_key=key, lib_dir=lib_dir,
        api_jar=api, harness_jar=harness, junit_jar=junit, hamcrest_jar=hamcrest,
        web_ide=_web_dir(lib_dir, "ide"), web_instructor=_web_dir(lib_dir, "instructor"),
        timeout_sec=num("BUILD_TIMEOUT_SEC", 30),
        max_heap_mb=num("BUILD_MAX_HEAP_MB", 256),
        max_output_kb=num("BUILD_MAX_OUTPUT_KB", 256),
        max_concurrent_jobs=num("MAX_CONCURRENT_JOBS", 2),
        controller_url=env.get("CONTROLLER_URL", "http://127.0.0.1:5050").rstrip("/"),
        # Defaults match scripts/deploy, so an already provisioned server.env needs no change.
        controller_data_dir=Path(env.get("ROBOTICS_CONTROLLER_DATA_DIR") or data_dir.parent / "controller"),
        droids_config=Path(env.get("ROBOTICS_DROIDS_CONFIG") or "/etc/robotics/droids.yml"),
        deploy_max_sec=num("DEPLOY_MAX_SEC", 600),
        password_hash_method=env.get("PASSWORD_HASH_METHOD", "pbkdf2:sha256"),
        javac=env.get("JAVAC", "javac"), java=env.get("JAVA", "java"),
    )
