<div align="center">

<img src="web/public/icon-512.png" alt="M-1 logo" width="110">

# 🛡️ M-1 — System Security Analysis Lab

**Observe. Detect. Contain. Verify.**

A controlled cybersecurity learning lab for watching bounded security
scenarios play out, detecting them, containing them, and checking that the
lab baseline is still intact — without putting your real machine at risk.

[![Safety boundary](https://img.shields.io/badge/safety-simulation--first-2ea44f)](#-run-modes)
[![Real mode](https://img.shields.io/badge/real%20mode-container--bounded%20%26%20gated-orange)](#-run-modes)
[![Frontend](https://img.shields.io/badge/frontend-React%2019%20%2B%20Vite-61dafb)](#-tech-stack)
[![Backend](https://img.shields.io/badge/backend-FastAPI-009688)](#-tech-stack)
[![Android](https://img.shields.io/badge/Android-PWA%20%2B%20native%20wrapper-3ddc84)](ANDROID.md)
[![CodeQL](https://img.shields.io/badge/CodeQL-enabled-blue)](.github/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)

[Run locally](#-run-locally) · [Run modes](#-run-modes) · [Safety](docs/SAFETY.md) · [Deployment](DEPLOYMENT.md) · [Security policy](SECURITY.md)

</div>

> [!WARNING]
> This repository contains original offensive-looking source for audit and
> research context. The dashboard does **not** run that source on your host.
> Simulation and dry-run never import or execute it, and the few reviewed
> real adapters run only inside a disposable, hardened Docker container —
> see [Run modes](#-run-modes). **Never enable real mode on a public
> deployment.** Only use this lab on systems you own or are authorised to test.

## ✨ Features

| | Feature | What it does |
|---|---|---|
| 📊 | **Dashboard** | Overview, Live Test, Offensive Tools, Project Requests, Incidents, Recovery and Reports in one React UI |
| 🎛️ | **Per-tool mode picker** | Every offensive tool offers **Simulation** / **Dry-run** / **Real run**, with real mode double-confirmed and gated (below) |
| 🧪 | **Simulation-first** | Default mode emits a synthetic report only — original source is not imported or executed |
| 📦 | **Container-bounded real mode** | Reviewed adapters run only in a disposable Docker sandbox: no network, no host mounts, capped resources, deleted on exit |
| 🎨 | **Themes** | Black / White / System sidebar themes, stored locally in your browser |
| 🤝 | **Contribute workflow** | Stage files locally, generate a `.m1request` bundle, and let the author review and explicitly approve any GitHub commit |
| 💬 | **Feedback workflow** | Export feedback as a local `.txt` file or open the GitHub Issues page |
| 🔒 | **Local-only staging** | Selected files stay in your browser's IndexedDB; adding a file does not upload it to the backend |
| 📱 | **Android** | Installable PWA plus a native wrapper in `android/`; falls back to a local safe simulator without the Python API |
| ↩️ | **Recovery checks** | Lab-folder snapshot/restore and baseline verification (honest limits in [docs/SAFETY.md](docs/SAFETY.md)) |

## 🎛️ Run modes

Each offensive tool can run in three modes. The picker asks before anything
real happens — twice.

| Mode | What happens | Original source executed? | Gates |
|---|---|---|---|
| 🟢 **Simulation** *(default)* | Synthetic report only | ❌ Never imported | None |
| 🟡 **Dry-run** | Reports what *would* happen, touches nothing | ❌ Never imported | None |
| 🔴 **Real run** | Existing reviewed adapter runs **only inside a disposable hardened Docker container** | ⚠️ Inside the sandbox only, never on the host | All of: server `ALLOW_REAL_TOOLS=1`, `LAB_ADMIN_TOKEN` configured, matching `X-Lab-Admin-Token` header, type `I UNDERSTAND`, second confirmation echoing the tool id |

Real-mode container hardening: `--network none`, no host bind mounts,
read-only root filesystem, size-capped tmpfs workspace, memory/CPU/PID caps,
`--cap-drop ALL`, `no-new-privileges`, non-root user, hard timeout, `--rm`
(deleted on exit — disposal *is* the recovery mechanism).

**Fail closed:** if Docker or the sandbox image is unavailable, real mode is
refused. There is no host-execution fallback. Tools without a reviewed real
adapter (for example keylogger, os_destroyer, ownership/privilege and shell
modules) refuse real mode entirely and stay simulation/dry-run only. Every
run is audit-logged with its mode.

Build the sandbox image before any local real-mode experiment (it contains
only `controller/` + `offensive/`, no credentials):

```bash
docker build -f Dockerfile.sandbox -t m1-offensive-sandbox:latest .
```

See [`.env.example`](.env.example) and [docs/SAFETY.md](docs/SAFETY.md) for
the full boundary. On hosted deployments without Docker-in-Docker (e.g.
Render), real mode fails closed even if the env vars are set — real mode is
for local lab use.

## 🚀 Run locally

### Backend

```bash
python -m pip install -r api/requirements.txt
python run_dashboard.py
```

The FastAPI service listens on `http://127.0.0.1:8000` by default.

### Frontend

```bash
cd web
npm install
npm run dev
```

Vite proxies `/api` to `http://127.0.0.1:8000` during local development.
Node.js 20.20.2 is the pinned frontend build version.

### Test

```bash
python -m pytest -q
```

The acceptance tests cover the simulation pipeline, OS-defense handoff,
recovery, and the offensive-tool safety boundary (including that real mode
refuses without its gates).

## 🌐 Deployment

| Target | How | Notes |
|---|---|---|
| **Render** | `Dockerfile` + `render.yaml`, single Docker web service | Builds the frontend, FastAPI serves UI + `/api/*`, health check `/api/health`, binds `0.0.0.0:$PORT`. See [RENDER.md](RENDER.md) |
| **GitHub Pages** | `.github/workflows/static.yml` | Hosts the React frontend only — Pages cannot run Python. The workflow injects the `M1_API_BASE_URL` repository variable as `VITE_API_BASE_URL` at build time; without a backend the dashboard uses its local safe simulator |
| **Android** | PWA or `android/` native wrapper | See [ANDROID.md](ANDROID.md) and [android/README.md](android/README.md) |

Full details: [DEPLOYMENT.md](DEPLOYMENT.md).

> [!CAUTION]
> Never put backend secrets in `VITE_*` variables — anything prefixed
> `VITE_` is bundled into browser JavaScript. Never commit a real
> `LAB_ADMIN_TOKEN`; keep it in your local `.env` only.

## 🤝 Contribution approval model

Contributions are local-first and author-approved:

1. A contributor selects files or a folder from the **Contribute** or **Project Requests** UI.
2. Files are stored in the current browser's IndexedDB staging area.
3. A `.m1request` bundle can be generated and shared with the repository author.
4. The author imports the request, reviews the exact target paths, and verifies GitHub push permission.
5. The author explicitly types `APPROVE AND PUSH` before the app creates blobs, a tree, a commit, and a non-forced branch update.

Accepted files are written under `offensive/extensions/...` or
`defensive/extensions/...`. New offensive Python files are inventoried but
remain blocked from dashboard execution until a reviewed bounded adapter
exists. Details: [docs/PROJECT_REQUESTS.md](docs/PROJECT_REQUESTS.md).

## ↩️ Recovery boundary

`LabSnapshot` copies the lab project folder only — it is **not** an OS/VM
snapshot and cannot undo host system changes. Recovery for real-mode runs
is disposal of the sandbox container (`--rm` + tmpfs). Whole-system
rollback remains the responsibility of an external VM/hypervisor snapshot
system (`ExternalSnapshotProvider` is a stub); the application does not
modify host or hypervisor state.

## 🛠️ Tech stack

| Layer | Tech |
|---|---|
| Frontend | React 19, Vite, PWA |
| Backend | Python, FastAPI (`api/app.py`), `controller/` simulation + safeguards |
| Real-mode sandbox | Docker (`Dockerfile.sandbox`), disposable hardened container |
| Android | PWA + Kotlin WebView wrapper (`android/`) |
| Hosting | Render (Docker), GitHub Pages (frontend) |
| CI | GitHub Actions, CodeQL |

## 📚 Docs

- [docs/SAFETY.md](docs/SAFETY.md) — safety boundary, run modes, container hardening, snapshot honesty
- [SECURITY.md](SECURITY.md) — reporting a vulnerability, scope
- [DEPLOYMENT.md](DEPLOYMENT.md) · [RENDER.md](RENDER.md) — production deployment
- [docs/PROJECT_REQUESTS.md](docs/PROJECT_REQUESTS.md) — contribution / `.m1request` workflow
- [ANDROID.md](ANDROID.md) · [web/README.md](web/README.md) — Android and frontend notes

## 📄 License

Released under the [MIT License](LICENSE) — © 2026 Abhijit Singh. Use it, learn from it, build on it; just keep the copyright notice. No warranty, and only ever test on systems you own or are authorised to test.

---

<div align="center">

Built as a learning lab — simulate first, contain always. 🛡️

</div>
