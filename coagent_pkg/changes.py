"""Compare Git worktree state before and after one agent turn."""
import os
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path


def git(directory: Path, *args: str) -> bytes | None:
    if not shutil.which("git"):
        return None
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    try:
        result = subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(directory), *args],
                                env=env, capture_output=True, timeout=8, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def status(directory: Path) -> dict | None:
    root = git(directory, "rev-parse", "--show-toplevel")
    if root is None:
        return None
    path = Path(os.fsdecode(root.rstrip(b"\r\n"))).resolve()
    raw = git(path, "status", "--porcelain=v1", "-z", "--no-renames", "--untracked-files=all")
    if raw is None:
        return None
    entries = {}
    for line in raw.split(b"\0"):
        if len(line) < 4:
            continue
        name = os.fsdecode(line[3:])
        file = path / name
        signature = None
        try:
            if file.is_file() and file.resolve().is_relative_to(path) and file.stat().st_size <= 8_000_000:
                signature = sha256(file.read_bytes()).hexdigest()
        except OSError:
            pass
        entries[name] = [line[:2].decode("ascii"), signature]
    return entries


def overview(before: dict | None, after: dict | None) -> dict | None:
    if before is None or after is None:
        return None
    return {"changed": sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name)),
            "preexisting": sorted(before)}
