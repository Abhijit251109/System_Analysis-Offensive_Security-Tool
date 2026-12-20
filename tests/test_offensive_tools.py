"""Safe tests for offensive-tool modes.

These tests must never invoke real hostile code: simulation/dry-run only,
plus refusal paths for real mode.
"""
import sys
from pathlib import Path

import pytest

from controller.offensive_executor import (
    OffensiveToolBlocked,
    run_in_disposable_workspace,
    validate_real_request,
)
from controller.offensive_registry import get_tool, list_tools

HOSTILE_MODULES = [
    "offensive.collection.disk_fill",
    "offensive.collection.keylogger",
    "offensive.collection.os_destroyer",
    "offensive.crypto.encryptor1",
    "offensive.platform_mod.elevate",
]


def test_registry_contains_real_source_inventory():
    ids = {tool["id"] for tool in list_tools()}
    assert {"keylogger", "os_destroyer", "disk_fill", "encryption", "platform_probe"} <= ids
    # Honest text: no blanket "never executed" claim for real-capable tools.
    assert "never imported or executed" not in get_tool("disk_fill").description


@pytest.mark.parametrize("mode", ["simulation", "dry_run"])
@pytest.mark.parametrize("tool_id", ["disk_fill", "os_destroyer", "keylogger", "encryption"])
def test_safe_modes_never_import_hostile_modules(tmp_path: Path, mode, tool_id):
    before = {name for name in HOSTILE_MODULES if name in sys.modules}
    result = run_in_disposable_workspace(tool_id, f"test-{mode}", tmp_path, mode=mode)
    after = {name for name in HOSTILE_MODULES if name in sys.modules}
    assert after == before
    assert result["mode"] == mode
    assert result["original_source_executed"] is False
    assert result["workspace_removed_on_exit"] is True
    assert not list(tmp_path.glob("m1-offensive-*"))


def test_dry_run_reports_plan_and_touches_nothing(tmp_path: Path):
    result = run_in_disposable_workspace("disk_fill", "dry", tmp_path, mode="dry_run")
    assert result["dry_run"] is True
    assert result["plan"]
    # Only the audit log may exist under the runtime root.
    assert {p.name for p in tmp_path.rglob("*") if p.is_file()} == {"offensive-tools.jsonl"}


def test_real_mode_refused_for_simulation_only_tool(tmp_path: Path):
    with pytest.raises(OffensiveToolBlocked):
        run_in_disposable_workspace("os_destroyer", "real-blocked", tmp_path, mode="real")


def test_real_validation_refusals(monkeypatch):
    kwargs = dict(confirm=True, confirmation_text="I UNDERSTAND",
                  confirm_real=True, confirm_tool_id="disk_fill")
    monkeypatch.delenv("ALLOW_REAL_TOOLS", raising=False)
    monkeypatch.delenv("LAB_ADMIN_TOKEN", raising=False)
    assert "disabled" in validate_real_request("disk_fill", **kwargs)

    monkeypatch.setenv("ALLOW_REAL_TOOLS", "1")
    assert "LAB_ADMIN_TOKEN" in validate_real_request("disk_fill", **kwargs)

    monkeypatch.setenv("LAB_ADMIN_TOKEN", "test-token")
    assert validate_real_request("disk_fill", **{**kwargs, "confirm_real": False})
    assert validate_real_request("disk_fill", **{**kwargs, "confirm_tool_id": "other"})
    assert validate_real_request("disk_fill", **{**kwargs, "confirmation_text": "yes"})
    # Simulation-only tool refused even with every confirmation.
    assert "refused" in validate_real_request(
        "os_destroyer", **{**kwargs, "confirm_tool_id": "os_destroyer"})
    # Fully confirmed real-capable tool passes validation (not executed here).
    assert validate_real_request("disk_fill", **kwargs) is None


def test_unknown_mode_rejected(tmp_path: Path):
    with pytest.raises(ValueError):
        run_in_disposable_workspace("disk_fill", "bad-mode", tmp_path, mode="yolo")
