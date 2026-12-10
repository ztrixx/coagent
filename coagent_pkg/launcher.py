"""Resolve the interpreter selected by this source installation."""
import json
import os
import sys
from pathlib import Path


def select_interpreter(source: Path, args: list[str], *, script: Path | None = None) -> None:
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "coagent"
    manifest = data / "launcher.json"
    try:
        installed = json.loads(manifest.read_text(encoding="utf-8"))
        interpreter = Path(installed["python"])
        if Path(installed["source"]).resolve() != source.resolve() or not interpreter.is_file():
            return
    except (OSError, ValueError, KeyError, TypeError):
        return
    # Do not resolve venv interpreter symlinks: they point to the system Python.
    if os.path.normcase(str(interpreter.absolute())) != os.path.normcase(sys.executable):
        os.execv(str(interpreter), [str(interpreter), str(script or source), *args])
