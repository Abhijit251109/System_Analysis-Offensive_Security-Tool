"""Container-bounded execution for real-mode offensive-tool adapters.

Real mode never calls an adapter on the host. It runs the adapter inside a
disposable, hardened Docker container:

- no network, no host bind mounts, read-only root filesystem
- writable space is size-capped tmpfs only (``/tmp`` and ``/workspace``)
- memory / CPU / PID caps, all Linux capabilities dropped,
  ``no-new-privileges``, non-root user
- hard timeout; the container is removed on exit (``--rm``), and because
  all writable state is tmpfs, removal is the recovery mechanism

Fail closed: if the docker binary or daemon (or the sandbox image) is
unavailable, real mode is refused. There is deliberately no fallback to
host execution.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess

DEFAULT_IMAGE = "m1-offensive-sandbox:latest"
DEFAULT_TIMEOUT_SECONDS = 30
MEMORY_LIMIT = "256m"
CPU_LIMIT = "0.5"
PIDS_LIMIT = "64"
TMPFS_SIZE = "64m"
SANDBOX_USER = "65534:65534"  # nobody:nogroup


class SandboxUnavailable(Exception):
    """Raised when the container sandbox cannot be used; real mode refuses."""


def sandbox_image() -> str:
    return os.getenv("SANDBOX_IMAGE", DEFAULT_IMAGE)


def sandbox_timeout() -> int:
    try:
        return max(1, int(os.getenv("SANDBOX_TIMEOUT_SECONDS", DEFAULT_TIMEOUT_SECONDS)))
    except ValueError:
        return DEFAULT_TIMEOUT_SECONDS


def build_docker_command(tool_id: str, *, docker: str = "docker",
                         image: str | None = None) -> list[str]:
    """Build the hardened `docker run` argv. No host mounts, ever."""
    return [
        docker, "run",
        "--rm",
        "--network", "none",
        "--read-only",
        "--tmpfs", f"/tmp:rw,noexec,nosuid,nodev,size={TMPFS_SIZE}",
        "--tmpfs", f"/workspace:rw,noexec,nosuid,nodev,size={TMPFS_SIZE}",
        "--memory", MEMORY_LIMIT,
        "--memory-swap", MEMORY_LIMIT,
        "--cpus", CPU_LIMIT,
        "--pids-limit", PIDS_LIMIT,
        "--cap-drop", "ALL",
        "--security-opt", "no-new-privileges:true",
        "--user", SANDBOX_USER,
        "--workdir", "/workspace",
        "--env", "PYTHONDONTWRITEBYTECODE=1",
        "--env", "HOME=/tmp",
        image or sandbox_image(),
        "python", "-m", "controller.sandbox_worker", tool_id,
    ]


def _docker_binary() -> str:
    docker = shutil.which("docker")
    if not docker:
        raise SandboxUnavailable(
            "Real mode refused: docker is not installed or not on PATH. "
            "Real adapters only run inside the sandbox container; there is "
            "no host-execution fallback.")
    return docker


def _check_daemon_and_image(docker: str, image: str) -> None:
    try:
        info = subprocess.run([docker, "info"], capture_output=True,
                              text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SandboxUnavailable(
            f"Real mode refused: docker daemon check failed ({exc}).") from exc
    if info.returncode != 0:
        raise SandboxUnavailable(
            "Real mode refused: docker daemon is unavailable. Start Docker "
            "and retry; real adapters never fall back to host execution.")
    try:
        inspect = subprocess.run([docker, "image", "inspect", image],
                                 capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SandboxUnavailable(
            f"Real mode refused: sandbox image check failed ({exc}).") from exc
    if inspect.returncode != 0:
        raise SandboxUnavailable(
            f"Real mode refused: sandbox image '{image}' not found. Build it "
            "with: docker build -f Dockerfile.sandbox -t "
            f"{image} .")


def run_real_in_sandbox(tool_id: str) -> dict:
    """Run a real adapter inside the sandbox container. Fail closed."""
    docker = _docker_binary()
    image = sandbox_image()
    _check_daemon_and_image(docker, image)
    command = build_docker_command(tool_id, docker=docker, image=image)
    timeout = sandbox_timeout()
    try:
        proc = subprocess.run(command, capture_output=True, text=True,
                              timeout=timeout)
    except subprocess.TimeoutExpired:
        return {
            "adapter_result": None,
            "sandboxed": True,
            "container_removed": True,
            "network": "none",
            "host_files_modified": False,
            "error": f"Sandbox container timed out after {timeout}s and was removed.",
            "exit_code": None,
        }
    except OSError as exc:
        raise SandboxUnavailable(
            f"Real mode refused: could not start sandbox container ({exc}).") from exc

    adapter_result = None
    for line in reversed(proc.stdout.strip().splitlines()):
        try:
            adapter_result = json.loads(line)
            break
        except (ValueError, TypeError):
            continue
    return {
        "adapter_result": adapter_result,
        "sandboxed": True,
        "container_removed": True,
        "network": "none",
        "host_files_modified": False,
        "exit_code": proc.returncode,
        "stdout_tail": proc.stdout[-2000:],
        "stderr_tail": proc.stderr[-2000:],
    }
