# Test report
Run from the project root after setup. Frontend tests require the npm dependencies from setup.ps1 -Rebuild.

~~~powershell
.venv\Scripts\python -m pytest -p no:cacheprovider -q tests
Set-Location ui
npm.cmd test
npm.cmd run build
node smoke.mjs
~~~

Run smoke.mjs with the native launcher active. It adds a genuine snapshot.

| Check | Result |
|---|---|
| Pytest | 14 passed. Five classifications, context exclusions, zero and missing baselines, inventory retention, authenticated API and synthetic ML. One TestClient deprecation warning. |
| ML | 640 synthetic observations in disposable storage. Held out 128, checked reload score equality and an extreme outlier. Insufficient and unvaried cohorts rejected. |
| UI | Four formatting assertions passed. TypeScript and Vite production build passed with nonfatal lucide-react directive warnings. npm audit returned zero vulnerabilities for the final dependency tree. |
| Integration | Built React bundle exercised in jsdom against live FastAPI. Capture, navigation, theme and CSV/JSON passed. ResizeObserver stubbed. Browser layout and chart interactions unverified. |
| Windows | Live snapshots, update history, registry driver inventory, startup, shutdown, automatic native fallback and restart history retrieval passed. |
| Deployment | PowerShell syntax and Compose config passed. Docker Desktop processes were present on retry. The Linux engine pipe denied access during build and verification. No container runtime results. |

Initial issues included pip temporary directory permissions, npm cache and process permissions, Application Control blocking NumPy 2.6, optional plan access, and PowerShell treating Docker stderr as fatal. Workspace-local dependency preparation, compatible pinned numerical libraries, Vite 8 and code fixes allowed native verification. Setup was rerun against installed dependencies with pip temporary cleanup warnings. Playwright Edge launch returned EPERM. A separate headless Edge launch was blocked by execution policy.

## Follow-up verification
- Verified two successive genuine agent readings 34 seconds apart using a temporary 30-second interval. Restarted with default settings and recovered prior history. A full 15-minute cycle was not timed.
- Nine backend tests passed again including added assertions for stale uploads, host validation and authorization. Four UI assertions and the live jsdom workflow passed. pip check reported no broken requirements and npm audit returned zero findings.
- The isolated synthetic artifact passed a separate Python process reload on native storage. Docker volume verification is pending.
- The updated verify-docker.ps1 passed PowerShell parsing. Compose config passed. The runtime preflight correctly stopped on Windows named-pipe access denial. The original build and Compose startup attempt also encountered this error.
- The Edge workflow is available as node ui/browser.mjs with the native app running, or node ui/browser.mjs 8766 for hybrid. Install dependencies with setup.ps1 -Rebuild if needed. This test takes a snapshot, checks chart presence, history filters, model display, theme, downloads and mobile width. Playwright returned spawn EPERM before page load.

## Pre-update workflow verification
Run .venv\Scripts\python tests/session_ui.py after building the dashboard with npm dependencies installed. It uses a disposable database and synthetic agent on 127.0.0.1:8787, restarts FastAPI between stages and checks that the built React bundle opens an Inconclusive report. This passed. The Python suite now has 14 passing cases including offer failure handling, KB identity, risk rules, stale data, missing metrics, zero denominators, adverse context, multiple installations, driver changes, unverified sessions, exports and retention.

A live read-only search returned five offers on the first standalone run and four in the integrated run. The manual refresh advanced the successful scan timestamp and returned four offers. A separate KB5062553 Support lookup yielded excerpts for four sections. This lookup was a parser check and does not imply availability. The real-agent jsdom workflow passed navigation, latest-pair display, invalid selection handling and JSON/CSV checks. No waiting test covered the entire six-hour cadence. Playwright Edge creation returned EPERM. The previous Docker service responded on port 8766. Rebuilding the enhanced images failed at engine pipe authorization.
A repeated synthetic UI run timed out when simulated installation and post capture could share one SQLite timestamp. The fixture now waits for a distinct second and preserves the original installation time. Two consecutive reruns passed. The production bundle also passed the live-agent DOM checks again.
