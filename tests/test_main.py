"""Тесты coagent: чистые функции, без сети и без API-ключа.

Запуск:  python -m pytest -q
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from coagent_pkg import app as co


# ───────────────────────── утилиты ─────────────────────────
def test_clip_short_unchanged():
    assert co.clip("abc", 10) == "abc"


def test_clip_truncates():
    out = co.clip("x" * 100, 20)
    assert len(out) < 100
    assert "обрезано" in out
    assert out.startswith("x") and out.endswith("x")


def test_mask_hides_key():
    assert co.mask("sk-arena-1234567890abcdef") == "sk-a…cdef"


def test_mask_empty():
    assert co.mask("") == "—"


def test_short_path_uses_tilde():
    assert co.short_path(Path.home() / "x") == "~/x"


# ───────────────────────── конфиг ─────────────────────────
def test_defaults_have_required_keys():
    for k in ("api_key", "model", "profile", "profiles", "effort", "theme",
              "yolo", "max_steps", "max_tokens", "tool_mode"):
        assert k in co.DEFAULTS, f"нет ключа {k} в DEFAULTS"


def test_tool_mode_default_is_freehand():
    assert co.DEFAULTS["tool_mode"] == "freehand"


def test_active_schemas_freehand_is_single_bash():
    co.TOOL_MODE["mode"] = "freehand"
    names = [s["function"]["name"] for s in co.active_schemas()]
    assert names == ["bash"]


def test_active_schemas_full_has_many():
    co.TOOL_MODE["mode"] = "full"
    names = [s["function"]["name"] for s in co.active_schemas()]
    assert len(names) > 5
    assert "bash" in names
    co.TOOL_MODE["mode"] = "freehand"


# ───────────────────────── сессии ─────────────────────────
def test_session_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path)
    co.sess_reset()
    msgs = [{"role": "system", "content": "sys"},
            {"role": "user", "content": "привет"},
            {"role": "assistant", "content": "здравствуй"}]
    sid = co.sess_save({"model": "m1"}, msgs)
    assert (tmp_path / f"{sid}.json").is_file()

    data = json.loads((tmp_path / f"{sid}.json").read_text(encoding="utf-8"))
    assert data["id"] == sid
    assert data["model"] == "m1"
    assert len(data["messages"]) == 2          # system не сохраняется
    assert data["messages"][0]["content"] == "привет"

    items = co.sess_list()
    assert len(items) == 1 and items[0]["_n"] == 2


def test_session_find_by_index_and_prefix(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path)
    co.sess_reset()
    sid = co.sess_save({}, [{"role": "user", "content": "a"}])
    assert co.sess_find("1")["id"] == sid
    assert co.sess_find(sid[:8])["id"] == sid
    assert co.sess_find("нет-такой") is None


def test_session_apply_restores_messages(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path)
    co.sess_reset()
    sid = co.sess_save({}, [{"role": "user", "content": "q"},
                            {"role": "assistant", "content": "a"}])
    d = co.sess_find(sid)
    msgs = [{"role": "system", "content": "old"}]
    co.sess_apply(d, co.DEFAULTS, msgs)
    assert msgs[0]["role"] == "system"
    assert msgs[1]["content"] == "q"
    assert co.SESS["id"] == sid


# ───────────────────────── импорт транскриптов ─────────────────────────
def _transcript(tmp_path, name="20260101-000000-abcd.transcript.json"):
    msgs = [
        {"role": "system", "content": "чужой системный промпт"},
        {"role": "user", "content": "сделай что-нибудь"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "c1", "type": "function",
             "function": {"name": "bash", "arguments": "{\"cmd\": \"ls\"}"}}]},
        {"role": "tool", "tool_call_id": "c1", "content": "файл.txt"},
        {"role": "assistant", "content": "готово"},
    ]
    p = tmp_path / name
    p.write_text(json.dumps(msgs, ensure_ascii=False), encoding="utf-8")
    return p


def test_import_transcript_into_session(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    co.sess_reset()
    src = _transcript(tmp_path)
    d = co.sess_import(src)
    assert d["id"] == "20260101-000000-abcd"
    assert d["title"] == "сделай что-нибудь"
    assert all(m["role"] != "system" for m in d["messages"])
    assert len(d["messages"]) == 4
    assert (tmp_path / "sessions" / "20260101-000000-abcd.json").is_file()
    assert co.sess_list()[0]["_n"] == 4


def test_import_drops_orphan_tool_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    co.sess_reset()
    p = tmp_path / "x.transcript.json"
    p.write_text(json.dumps([
        {"role": "user", "content": "q"},
        {"role": "assistant", "content": "", "tool_calls": [
            {"id": "lost", "type": "function", "function": {"name": "bash", "arguments": "{}"}}]},
        {"role": "tool", "tool_call_id": "ghost", "content": "без вызова"},
        {"role": "assistant", "content": "ответ"},
    ], ensure_ascii=False), encoding="utf-8")
    d = co.sess_import(p)
    roles = [m["role"] for m in d["messages"]]
    assert roles == ["user", "assistant"]          # висячий вызов и tool выкинуты
    assert d["messages"][1]["content"] == "ответ"


def test_import_keeps_existing_title_and_created(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    co.sess_reset()
    src = _transcript(tmp_path)
    first = co.sess_import(src)
    first["created_at"] = "2020-01-01T00:00:00"
    (tmp_path / "sessions" / f"{first['id']}.json").write_text(
        json.dumps(first, ensure_ascii=False), encoding="utf-8")
    again = co.sess_import(src)
    assert again["created_at"] == "2020-01-01T00:00:00"
    assert again["title"] == "сделай что-нибудь"


def test_import_does_not_shrink_richer_session(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    co.sess_reset()
    src = _transcript(tmp_path)
    co.sess_import(src)
    # дописали ход в coagent — транскрипт стал короче, откатывать нельзя
    d = json.loads((tmp_path / "sessions" / "20260101-000000-abcd.json").read_text(encoding="utf-8"))
    d["messages"].append({"role": "user", "content": "ещё вопрос"})
    (tmp_path / "sessions" / "20260101-000000-abcd.json").write_text(
        json.dumps(d, ensure_ascii=False), encoding="utf-8")
    again = co.sess_import(src)
    assert len(again["messages"]) == 5
    assert again["messages"][-1]["content"] == "ещё вопрос"


def test_import_missing_file_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    with pytest.raises(FileNotFoundError):
        co.sess_import(tmp_path / "нет.json")


def test_sync_imports_newer_transcript(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    co.sess_reset()
    (tmp_path / "sessions").mkdir(parents=True, exist_ok=True)
    src = _transcript(tmp_path / "sessions")   # транскрипт лежит там, где его ищет sync
    assert co.sess_sync_transcripts() == ["20260101-000000-abcd"]
    # второй раз — уже не новее, повторно не импортируем
    assert co.sess_sync_transcripts() == []
    assert src.is_file()


def test_sync_skips_current_transcript(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "SESS_DIR", tmp_path / "sessions")
    co.sess_reset()
    _transcript(tmp_path, "current.transcript.json")
    assert co.sess_sync_transcripts() == []
    assert co.sess_list() == []


# ───────────────────────── память ─────────────────────────
def test_memory_add_and_read(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "MEM_FILE", tmp_path / "memory.md")
    assert co.mem_read() == ""
    co.mem_add("люблю matrix")
    co.mem_add("проект в ~/coagent")
    body = co.mem_read()
    assert "люблю matrix" in body and "~/coagent" in body
    assert body.count("- ") == 2


def test_memory_in_system_prompt(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "MEM_FILE", tmp_path / "memory.md")
    co.mem_add("кодовое слово КАЛЬМАР")
    prompt = co.build_system(co.DEFAULTS)
    assert "КАЛЬМАР" in prompt


# ───────────────────────── логи тулов ─────────────────────────
def test_log_tool_writes_jsonl(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "LOG_DIR", tmp_path)
    co.log_tool("bash", {"command": "echo hi"}, "hi\n[exit 0]", 0.12)
    lines = (tmp_path / "tools.jsonl").read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    rec = json.loads(lines[0])
    assert rec["tool"] == "bash" and rec["rc"] == 0 and rec["err"] is False


def test_log_tool_marks_errors(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "LOG_DIR", tmp_path)
    co.log_tool("read_file", {"path": "нет"}, "ошибка: нет файла", 0.01)
    rec = json.loads((tmp_path / "tools.jsonl").read_text(encoding="utf-8").strip())
    assert rec["err"] is True and rec["rc"] is None


# ───────────────────────── bash-тул ─────────────────────────
def test_bash_runs_and_reports_exit(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    out = co.t_bash("echo привет", timeout_s=10, description="проверка")
    assert "привет" in out and "[exit 0]" in out


def test_bash_nonzero_exit(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    out = co.t_bash("exit 3", timeout_s=10, description="код возврата")
    assert "[exit 3]" in out


def test_bash_timeout_kills(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    out = co.t_bash("sleep 30", timeout_s=1, description="таймаут")
    assert "killed after 1s" in out


def test_bash_bad_timeout_does_not_run(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    out = co.t_bash("echo x", timeout_s="не число", description="плохой таймаут")
    assert "must be a number" in out


# ───────────────────────── файловые тулы ─────────────────────────
def test_write_read_edit(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    f = tmp_path / "a.txt"
    co.t_write(str(f), "один\nдва\n")
    assert "один" in co.t_read(str(f))
    co.t_edit(str(f), "два", "три")
    assert "три" in f.read_text(encoding="utf-8")


def test_edit_requires_unique_match(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    f = tmp_path / "b.txt"
    f.write_text("x x", encoding="utf-8")
    out = co.t_edit(str(f), "x", "y")
    assert "ровно 1" in out
    assert f.read_text(encoding="utf-8") == "x x"


def test_list_dir_and_find(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "x.py").write_text("", encoding="utf-8")
    assert "sub/" in co.t_ls(str(tmp_path))
    assert "x.py" in co.t_find("*.py", str(tmp_path))


def test_grep_finds_pattern(tmp_path, monkeypatch):
    monkeypatch.setitem(co.STATE, "cwd", tmp_path)
    (tmp_path / "c.py").write_text("def hello():\n    pass\n", encoding="utf-8")
    assert "hello" in co.t_grep("def hello", str(tmp_path))


# ───────────────────────── метрики ─────────────────────────
def test_fmt_tok():
    assert co.fmt_tok(999) == "999"
    assert co.fmt_tok(1500) == "1.5k"
    assert co.fmt_tok(2_500_000) == "2.5M"


# ───────────────────────── регрессии ─────────────────────────
def test_sess_list_ignores_transcript(tmp_path, monkeypatch):
    """transcript.json — это список сообщений, а не сессия: не должен ронять /sessions."""
    monkeypatch.setattr(co, "SESS_DIR", tmp_path)
    co.sess_reset()
    sid = co.sess_save({}, [{"role": "user", "content": "привет"}])
    (tmp_path / "current.transcript.json").write_text(
        json.dumps([{"role": "user", "content": "x"}]), encoding="utf-8")
    (tmp_path / "20260101-000000-aaaa.transcript.json").write_text(
        json.dumps([{"role": "user", "content": "y"}]), encoding="utf-8")
    (tmp_path / "битый.json").write_text("{не json", encoding="utf-8")
    (tmp_path / "не-сессия.json").write_text(json.dumps({"foo": 1}), encoding="utf-8")

    items = co.sess_list()
    assert [d["id"] for d in items] == [sid]
    assert co.sess_find("")["id"] == sid


def test_spill_writes_file_for_big_output(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "LOG_DIR", tmp_path)
    big = "y" * 20000
    out = co.spill(big)
    assert "logs/spill" in out or "spill" in out
    files = list((tmp_path / "spill").glob("*.txt"))
    assert len(files) == 1
    assert files[0].read_text(encoding="utf-8") == big
    assert len(out) < len(big)


def test_spill_keeps_small_output(tmp_path, monkeypatch):
    monkeypatch.setattr(co, "LOG_DIR", tmp_path)
    assert co.spill("коротко") == "коротко"
    assert not (tmp_path / "spill").exists()


def test_loop_guard_warns_on_third_repeat():
    h = []
    assert co.loop_guard(h, "bash", '{"command":"ls"}') is None
    assert co.loop_guard(h, "bash", '{"command":"ls"}') is None
    assert "3 раза" in co.loop_guard(h, "bash", '{"command":"ls"}')
    co.loop_guard(h, "bash", '{"command":"ls"}')
    assert "Пятый" in co.loop_guard(h, "bash", '{"command":"ls"}')


def test_loop_guard_resets_on_different_call():
    h = []
    for _ in range(2):
        co.loop_guard(h, "bash", '{"command":"ls"}')
    assert co.loop_guard(h, "bash", '{"command":"pwd"}') is None


def test_base_url_and_provider_label():
    cfg = {"base_url": "https://api.openai.com/v1/", "key_env": "OPENAI_API_KEY"}
    assert co.base_url(cfg) == "https://api.openai.com/v1"
    assert not co.is_arena(cfg)
    assert co.provider_label(cfg) == "api.openai.com"
    assert co.key_env_name(cfg) == "OPENAI_API_KEY"


def test_base_url_defaults_to_arena():
    assert co.base_url({}) == co.ARENA_BASE_URL
    assert co.is_arena({})
    assert co.provider_label({}) == "Arena.ai"
