"""Run the explicitly selected Bash, with private output spooling."""
import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from .permissions import sandbox_prefix
from .store import private_dir


def bash_path() -> str | None:
    return shutil.which("bash")


def stop_process(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        try:
            result = subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                                    capture_output=True, timeout=5, check=False)
            if result.returncode and proc.poll() is None:
                proc.kill()
        except (OSError, subprocess.TimeoutExpired):
            proc.kill()
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    proc.wait(timeout=5)


def execute(command: str, cwd: Path, seconds: int, directory: Path, key_env: str = "", *, isolated: bool = False) -> str:
    bash = bash_path()
    if not bash:
        return "ошибка: Bash не найден в PATH (Windows: установите Git Bash или используйте WSL)"
    env = {k: os.environ[k] for k in (
        "PATH", "HOME", "USER", "LOGNAME", "SHELL", "PREFIX", "TMPDIR", "TMP", "TEMP",
        "LANG", "LANGUAGE", "LC_ALL", "LC_CTYPE", "TERM", "TERMUX_VERSION", "ANDROID_ROOT",
        "ANDROID_DATA", "LD_LIBRARY_PATH", "LD_PRELOAD", "SYSTEMROOT", "WINDIR",
        "COMSPEC", "PATHEXT", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "VIRTUAL_ENV",
    ) if k in os.environ and k.casefold() != key_env.casefold()}
    argv = [*sandbox_prefix(cwd), "--", "/bin/bash", "-c", command] if isolated else [bash, "-c", command]
    private_dir(directory)
    fd, name = tempfile.mkstemp(prefix="bash-", suffix=".txt", dir=directory)
    path = Path(name)
    keep = False
    try:
        with os.fdopen(fd, "wb") as output:
            proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.STDOUT,
                                    start_new_session=os.name != "nt")
            try:
                proc.wait(timeout=seconds)
                status = f"[exit {proc.returncode}]"
            except subprocess.TimeoutExpired:
                stop_process(proc)
                status = f"[killed after {seconds}s]"
            except BaseException:
                stop_process(proc)
                raise
        with path.open("rb") as source:
            size = os.fstat(source.fileno()).st_size
            if size <= 8000:
                body = source.read().decode("utf-8", "replace").strip()
            else:
                head = source.read(3000).decode("utf-8", "replace")
                source.seek(-3000, os.SEEK_END)
                tail = source.read(3000).decode("utf-8", "replace")
                keep = True
                body = f"{head}\n… [{size} bytes] …\n{tail}\n[полный вывод: {path}]"
        return f"{body or '(no output)'}\n{status}"
    finally:
        if not keep:
            path.unlink(missing_ok=True)
