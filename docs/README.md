# M-1 documentation

| Doc | What it covers |
|---|---|
| [SAFETY.md](SAFETY.md) | Safety boundary: run modes, real-mode gates, container hardening, snapshot honesty |
| [PROJECT_REQUESTS.md](PROJECT_REQUESTS.md) | Contribution workflow: browser staging, `.m1request` bundles, author approval |
| [../SECURITY.md](../SECURITY.md) | Reporting a vulnerability privately, scope, supported versions |
| [../README.md](../README.md) | Project overview, features, run modes, local setup |
| [../DEPLOYMENT.md](../DEPLOYMENT.md) · [../RENDER.md](../RENDER.md) | Production deployment (Render, GitHub Pages) |
| [../ANDROID.md](../ANDROID.md) · [../android/README.md](../android/README.md) | Android PWA and native wrapper |
| [../web/README.md](../web/README.md) | Frontend development and GitHub Pages notes |

> [!WARNING]
> Start with [SAFETY.md](SAFETY.md) before experimenting with run modes.
> Simulation and dry-run never execute the original offensive source; real
> mode is container-bounded, gated, local-only, and must never be enabled
> on a public deployment.
