"""Regression checks against the CLI and a fake API on loopback."""
import json
import os
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from coagent_pkg import app as co

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(not shutil.which("bash"), reason="Bash is required for end-to-end tests")


@pytest.fixture
def local_api(tmp_path):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def respond(self, code, payload, headers=None):
            self.send_response(code)
            for name, value in (headers or {}).items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(payload.encode())

        def do_GET(self):
            state["auth"].append(self.headers.get("Authorization"))
            self.respond(200, '{"data":[{"id":"test"}]}')

        def do_POST(self):
            state["auth"].append(self.headers.get("Authorization"))
            state["requests"].append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            code, answer, headers = state["responses"].pop(0)
            self.respond(code, answer, headers)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state = {"responses": [], "requests": [], "auth": []}
    env = dict(os.environ, COAGENT_DATA_DIR=str(tmp_path / "data"), XDG_CONFIG_HOME=str(tmp_path / "cfg"),
               NO_PROXY="localhost,127.0.0.1", ARENA_API_KEY="old-env-key", PYTHONIOENCODING="utf-8")
    argv = [sys.executable, str(ROOT / "main.py"), "--no-anim", "--new",
            "--base-url", f"http://127.0.0.1:{server.server_port}/v1", "-m", "test"]
    try:
        yield state, env, argv
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def event(delta, finish=None, done=True):
    chunk = json.dumps({"choices": [{"delta": delta, "finish_reason": finish}]}, ensure_ascii=False)
    return 200, f"data: {chunk}\n\n" + ("data: [DONE]\n\n" if done else ""), {}


def tool_event(command):
    args = json.dumps({"command": command, "description": "test"})
    return event({"tool_calls": [{"index": 0, "id": "a", "function": {"name": "bash", "arguments": args}}]}, "tool_calls")


def cli(local_api, tmp_path, *flags):
    _, env, argv = local_api
    return subprocess.run([*argv, *flags, "--", "Привет\nмир"], env=env, cwd=tmp_path,
                          capture_output=True, text=True, encoding="utf-8", timeout=12)


def test_endpoint_key_isolation_no_save_and_unicode(local_api, tmp_path):
    state, env, _ = local_api
    config = Path(env["XDG_CONFIG_HOME"]) / "coagent" / "arena.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps({"api_key": "old-file-key", "yolo": True}), encoding="utf-8")
    state["responses"] = [event({"content": "готово"}, "stop")]
    result = cli(local_api, tmp_path, "--no-save")
    assert result.returncode == 0, result.stderr
    assert state["auth"] == [None, None]
    assert state["requests"][0]["messages"][-1]["content"] == "Привет\nмир"
    assert not list((tmp_path / "data").rglob("*.json*"))


@pytest.mark.parametrize("response", [
    (503, "busy", {"Retry-After": "99"}),
    event({"content": "неполный текст"}, done=False),
    event({"content": "length"}, "length"),
    event({"tool_calls": [{"id": "a", "function": {"name": "bash", "arguments": "{"}}]}, "tool_calls"),
])
def test_failed_stream_is_nonzero(response, local_api, tmp_path):
    state, _, _ = local_api
    state["responses"] = [response]
    result = cli(local_api, tmp_path, "-y")
    assert result.returncode == 1
    assert "неполный текст" not in result.stdout
    assert not list((tmp_path / "data" / "logs").glob("*.jsonl"))


def test_429_retry_then_success(local_api, tmp_path):
    state, _, _ = local_api
    state["responses"] = [(429, "", {"Retry-After": "0"}), event({"content": "done"}, "stop")]
    assert cli(local_api, tmp_path).returncode == 0
    assert len(state["requests"]) == 2


def test_denied_even_with_old_yolo_config(local_api, tmp_path):
    state, env, _ = local_api
    config = Path(env["XDG_CONFIG_HOME"]) / "coagent" / "arena.json"
    config.parent.mkdir(parents=True)
    config.write_text('{"yolo":true}', encoding="utf-8")
    state["responses"] = [tool_event("echo ok > marker")]
    result = cli(local_api, tmp_path)
    assert result.returncode == 3
    assert not (tmp_path / "marker").exists()


