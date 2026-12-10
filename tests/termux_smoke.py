"""Offline acceptance check for both Termux entry points, paste, and Ctrl+C."""
import errno
import fcntl
import json
import os
import pty
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DRAFT = "  строка\tс табом  \n\n    код\n/exit"


class LocalModel(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.reply(b'{"data":[{"id":"smoke"}]}')

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(body)
        chunk = {"choices": [{"delta": {"tool_calls": [{
            "index": 0, "id": "smoke", "function": {"name": "bash", "arguments": json.dumps({
                "command": "printf started > marker; while :; do sleep 1; done",
                "description": "Проверка отмены в тестовой папке",
            })},
        }]}, "finish_reason": "tool_calls"}]}
        self.reply(b"data: " + json.dumps(chunk).encode() + b"\n\ndata: [DONE]\n\n")

    def reply(self, payload):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(payload)


def read_until(master, predicate, timeout=15):
    end = time.monotonic() + timeout
    output = bytearray()
    while time.monotonic() < end:
        if predicate(output):
            return
        if select.select([master], [], [], .1)[0]:
            try:
                chunk = os.read(master, 32768)
            except OSError as exc:
                if exc.errno != errno.EIO:
                    raise
                break
            if not chunk:
                break
            output.extend(chunk)
    if not predicate(output):
        raise RuntimeError(output[-2500:].decode(errors="replace") or "terminal timed out")


def main():
    bash = shutil.which("bash")
    if not bash:
        raise SystemExit("Нужен Bash.")
    termux_prefix = os.environ.get("PREFIX")
    with tempfile.TemporaryDirectory(prefix="coagent-smoke-") as temp:
        directory = Path(temp)
        env = dict(os.environ, COAGENT_DATA_DIR=str(directory / "data"),
                   XDG_CONFIG_HOME=str(directory / "config"), XDG_DATA_HOME=str(directory / "xdg"),
                   TERM="xterm-256color", PROMPT_TOOLKIT_NO_CPR="1")
        env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env["PATH"]
        # Use a disposable prefix so the smoke never replaces the user's command.
        prefix = directory / "prefix"
        (prefix / "bin").mkdir(parents=True)
        (prefix / "bin" / "bash").symlink_to(bash)
        env.update(TERMUX_VERSION="smoke", PREFIX=str(prefix))
        subprocess.run([bash, str(ROOT / "run.sh"), "--yes", "--no-deps"], env=env, check=True)
        wrapper = prefix / "bin" / "coagent"
        assert wrapper.read_text().splitlines()[0] == f"#!{prefix}/bin/bash"
        wrapper_about = subprocess.check_output([wrapper, "--about"], env=env)
        direct_about = subprocess.check_output([sys.executable, str(ROOT / "main.py"), "--about"], env=env)
        assert wrapper_about == direct_about

        # A genuine controlling TTY makes Ctrl+C reach coagent as SIGINT.
        with ThreadingHTTPServer(("127.0.0.1", 0), LocalModel) as server:
            server.requests = []
            cfg = directory / "config" / "coagent"
            cfg.mkdir(parents=True)
            (cfg / "arena.json").write_text(json.dumps({
                "workspace": str(directory), "model": "smoke", "anim": False, "buzz": False,
                "base_url": f"http://127.0.0.1:{server.server_port}/v1",
            }), encoding="utf-8")
            pid, master = pty.fork()
            if pid == 0:
                os.chdir(directory)
                if termux_prefix:
                    env["PREFIX"] = termux_prefix
                os.execve(str(wrapper), [str(wrapper), "--new", "-y"], env)
            worker = threading.Thread(target=server.serve_forever, daemon=True)
            worker.start()
            try:
                fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack("HHHH", 32, 96, 0, 0))
                read_until(master, lambda output: b"\x1b[?2004h" in output)
                os.write(master, b"\x1b[200~" + DRAFT.encode() + b"\x1b[201~")
                if select.select([master], [], [], 1)[0]:
                    os.read(master, 32768)
                assert not server.requests
                os.write(master, b"\x04")
                read_until(master, lambda output: (directory / "marker").is_file())
                os.write(master, b"\x03")
                read_until(master, lambda output: "Прервано".encode() in output)
                assert len(server.requests) == 1
                assert server.requests[0]["messages"][-1]["content"] == DRAFT
                sessions = directory / "data" / "sessions"
                doc = next(path for path in sessions.glob("*.json") if not path.name.endswith(".transcript.json"))
                result = json.loads(doc.read_text(encoding="utf-8"))
                assert result["history"][0]["content"] == DRAFT
                assert result["history"][-1]["_result"]["state"] == "unknown"
            finally:
                os.close(master)
                try:
                    os.kill(pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                os.waitpid(pid, 0)
                server.shutdown()
                worker.join(timeout=5)
        # Use a fresh process to reopen the saved transcript.
        command = [str(wrapper), "--resume", doc.stem, "--no-anim"]
        history = subprocess.check_output(command, env=env, stdin=subprocess.DEVNULL, encoding="utf-8")
        assert "строка" in history and "код" in history and "Прерван" in history.title()
        subprocess.run([bash, str(ROOT / "run.sh"), "--uninstall"], env=env, check=True)
        assert not wrapper.exists()
        print("OK: Termux launcher, equal entry points, multiline draft, Bash, Ctrl+C, resumed history.")
        print("Runtime:", termux_prefix or "Linux with a temporary Termux-style PREFIX")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    from coagent_pkg.launcher import select_interpreter

    select_interpreter(ROOT / "main.py", sys.argv[1:], script=Path(__file__).resolve())
    try:
        import prompt_toolkit  # noqa: F401
    except ImportError:
        raise SystemExit("Для проверки редактора установите coagent с интерфейсом через bash run.sh --yes.") from None
    main()
