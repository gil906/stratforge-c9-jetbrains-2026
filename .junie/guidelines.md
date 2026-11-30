# Junie Engineering Guidelines — StratForge C9

These guidelines govern autonomous coding tasks executed by **JetBrains Junie** inside **PyCharm** and **WebStorm** on the StratForge C9 codebase.

## 1. Project Overview & Architecture
- **Backend (`app/`)**: Python 3.11+, FastAPI, Pydantic v2 (`ConfigDict` / `model_validate`), stateless analytical engines separated from HTTP route handlers:
  - `app/models.py` — Canonical Pydantic v2 domain models for GRID series state, live draft state, scouting briefs, tactical coach Q&A, and VOD review cards.
  - `app/grid_parser.py` — Strict parser & normalizer for GRID-format League of Legends and VALORANT match telemetry (supports Series State snapshots + chronological event streams).
  - `app/draft_engine.py` — Deterministic logistic win-probability engine with synergy matrices, head-to-head counter tables, role coverage checks, side bias, and opponent comfort denial.
  - `app/scouting_engine.py` — Multi-series opponent scouting report aggregator with early-game pathing (LoL), economy/pistol conversion (VALORANT), ban priority ranking, and Markdown/JSON export.
  - `app/coach_engine.py` — Evidence-grounded Assistant Coach tactical Q&A and high-leverage post-match VOD timestamp card extractor.
  - `app/main.py` — FastAPI router mounting `/health`, `/api/*`, and `/downloads/*` **strictly before** the SPA HTML catch-all fallback.
- **Frontend (`frontend/`)**: React 18, TypeScript (strict), Vite, Tailwind CSS, `motion/react` (Magic UI primitives: `MagicCard`, `BorderBeam`, `NumberTicker`, `AnimatedCircularProgressBar`, `BlurFade`), Lucide icons.

## 2. Non-Negotiable Code & Quality Invariants
1. **No Hallucinated Telemetry**: Every scouting stat, ban recommendation, coach Q&A answer, and VOD review timestamp MUST trace back to parsed GRID series objects (including `seriesId`, game/map index, and timestamp).
2. **Deterministic Math**: The draft win-probability model (`app/draft_engine.py`) must be pure, deterministic, bounded strictly within `[5.0, 95.0]`, and return an itemized `delta_breakdown` whose terms sum to the raw log-odds shift before sigmoid clamping.
3. **Graceful Validation**: Malformed GRID JSON uploads must raise `GridValidationError` and return HTTP `422` with actionable field-level diagnostics — never an unhandled `500`.
4. **Download Route Precedence**: Any `/downloads/*` or `/api/scouting/*/export` route must return explicit MIME types (`text/markdown`, `application/json`) and never be intercepted by the SPA `index.html` fallback.
5. **Responsive Zero-Overflow UI**: Every frontend view must maintain `scrollWidth <= clientWidth` (0px horizontal overflow) across Desktop (`1440x900`), Mobile (`390x844`), and unfolded foldable (`884x1104`) viewports in both Dark and Light themes.
6. **Security & Privacy**: Never commit secrets, API keys, internal network addresses, or private local metadata. Keep all preloaded telemetry synthetic/public-tournament-style GRID schemas.

## 3. Verification Commands (Run Before Finishing Any Task)
- **Backend unit & API tests**:
  ```bash
  .venv/bin/pytest -v
  ```
- **Frontend typecheck & production build**:
  ```bash
  cd frontend && npm run build
  ```
- **Container smoke test**:
  ```bash
  docker build -t stratforge-c9 . && docker run --rm -p 8000:8000 stratforge-c9
  curl -sf http://localhost:8000/health
  ```

## 4. Style Conventions
- Python: PEP 8, full type annotations, docstrings on public engine functions, pure dataclasses/Pydantic models over loose dicts.
- TypeScript: Strict mode, zero `any` leaks on API payloads, shared hover-entity state for cross-panel highlighting, `prefers-reduced-motion` awareness on animations.
