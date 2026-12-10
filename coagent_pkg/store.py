"""Private files, optimistic snapshots and short OS-backed writer locks."""
import hashlib
import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path


class StateConflict(OSError):
    """A different process saved a newer snapshot."""


def private_dir(path: Path) -> Path:
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    return path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def atomic_text(path: Path, body: str) -> None:
    private_dir(path.parent)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name + ".")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def read_object(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}
    except (ValueError, UnicodeError) as exc:
        raise ValueError(f"Повреждён JSON в {path}. Оригинал сохранён.") from exc
    if not isinstance(data, dict):
        raise ValueError(f"Ожидался JSON-объект в {path}")
    return data


@contextmanager
def file_lock(path: Path, *, wait: bool = True):
    """OS releases the lock on process exit. Keep lock files to preserve inode identity."""
    private_dir(path.parent)
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    with os.fdopen(fd, "r+b") as handle:
        if os.name == "nt":
            import msvcrt
            if not os.fstat(fd).st_size:
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(fd, msvcrt.LK_LOCK if wait else msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            flags = fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB)
            fcntl.flock(fd, flags)
        # Closing the descriptor releases either kind of lock.
        yield


def private_append(path: Path, text: str) -> None:
    private_dir(path.parent)
    fd = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8") as handle:
        handle.write(text)
