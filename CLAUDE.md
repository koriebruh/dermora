# CLAUDE.md — Dermora

Acne analysis web app (UAS Kecerdasan Buatan, Universitas Pamulang). A face photo goes through YOLO11s lesion detection
and an EfficientNet-B0 type classifier (both ONNX), MediaPipe face zones and a skin/hair mask, then a Forward Chaining +
Certainty Factor expert system, ingredient rules and an Indonesian product catalogue. "Dr. Lumi" is an AI consultant
(LLM + read-only tools + MCP) on top. Live: https://dermora-rho.vercel.app.

**README.md is the single source of truth** for data, results, methods and decisions. Update it, not side documents.
`TASKS.md` tracks the assignment checklist; tick items only when they are really done.

## Commands

`make` lists everything. Common ones:

| Task | Command |
|---|---|
| Run locally (needs `make db` + `.env`) | `make dev` → http://localhost:8766 |
| Tests (153) | `make test` |
| Report scenarios (10/10) | `make scenarios` |
| Browser E2E (45 checks) | `make e2e` (local) / `make e2e-prod` |
| Rebuild Tailwind | `make css` |
| Build the report | `make report` |
| Deploy | `make deploy` (Vercel CLI) |

Run `make test`, `make scenarios` and `make e2e` before calling a change done. UI changes also need a look at 1440 and
390 px wide (headless Playwright, see `scripts/browser/`).

## Map

- `app/main.py` routes + middleware (security headers/CSP, language, body limits, rate limit, gzip, static cache)
- `app/vision/` pipeline (`pipeline.py`) and ONNX inference (`onnx_infer.py`, bit-exact with ultralytics/cv2)
- `app/expert/` engine + `knowledge_base.json` (facts, rules, CF, sources) · `app/recommend/` ingredient rules,
  recommender, catalogue (`catalog.py`, cached per process)
- `app/consult/` Dr. Lumi: `router.py` (HMAC-signed history, prompt, link allow-list), `tools.py`, `llm.py`,
  `mcp_server.py` (`/mcp`, localhost only)
- `app/db/store.py` Postgres access · `app/i18n.py` + `app/locales/{id,en}/*.json` · `app/net.py` client IP
- `app/templates/*.html` (Jinja, `_macros.html`), `app/static/{js,css,img}` · `scripts/` data, eval, BPOM matching,
  E2E, video recorder, report builder · `docs/laporan/` report sources · `docs/DESIGN_ASSETS.md` art style guide

## Rules

- **Indonesian is the default language.** Copy lives in locale JSON (flat keys, values only; keys starting with `js.`
  reach the browser). Every key exists in both `id` and `en`. Indonesian uses "kamu".
- **Tailwind is pre-built.** New classes in templates or JS need `make css`, or they won't render.
- **CSP is strict.** A new inline `onerror="…"` handler needs its hash in `main.py` (`tests/test_security.py` fails and
  prints the hash to add). No inline `<script>`; no `innerHTML` with data (use `textContent`).
- **Never invent facts.** Medical/ingredient claims cite a source (AAD, DermNet, BPOM); numbers come from `results/`.
  BPOM/halal marks only from real matches (`scripts/match_bpom.py`), never guessed.
- **Dr. Lumi is an AI, not a doctor.** Keep the safety rules in `router.py` (no prescription dosing, refer to a doctor).
- **Deploy via CLI only.** `app/models/*.onnx` and `app/static/models/` are gitignored (ACNE04 licence), so Git deploys
  are disabled in `vercel.json`; `.vercelignore` is an allowlist (`.env` and `data/` are never uploaded).
- **After changing catalogue data or `.env`, restart the server**: the catalogue and settings are cached per process.

## Privacy and safety

- Never commit `data/`, `.env`, model weights, dataset face photos, or the student's personal data
  (`docs/laporan/src/00_meta.local.yaml`, read by the report builder). The repo is public.
- Photos are processed in memory and never stored. Only AI-generated sample faces (e.g. `app/static/img/wajah-ai-1.jpg`)
  may appear in the web app, screenshots or videos.
- Never print secrets; show them masked. Marketplace and BPOM fetching is read-only and polite (≤ 1 request/s).
- Kill processes by exact PID only (never `pkill -f`): a user Chrome runs with remote debugging on port 9333.
