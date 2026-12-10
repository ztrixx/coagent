import json
import shutil
from pathlib import Path

import pytest

from coagent_pkg import app, chatgpt, draft, memory, providers, updates


def test_plain_paste_keeps_multiline_text_and_requires_eof():
    rows = iter(["\x1b[200~  a\t ", "", "/exit", "   b\x1b[201~"])

    def readline():
        try:
            return next(rows)
        except StopIteration as exc:
            raise EOFError from exc

    item = draft.plain_draft(readline)
    assert item.text == "  a\t \n\n/exit\n   b"
    assert item.pasted and not item.is_command


def test_single_line_paste_is_not_a_slash_command():
    assert draft.Draft("/exit").is_command
    assert not draft.Draft("/exit", pasted=True).is_command


def test_compaction_preserves_full_history_and_restores_context(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "SESS_DIR", tmp_path)
    monkeypatch.setattr(app, "SESS", {"id": "", "created": "", "title": ""})
    monkeypatch.setattr(app, "TRANSCRIPT", {"path": None, "hash": ""})
    messages = [{"role": "system", "content": "system"}]
    app.add_user(messages, "первая строка\n\n    код")
    original = app.sess_save(app.DEFAULTS, messages)
    app.handle_cmd("/compact краткий контекст", app.DEFAULTS, messages)
    app.sess_save(app.DEFAULTS, messages)
    document = app.sess_find(original)
    assert document["history"] == [{"role": "user", "content": "первая строка\n\n    код"}]
    assert document["messages"] == [{"role": "user", "content": "краткий контекст"}]
    app.sess_apply(document, app.DEFAULTS, messages)
    assert messages[-1]["content"] == "краткий контекст"


def test_workspace_automatic_selection_excludes_other_project(tmp_path, monkeypatch):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    monkeypatch.setattr(app, "SESS_DIR", tmp_path / "sessions")
    monkeypatch.setattr(app, "SESS", {"id": "", "created": "", "title": ""})
    monkeypatch.setitem(app.STATE, "cwd", first)
    identifier = app.sess_save(app.DEFAULTS, [{"role": "user", "content": "first"}])
    app.sess_reset()
    monkeypatch.setitem(app.STATE, "cwd", second)
    app.sess_save(app.DEFAULTS, [{"role": "user", "content": "second"}])
    assert app.sess_find("", workspace=first)["id"] == identifier


def test_memory_keeps_source_after_edit_and_searches_per_project(tmp_path):
    folder = memory.project_notes(tmp_path, tmp_path / "p1")
    other_folder = memory.project_notes(tmp_path, tmp_path / "p2")
    ident = memory.save(folder, "Python unittest", tmp_path / "p1", "original")
    memory.save(folder, "Python pytest", tmp_path / "p1", "later", ident)
    assert memory.find(folder, "pytest")[0]["session"] == "original"
    assert memory.find(other_folder, "pytest") == []
    assert memory.find(folder, "unittest") == []


def test_responses_chatgpt_uses_namespaces_and_omits_unsupported_fields():
    suffix, body = providers.prepare("responses", {
        "model": "fixture", "max_tokens": 500, "temperature": .2,
        "messages": [{"role": "system", "content": "description"}, {"role": "user", "content": "hello"}],
        "tools": [{"function": {"name": "bash", "parameters": {}}}],
    }, plan=True)
    assert suffix == "/responses"
    assert body["tools"][0]["type"] == "namespace"
    assert body["instructions"] == "description"
    assert not body["store"] and body["stream"]
    assert not {"temperature", "max_output_tokens"} & body.keys()


def test_chatgpt_credentials_are_scoped_to_openai(monkeypatch):
    monkeypatch.setattr(chatgpt, "access_token", lambda *_: pytest.fail("must not load a token"))
    with pytest.raises(app.ApiError):
        app.hdrs({"chatgpt_account": "test", "base_url": "https://example.org/v1", "protocol": "responses"})


def test_updates_stage_verifies_and_can_restore_original(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    root = Path(__file__).resolve().parents[1]
    shutil.copy2(root / "main.py", source)
    shutil.copytree(root / "coagent_pkg", source / "coagent_pkg", ignore=shutil.ignore_patterns("__pycache__"))
    data = tmp_path / "data"
    staged = updates.stage(source, data)
    updates.switch(data, staged)
    assert updates.active_source(data) == staged / "main.py"
    updates.switch(data, None)
    assert updates.active_source(data) is None


def test_resume_reuses_completed_result():
    call = {"id": "call-1", "function": {"name": "bash", "arguments": '{"command":"echo hi"}'}}
    result = {"role": "tool", "tool_call_id": "call-1", "content": "hi", "_result": {"state": "completed"}}
    history = [{"role": "user", "content": "do a thing"},
               {"role": "assistant", "tool_calls": [call]}, result, {"role": "user", "content": "continue"}]
    key = app.call_key("bash", json.dumps({"description": "New wording", "command": "echo hi"}))
    assert app.interrupted_results(history)[key] == result


def test_refresh_stores_tokens_rotated_as_a_group(tmp_path, monkeypatch):
    config = tmp_path / "chatgpt.json"
    config.write_text(json.dumps({"accounts": {"fixture": {
        "client_id": "oaiapp_fixture", "expires_at": 0, "access_token": "expired",
        "refresh_token": "previous", "scope": chatgpt.SCOPE,
    }}}))
    monkeypatch.setattr(chatgpt, "exchange", lambda fields: {
        "access_token": "current", "refresh_token": "rotated", "expires_in": 300,
    })
    assert chatgpt.access_token(tmp_path, "fixture") == "current"
    assert json.loads(config.read_text())["accounts"]["fixture"]["refresh_token"] == "rotated"


def test_oauth_requires_explicit_plan_grant():
    with pytest.raises(ValueError, match="доступ"):
        chatgpt.validate_grant({"scope": "openid profile", "access_token": "no-plan"})
