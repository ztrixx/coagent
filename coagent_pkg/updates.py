"""Stage a local version, switch by an atomic pointer, and keep the previous version."""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .store import atomic_text, file_lock, private_dir, read_object

POINTER = "active-release.json"


class Restart(Exception):
    def __init__(self, source: Path, data: Path, session: str, previous: dict):
        self.source = source
        self.data = data
        self.session = session
        self.previous = previous


def active_source(directory: Path) -> Path | None:
    if os.environ.get("COAGENT_SKIP_RELEASE") == "1":
        return None
    path = directory / POINTER
    if not path.is_file():
        return None
    selected = read_object(path).get("current")
    if not selected:
        return None
    root = Path(selected).resolve()
    if not root.is_relative_to((directory / "releases").resolve()):
        raise ValueError(f"Некорректный путь активного обновления: {path}")
    source = root / "main.py"
    if not source.is_file():
        raise ValueError(f"Не найдено активное обновление: {source}")
    return source


def foreground(argv: list[str], env: dict) -> int:
    with subprocess.Popen(argv, env=env) as process:
        while True:
            try:
                return process.wait()
            except KeyboardInterrupt:
                # The child shares the terminal and receives the same interruption.
                continue


def maybe_launch(directory: Path, source: Path | None, args: list[str]) -> None:
    selected = active_source(directory)
    if selected is None or (source is not None and selected == source.resolve()):
        return
    env = dict(os.environ, COAGENT_DATA_DIR=str(directory))
    raise SystemExit(foreground([sys.executable, str(selected), *args], env))


def _copy_source(source: Path, target: Path) -> None:
    for name in ("main.py", "pyproject.toml", "README.md", "LICENSE"):
        path = source / name
        if path.is_file() and not path.is_symlink():
            shutil.copy2(path, target / name)
    for name in ("coagent_pkg", "skills", "plugins"):
        origin = source / name
        if origin.is_dir() and not origin.is_symlink():
            for path in origin.rglob("*"):
                relative = path.relative_to(origin)
                if (any(part.startswith(".") or part == "__pycache__" for part in relative.parts)
                        or path.suffix not in (".py", ".md", ".example", ".json")
                        or not path.is_file() or path.is_symlink()
                        or not path.resolve().is_relative_to(origin.resolve())):
                    continue
                destination = target / name / relative
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, destination)
    if not (target / "main.py").is_file() or not (target / "coagent_pkg" / "app.py").is_file():
        raise ValueError("Ожидается локальная копия coagent с main.py и coagent_pkg/app.py.")


def stage(source: Path, data: Path) -> Path:
    releases = private_dir(data / "releases")
    candidate = Path(tempfile.mkdtemp(dir=releases, prefix="release-"))
    try:
        _copy_source(source.resolve(), candidate)
        with tempfile.TemporaryDirectory(prefix="coagent-check-") as test_root:
            env = {key: value for key, value in os.environ.items()
                   if key in ("PATH", "SYSTEMROOT", "WINDIR", "PREFIX", "HOME", "USERPROFILE", "LANG", "LC_ALL")}
            env.update(COAGENT_SKIP_RELEASE="1", COAGENT_DATA_DIR=test_root, XDG_CONFIG_HOME=test_root,
                       PYTHONIOENCODING="utf-8")
            for flag in ("--version", "--help"):
                result = subprocess.run([sys.executable, str(candidate / "main.py"), flag],
                                        cwd=test_root, env=env, capture_output=True,
                                        encoding="utf-8", errors="replace", timeout=20, check=False)
                if result.returncode:
                    raise ValueError(f"Проверка {flag} завершилась с ошибкой. {result.stderr.strip()}")
        return candidate
    except (OSError, ValueError, subprocess.TimeoutExpired, KeyboardInterrupt):
        shutil.rmtree(candidate)
        raise


def switch(data: Path, target: Path | None) -> dict:
    import json

    path = data / POINTER
    with file_lock(path.with_suffix(".lock")):
        previous = read_object(path)
        current = previous.get("current")
        document = {"current": str(target) if target is not None else None, "previous": current}
        atomic_text(path, json.dumps(document, ensure_ascii=False))
        return previous


def restart(request: Restart) -> int:
    env = dict(os.environ, COAGENT_DATA_DIR=str(request.data))
    env.pop("COAGENT_SKIP_RELEASE", None)
    code = foreground([sys.executable, str(request.source), "--resume", request.session], env)
    if code not in (0, 130):
        import json

        path = request.data / POINTER
        with file_lock(path.with_suffix(".lock")):
            installed = read_object(path)
            expected = str(request.source.parent) if request.source.is_relative_to(request.data / "releases") else None
            if installed.get("current") == expected and installed.get("previous") == request.previous.get("current"):
                atomic_text(path, json.dumps(request.previous, ensure_ascii=False))
    return code
