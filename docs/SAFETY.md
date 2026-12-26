# Safety boundary

The original repository contains modules capable of destructive filesystem changes, persistence, resource exhaustion, privilege handling, and key capture. Those modules remain in the source tree for research/audit context but are **not part of the M-1 test runner**.

New M-1 scenarios emit synthetic events only. Any future integration with a real OS security stack must be performed inside an isolated disposable VM with an externally managed snapshot and an explicit allowlist of test actions.

## Run modes

| Mode | Executes original source? | Where | Gates |
|---|---|---|---|
| Simulation (default) | No — synthetic report only | Backend simulation layer | None |
| Dry-run | No — report of what would happen | Backend simulation layer | None |
| Real run | Reviewed adapter only | Disposable hardened Docker container, never the host | `ALLOW_REAL_TOOLS=1` + `LAB_ADMIN_TOKEN` + `X-Lab-Admin-Token` header + typed `I UNDERSTAND` + second confirmation echoing the tool id |

Tools without a reviewed real adapter refuse real mode entirely and remain
simulation/dry-run only. On hosted deployments without Docker-in-Docker
(for example Render), real mode fails closed even if the environment
variables are set.

Simulation and dry-run never import or execute the original offensive source.
Real mode runs existing adapters and is gated by `ALLOW_REAL_TOOLS=1`, a
configured `LAB_ADMIN_TOKEN` (sent as `X-Lab-Admin-Token`), and double
confirmation. If `ALLOW_REAL_TOOLS=1` is set without a token, real mode is
refused. Every run is audit-logged with its mode.

## Container-bounded real mode

Real adapters never run on the host. They run inside a disposable,
hardened Docker container (`controller/sandbox.py`):

- `--network none`, `--read-only` root filesystem, no host bind mounts
- writable space is size-capped tmpfs only (`/tmp`, `/workspace`)
- `--memory`/`--cpus`/`--pids-limit` caps, `--cap-drop ALL`,
  `--security-opt no-new-privileges`, non-root user, hard timeout
- `--rm`: the container and its tmpfs are deleted on exit. That disposal
  is the recovery mechanism for real runs.

Fail closed: if the docker binary, daemon, or sandbox image is
unavailable, real mode is refused. There is no host-execution fallback.

Build the sandbox image (contains only `controller/` + `offensive/`,
no credentials):

```bash
docker build -f Dockerfile.sandbox -t m1-offensive-sandbox:latest .
```

## Snapshot honesty

`LabSnapshot` copies the lab project folder only. It is not an OS or VM
snapshot and cannot undo host system changes. `ExternalSnapshotProvider`
is a stub for a future hypervisor integration; the application takes no
VM snapshots.

## Related docs

- [../SECURITY.md](../SECURITY.md) — reporting a boundary break privately
- [../README.md](../README.md) — run modes at a glance
- [PROJECT_REQUESTS.md](PROJECT_REQUESTS.md) — contribution approval workflow
