# M-1 — System Security Analysis Lab

M-1 is a controlled cybersecurity learning lab for observing bounded security scenarios, detecting them, containing them, and verifying that the lab baseline remains intact. The original offensive-looking source tree remains available for audit, while the dashboard exposes each tool in three modes: simulation, dry-run, and (only when explicitly enabled) real.

## Current dashboard

The React dashboard includes:

- Overview, Live Test, Offensive Tools, Project Requests, Incidents, Recovery and Reports.
- Sidebar themes: **Black**, **White**, and **System**. The selection is stored locally in the browser.
- **Contribute** workflow: stage files locally, generate a `.m1request`, and let the repository author review and explicitly approve the GitHub commit.
- **Feedback** workflow: export feedback as a local `.txt` file or open the GitHub Issues page.
- Local-only browser staging. Selected files are not uploaded to the M-1 backend merely by being added.
- Per-tool mode picker: **Simulation** / **Dry-run** / **Real run**, with `I UNDERSTAND` confirmation; real mode needs a second confirmation.

## Safety boundary

Each offensive tool can run in three modes:

- **Simulation** (default): synthetic report only. Original source is not imported or executed.
- **Dry-run**: reports what would happen and touches nothing.
<<<<<<< HEAD
- **Real run**: runs the existing adapter only inside a disposable hardened Docker container (no network, no host mounts, read-only rootfs, size-capped tmpfs workspace, memory/CPU/PID caps, cap-drop ALL, no-new-privileges, non-root, timeout, `--rm`). It never runs on the host, and refuses (fail closed) if Docker or the sandbox image is unavailable. Real mode is also refused unless the server has `ALLOW_REAL_TOOLS=1` **and** `LAB_ADMIN_TOKEN` set, the request carries a matching `X-Lab-Admin-Token` header, and the user confirms twice (type `I UNDERSTAND` plus a second explicit real-run confirmation echoing the tool id). Tools without a reviewed real adapter refuse real mode entirely.

Build the sandbox image first: `docker build -f Dockerfile.sandbox -t m1-offensive-sandbox:latest .` (contains only `controller/` + `offensive/`, no credentials). Never enable real mode on a public deployment. See `.env.example` and `docs/SAFETY.md`.
=======
- **Real run**: invokes the existing adapter code, which can modify the host. Real mode is refused unless the server has `ALLOW_REAL_TOOLS=1` **and** `LAB_ADMIN_TOKEN` set, the request carries a matching `X-Lab-Admin-Token` header, and the user confirms twice (type `I UNDERSTAND` plus a second explicit real-run confirmation echoing the tool id). Tools without a reviewed real adapter refuse real mode entirely.

Never enable real mode on a public deployment. Use a disposable VM with an external snapshot. See `.env.example`.
>>>>>>> 371751c3b15d0997d21ac3d169f87d38315604ee

## Run locally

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

## Test

```bash
python -m pytest -q
```

The acceptance tests cover the simulation pipeline, OS-defense handoff, recovery, and the offensive-tool safety boundary.

## GitHub Pages

GitHub Pages can host the React frontend, but it cannot run Python. The Pages workflow reads the repository variable `M1_API_BASE_URL` and injects it as `VITE_API_BASE_URL` at build time.

The workflow uses Node.js 20.20.2 and the current GitHub Pages artifact/deploy actions.

## Render

The repository includes `Dockerfile` and `render.yaml` for a single Docker web service. The container builds the frontend and serves it from FastAPI. The health check is `/api/health`, and the service binds to `0.0.0.0:$PORT`.

## Contribution approval model

1. A contributor selects files or a folder from the **Contribute** or **Project Requests** UI.
2. Files are stored in the current browser's IndexedDB staging area.
3. A `.m1request` bundle can be generated and shared with the repository author.
4. The author imports the request, reviews the exact target paths, and verifies GitHub push permission.
5. The author explicitly types `APPROVE AND PUSH` before the app creates blobs, a tree, a commit, and a non-forced branch update.

Accepted files are written under `offensive/extensions/...` or `defensive/extensions/...`.

## Recovery boundary

`LabSnapshot` copies the lab project folder only — it is not an OS/VM snapshot and cannot undo host system changes. Recovery for real-mode runs is disposal of the sandbox container (`--rm` + tmpfs). Whole-system rollback remains the responsibility of an external VM/hypervisor snapshot system (`ExternalSnapshotProvider` is a stub); the application does not modify host or hypervisor state.
