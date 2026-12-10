"""Workspace sandbox and user-owned privilege prompts."""
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def sandbox_prefix(workspace: Path) -> list[str]:
    if platform.system() != "Linux" or not shutil.which("bwrap"):
        raise ValueError("Режим workspace требует Linux с рабочим bubblewrap.")
    workspace = workspace.resolve()
    if any(workspace == Path(path) for path in ("/", "/tmp", "/dev", "/proc", "/usr", "/etc")):
        raise ValueError("Выберите отдельный каталог проекта для режима workspace.")
    args = ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv",
            "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp",
            "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin:/bin",
            "--setenv", "LANG", "C.UTF-8"]
    for name in ("/usr", "/bin", "/lib", "/lib64", "/etc/ld.so.cache"):
        if Path(name).exists():
            args.extend(["--ro-bind", name, name])
    args.extend(["--bind", str(workspace), "/project", "--chdir", "/project"])
    return args


def verify_workspace(workspace: Path) -> None:
    try:
        result = subprocess.run([*sandbox_prefix(workspace), "--", "/bin/true"],
                                capture_output=True, timeout=10, check=False)
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Проверка bubblewrap не завершилась.") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise ValueError(f"Не удалось запустить workspace через bubblewrap. {detail}")


def sudo(argv: list[str], cwd: Path) -> int:
    executable = shutil.which("sudo")
    if os.name == "nt" or not executable or not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("Для /sudo требуется Unix-терминал с установленным sudo.")
    return subprocess.run([executable, "--", *argv], cwd=cwd, check=False).returncode
