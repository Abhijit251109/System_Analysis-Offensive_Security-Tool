# Security policy

M-1 is a controlled cybersecurity **learning lab**. Its safety boundary is
the product: simulation and dry-run never import or execute the original
offensive source, and the few reviewed real adapters run only inside a
disposable, hardened Docker container behind multiple gates. A way to break
that boundary is exactly the kind of report this policy exists for.

## Supported versions

Only the latest `master` is supported. There are no maintained release
branches; please confirm an issue still exists on current `master` before
reporting.

## Reporting a vulnerability

Please report privately — **do not open a public issue or pull request**
for a security problem, and do not post exploit details publicly.

Use GitHub's private vulnerability reporting for this repository
(**Security → Report a vulnerability**) if it is available. If that option
is not shown, open a minimal public issue asking for a private contact
channel, without including technical details.

A useful report includes:

- What boundary you broke (for example: real execution on the host, a gate
  bypass, sandbox escape, secret exposure, or unauthorised push via the
  contribution workflow)
- Steps to reproduce, with the run mode and configuration used
  (`ALLOW_REAL_TOOLS`, token header, confirmations) — **never include a
  real `LAB_ADMIN_TOKEN` or any other secret**
- The commit you tested and the impact you observed

This is a solo student-maintained learning project: there is **no SLA and
no bug bounty**. Reports are read and acted on as time allows, and credit
is given in the fix commit if you want it.

## In scope

- Bypassing the real-mode gates (`ALLOW_REAL_TOOLS=1`, `LAB_ADMIN_TOKEN` /
  `X-Lab-Admin-Token`, typed `I UNDERSTAND`, second confirmation)
- Escaping the sandbox container (network access, host mounts, host
  filesystem or process access, resource-cap bypass)
- Simulation or dry-run importing/executing original offensive source
- Tools without a reviewed real adapter reaching real execution
- Secret exposure (tokens in the repo, logs, audit output, or the frontend
  bundle) and credential-file staging bypasses in the contribution flow
- Author-approval bypass in the `.m1request` / `APPROVE AND PUSH` workflow
  (writing outside `offensive/extensions/...` / `defensive/extensions/...`,
  force-push, or push without explicit author approval)

## Out of scope

- The mere presence of offensive-looking source in the tree — it is kept
  for audit/research context and is not executed by simulation/dry-run
- Running real mode on a public deployment against the documented warning,
  or with a weak/shared `LAB_ADMIN_TOKEN` you chose
- Vulnerabilities in third-party services (GitHub, Render, Docker) or in
  dependencies with no exploitable path through this code — report those
  upstream; a heads-up here is still welcome
- Denial of service against your own local lab instance, social
  engineering, and compromised maintainer/contributor accounts

## Security design summary

- **Simulation (default) / dry-run:** synthetic or report-only; original
  source is never imported or executed.
- **Real run:** reviewed adapters only, inside a disposable hardened
  Docker container (`--network none`, no host mounts, read-only rootfs,
  size-capped tmpfs, memory/CPU/PID caps, `--cap-drop ALL`,
  `no-new-privileges`, non-root, timeout, `--rm`). Fails closed if Docker
  or the sandbox image is unavailable; no host fallback.
- **Gates:** `ALLOW_REAL_TOOLS=1` **and** a configured `LAB_ADMIN_TOKEN`,
  a matching `X-Lab-Admin-Token` header, typed `I UNDERSTAND`, and a
  second confirmation echoing the tool id. Runs are audit-logged by mode.
- **Secrets:** keep `LAB_ADMIN_TOKEN` in a local `.env` only, never commit
  it, and never put backend secrets in `VITE_*` variables (they are bundled
  into browser JavaScript). The sandbox image contains only `controller/`
  + `offensive/` and no credentials.
- **Contributions:** files stage in browser IndexedDB, travel as a
  `.m1request` bundle, and are pushed only after author review and the
  exact phrase `APPROVE AND PUSH`, restricted to the extension paths.

Full boundary: [docs/SAFETY.md](docs/SAFETY.md). Deployment notes:
[DEPLOYMENT.md](DEPLOYMENT.md).
