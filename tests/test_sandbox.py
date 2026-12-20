"""Safe tests for container-bounded real execution.

Docker/subprocess are mocked throughout: no container is started and no
hostile code is ever invoked.
"""
import subprocess
from pathlib import Path
from unittest import mock

import pytest

from controller import sandbox
from controller.offensive_executor import OffensiveToolBlocked, run_tool


def test_docker_command_is_hardened_and_mount_free():
    cmd = sandbox.build_docker_command("disk_fill", docker="/usr/bin/docker",
                                       image="m1-offensive-sandbox:latest")
    joined = " ".join(cmd)
    assert cmd[:3] == ["/usr/bin/docker", "run", "--rm"]
    assert "--network none" in joined
    assert "--read-only" in cmd
    assert "--cap-drop ALL" in joined
    assert "no-new-privileges:true" in joined
    assert "--user 65534:65534" in joined
    assert "--memory 256m" in joined
    assert "--cpus 0.5" in joined
    assert "--pids-limit 64" in joined
    # Size-capped tmpfs is the only writable space.
    tmpfs = [cmd[i + 1] for i, a in enumerate(cmd) if a == "--tmpfs"]
    assert len(tmpfs) == 2
    assert all("size=64m" in t and "noexec" in t for t in tmpfs)
    # No host mounts / privilege escalation paths.
    for forbidden in ("-v", "--volume", "--mount", "--privileged",
                      "--network host", "--pid host", "--device"):
        assert forbidden not in joined
    assert cmd[-4:] == ["python", "-m", "controller.sandbox_worker", "disk_fill"]


def test_real_mode_refuses_when_docker_missing(tmp_path: Path):
    with mock.patch.object(sandbox.shutil, "which", return_value=None):
        with pytest.raises(OffensiveToolBlocked, match="docker is not installed"):
            run_tool("disk_fill", tmp_path, mode="real")


def test_real_mode_refuses_when_daemon_unavailable(tmp_path: Path):
    def fake_run(cmd, **kwargs):
        return subprocess.CompletedProcess(cmd, returncode=1, stdout="", stderr="down")
    with mock.patch.object(sandbox.shutil, "which", return_value="/usr/bin/docker"), \
         mock.patch.object(sandbox.subprocess, "run", side_effect=fake_run):
        with pytest.raises(OffensiveToolBlocked, match="daemon is unavailable"):
            run_tool("disk_fill", tmp_path, mode="real")


def test_real_mode_refuses_when_image_missing(tmp_path: Path):
    def fake_run(cmd, **kwargs):
        rc = 0 if cmd[1] == "info" else 1
        return subprocess.CompletedProcess(cmd, returncode=rc, stdout="", stderr="")
    with mock.patch.object(sandbox.shutil, "which", return_value="/usr/bin/docker"), \
         mock.patch.object(sandbox.subprocess, "run", side_effect=fake_run):
        with pytest.raises(OffensiveToolBlocked, match="sandbox image"):
            run_tool("disk_fill", tmp_path, mode="real")


def test_real_mode_runs_only_via_sandbox_command(tmp_path: Path):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(cmd)
        if cmd[1] in ("info", "image"):
            return subprocess.CompletedProcess(cmd, returncode=0, stdout="", stderr="")
        # The docker run invocation: worker prints one JSON line.
        assert kwargs.get("timeout") == sandbox.sandbox_timeout()
        return subprocess.CompletedProcess(
            cmd, returncode=0,
            stdout='{"adapter": "bounded_disk_fill", "real_code_executed": true}\n',
            stderr="")

    with mock.patch.object(sandbox.shutil, "which", return_value="/usr/bin/docker"), \
         mock.patch.object(sandbox.subprocess, "run", side_effect=fake_run):
        result = run_tool("disk_fill", tmp_path, mode="real")
    assert result["mode"] == "real"
    assert result["sandboxed"] is True
    assert result["host_files_modified"] is False
    assert result["adapter_result"]["adapter"] == "bounded_disk_fill"
    run_cmds = [c for c in calls if c[1] == "run"]
    assert len(run_cmds) == 1
    assert "--network" in run_cmds[0] and "none" in run_cmds[0]


def test_sandbox_timeout_is_reported_not_host_fallback(tmp_path: Path):
    def fake_run(cmd, **kwargs):
        if cmd[1] in ("info", "image"):
            return subprocess.CompletedProcess(cmd, returncode=0, stdout="", stderr="")
        raise subprocess.TimeoutExpired(cmd, kwargs.get("timeout", 30))

    with mock.patch.object(sandbox.shutil, "which", return_value="/usr/bin/docker"), \
         mock.patch.object(sandbox.subprocess, "run", side_effect=fake_run):
        result = run_tool("disk_fill", tmp_path, mode="real")
    assert result["sandboxed"] is True
    assert "timed out" in result["error"]


@pytest.mark.parametrize("mode", ["simulation", "dry_run"])
def test_safe_modes_do_not_touch_docker(tmp_path: Path, mode):
    with mock.patch.object(sandbox.shutil, "which",
                           side_effect=AssertionError("docker consulted")), \
         mock.patch.object(sandbox.subprocess, "run",
                           side_effect=AssertionError("subprocess used")):
        result = run_tool("disk_fill", tmp_path, mode=mode)
    assert result["mode"] == mode
    assert result["original_source_executed"] is False
