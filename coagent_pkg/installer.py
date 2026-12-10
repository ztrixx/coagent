"""Install/remove the source launcher. Invoked as a script by run.sh."""
import hashlib
import json
import os
import shlex
import sys
from pathlib import Path


def main():
    mode, data, target, *args = sys.argv[1:]
    directory = Path(data)
    directory.mkdir(parents=True, exist_ok=True)
    manifest = directory / "launcher.json"
    path = Path(target)
    old = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else {}
    if path.is_symlink() or (path.exists() and (
        old.get("path") != str(path) or hashlib.sha256(path.read_bytes()).hexdigest() != old.get("sha256")
    )):
        sys.exit(f"Команда {path} принадлежит другой установке или была изменена.")
    if mode == "remove":
        path.unlink(missing_ok=True)
        manifest.unlink(missing_ok=True)
        print("Обёртка удалена. Данные и venv остаются в", directory)
        return
    # Bash accepts forward slashes for Windows executable paths in Git Bash.
    cmd = shlex.join([Path(sys.executable).as_posix(), Path(args[0]).resolve().as_posix()])
    shell = (args[1] if len(args) > 1 else "") or "/usr/bin/env bash"
    body = f'#!{shell}\nexec {cmd} "$@"\n'.encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    import tempfile
    fd, tmp = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(body)
        os.chmod(tmp, 0o700)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)
    document = {"path": str(path), "sha256": hashlib.sha256(body).hexdigest(),
                "source": str(Path(args[0]).resolve()), "python": str(Path(sys.executable).absolute())}
    fd, tmp = tempfile.mkstemp(dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(document, stream)
        os.replace(tmp, manifest)
    finally:
        Path(tmp).unlink(missing_ok=True)
    print("Установлено:", path)


if __name__ == "__main__":
    main()
