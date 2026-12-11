from io import StringIO
from pathlib import Path

import pytest

from coagent_pkg import app


@pytest.fixture
def terminal(monkeypatch):
    console = pytest.importorskip("rich.console").Console
    output = StringIO()

    def select(width):
        monkeypatch.setattr(app, "console", console(file=output, width=width, color_system=None))
        return output

    return select


@pytest.mark.parametrize("width", [32, 90])
def test_banner_shows_model_workspace_and_permission_at_any_width(terminal, monkeypatch, width):
    output = terminal(width)
    monkeypatch.setitem(app.STATE, "cwd", Path.home() / "a-very-long-parent-directory" / "another-directory" / "demo-project")
    cfg = dict(app.DEFAULTS, model="openai/demo", yolo=True, api_key="example-secret-value")
    app.banner(cfg)
    assert "openai/demo" in output.getvalue()
    assert "demo-project" in output.getvalue()
    assert "Полный доступ" in output.getvalue()
    assert "example-secret-value" not in output.getvalue()


def test_narrow_meter_keeps_all_metrics(terminal):
    output = terminal(32)
    app.show_meter("Шаг 3/25 · ctx ~1820", "↑1500 ↓292", "$0.001", 4.2)
    result = output.getvalue()
    for field in ("Шаг 3/25", "ctx ~1820", "↑1500 ↓292", "$0.001", "4.2 с"):
        assert field in result
    assert len(result.splitlines()) == 2


def test_narrow_toolbar_keeps_permissions_and_submit_key(terminal, monkeypatch):
    terminal(36)
    monkeypatch.setitem(app.STATE, "cwd", Path.cwd() / "long-project-name")
    cfg = dict(app.DEFAULTS, model="vendor/很长的模型名字")
    fragments = app.toolbar(cfg)
    value = "".join(part for _, part in fragments)
    assert "Подтверждения" in value
    assert "Ctrl+D" in value
    assert app.cell_len(value) < 36


def test_tool_preview_retains_exit_code_after_collapsing_log(terminal):
    output = terminal(32)
    app.show_result("\n".join([*(f"строка {n}" for n in range(10)), "[exit 17]"]), 0.12)
    text = output.getvalue()
    assert "строка 0" in text
    assert "строка 9" not in text
    assert "Код выхода 17" in text
    assert "/history tools" in text
