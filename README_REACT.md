# M-1 V2 — React Dashboard Edition

The original M-1 safe defensive lab is preserved. A React/Vite dashboard has been added under `web/`, with a local FastAPI bridge under `api/`.

### Architecture

Browser (React/Vite) → local FastAPI SSE API → existing M-1 controller/defensive simulation layer.

The UI mirrors the Canva dashboard concept while making the key controls functional: scenario selection, test execution, live incident stream, defense pipeline status, containment metrics, and recovery/baseline result.

### Safety boundary

The browser is only a remote control — backend code runs on the hosting machine. Simulation and dry-run never import or execute the original offensive source. Reviewed real adapters run only inside a disposable hardened Docker container behind the `ALLOW_REAL_TOOLS=1` + `LAB_ADMIN_TOKEN` + double-confirmation gates, and refuse (fail closed) without Docker. See [docs/SAFETY.md](docs/SAFETY.md).

> Note: this file is historical context for the React edition. The maintained overview is [README.md](README.md).