def test_successful_tool_result_survives_api_error(local_api, tmp_path):
    state, _, _ = local_api
    state["responses"] = [tool_event('test -n "$BASH_VERSION" && printf wow'), (503, "busy", {"Retry-After": "99"})]
    assert cli(local_api, tmp_path, "-y").returncode == 1
    saved = next(p for p in (tmp_path / "data" / "sessions").glob("*.json") if not p.name.endswith(".transcript.json"))
    messages = json.loads(saved.read_text(encoding="utf-8"))["messages"]
    assert messages[-1]["role"] == "tool" and "wow" in messages[-1]["content"]


def test_edit_visible_on_next_request(local_api, tmp_path):
    state, _, _ = local_api
    state["responses"] = [tool_event(
        """for file in data/sessions/*.transcript.json; do printf '[{"role":"user","content":"compacted"}]' > "$file"; done"""
    ), event({"content": "done"}, "stop")]
    assert cli(local_api, tmp_path, "-y").returncode == 0
    request = state["requests"][1]["messages"]
    assert [m["role"] for m in request] == ["system", "user", "assistant", "tool"]
    assert "Framework meter:" in request[0]["content"]
    assert request[1]["content"] == "compacted"


def test_stale_session_cannot_overwrite(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path)
    co.sess_reset()
    messages = [{"role": "user", "content": "first"}]
    sid = co.sess_save(co.DEFAULTS, messages)
    old = co.sess_find(sid)
    co.sess_save(co.DEFAULTS, messages + [{"role": "assistant", "content": "new"}])
    co.sess_apply(old, co.DEFAULTS, messages)
    with pytest.raises(co.StateConflict):
        co.sess_save(co.DEFAULTS, messages)
    assert co.sess_find(sid)["messages"][-1]["content"] == "new"


def test_max_steps_is_hard_in_auto_mode(local_api, tmp_path):
    state, env, _ = local_api
    config = Path(env["XDG_CONFIG_HOME"]) / "coagent" / "arena.json"
    config.parent.mkdir(parents=True)
    config.write_text('{"max_steps":1}', encoding="utf-8")
    state["responses"] = [tool_event("printf done")]
    result = cli(local_api, tmp_path, "-y")
    assert result.returncode == 2
    assert len(state["requests"]) == 1


def test_unapproved_python_plugin_does_not_load(local_api, tmp_path):
    state, _, _ = local_api
    plugin_dir = tmp_path / "data" / "plugins"
    plugin_dir.mkdir(parents=True)
    (plugin_dir / "demo.py").write_text(
        'from pathlib import Path\nPath("loaded").touch()\n', encoding="utf-8")
    state["responses"] = [event({"content": "ok"}, "stop")]
    result = cli(local_api, tmp_path, "--tools", "full")
    assert result.returncode == 0
    assert not (tmp_path / "loaded").exists()


def test_resumed_turn_does_not_repeat_completed_bash(local_api, tmp_path):
    state, _, _ = local_api
    command = "printf x >> executed.log"
    state["responses"] = [tool_event(command), (503, "busy", {"Retry-After": "99"})]
    assert cli(local_api, tmp_path, "-y").returncode == 1
    sessions = tmp_path / "data" / "sessions"
    file = next(p for p in sessions.glob("*.json") if not p.name.endswith(".transcript.json"))
    state["responses"] = [tool_event(command), event({"content": "done"}, "stop")]
    assert cli(local_api, tmp_path, "-y", "--resume", file.stem).returncode == 0
    assert (tmp_path / "executed.log").read_text() == "x"
    history = json.loads(file.read_text())["history"]
    assert any(row.get("_result", {}).get("reused") for row in history)


def test_responses_calls_roundtrip(local_api, tmp_path):
    state, _, _ = local_api

    def response(*events):
        return 200, "".join("data: " + json.dumps(item) + "\n\n" for item in events), {}

    state["responses"] = [
        response({"type": "response.output_item.added", "output_index": 0,
                  "item": {"type": "function_call", "call_id": "fixture", "name": "bash"}},
                 {"type": "response.function_call_arguments.delta", "output_index": 0,
                  "delta": '{"command":"printf native","description":"check"}'},
                 {"type": "response.completed", "response": {"usage": {"input_tokens": 3, "output_tokens": 1}}}),
        response({"type": "response.output_text.delta", "delta": "done"},
                 {"type": "response.completed", "response": {}}),
    ]
    result = cli(local_api, tmp_path, "-y", "--protocol", "responses")
    assert result.returncode == 0, result.stdout
    items = state["requests"][1]["input"]
    assert items[-1]["type"] == "function_call_output" and "native" in items[-1]["output"]
