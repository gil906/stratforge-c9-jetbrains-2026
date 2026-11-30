# StratForge C9 — Devpost Submission

**Tagline:** AI-powered Assistant Coach, Live Draft Win-Probability Simulator, and Automated GRID Scouting Workbench for Cloud9 League of Legends & VALORANT.

- **Live Interactive Workbench:** https://stratforge.gilbertcv.com
- **Demo Video (1080p HD):** https://youtu.be/X3xI732jsD0
- **GitHub Repository:** https://github.com/gil906/stratforge-c9-jetbrains-2026

---

## Inspiration

Esports coaches have less than sixty seconds between playoff games to adjust draft bans, diagnose why an opponent keeps winning early map control, and brief players before stage lock-in. Yet official match telemetry arrives as thousands of lines of nested GRID JSON events. Today, analysts spend hours copying jungle clears, pistol conversions, and champion pools into static spreadsheets — and when coaches ask generic AI chats for help, those chatbots hallucinate stats because they cannot read real GRID telemetry.

We built **StratForge C9** to give Cloud9 coaches and analysts a single, calm esports operations workbench that converts raw GRID-format LoL and VALORANT match data into live draft win-probability math, exportable scouting briefs, cited tactical Q&A, and prioritized post-match VOD review timestamps in milliseconds.

---

## How It Works in 30 Seconds

| Step | Coach Action | Instant Telemetry Result |
| --- | --- | --- |
| **1. Load GRID Data** | Pick a preloaded LTA LoL or VCT VALORANT Bo3 series, or upload custom GRID JSON. | Validates `grid-series-state/2.1` schema, parses draft sequences, player splits, and event timelines in `<5ms`. |
| **2. Simulate Live Draft** | Lock bans/picks or click 1-click AI counter-pick cards. | Recomputes live Cloud9 Win Probability (`5%–95%`), active synergy combos, direct counters, and opponent comfort-denial deltas. |
| **3. Export Brief & Review VODs** | Open Scouting Report or Coach Q&A & VODs. | Downloads ready-to-share `.md`/`.json` scouting briefs, answers tactical questions with exact `MM:SS` match citations, and ranks VOD review cards by win-probability swing. |

---

## What It Does

- **Multi-Title GRID Telemetry Parser (`LoL` & `VALORANT`):** Preloaded with four pro-style Bo3 series (*Cloud9 vs Team Liquid*, *Cloud9 vs FlyQuest*, *Cloud9 vs Sentinels*, *Cloud9 vs 100 Thieves*) plus live custom GRID JSON ingestion (including a downloadable *C9 vs G2 Bootcamp Scrim* template).
- **Live Draft Simulator & Counter-Pick Win-Probability Engine:** Evaluates full 10-pick/10-ban League of Legends drafts and map-aware VALORANT agent compositions using a deterministic, auditable additive log-odds model. Every recommendation shows exact projected win-probability delta (`+3.4% → 62.1% WR`), synergy bonuses, head-to-head counters, and GRID comfort denial.
- **Automated Opponent Scouting Report Generator:** Aggregates multi-series opponent habits automatically:
  - **League of Legends:** Jungle pathing start skew (`Top-to-Bot` vs `Bot-to-Top`), Gold Diff @10/@15, First Blood rate, Voidgrubs & Dragon control, Must-Ban priorities, and lane player pools.
  - **VALORANT:** Pistol round win rate, Round-2/14 Force-Buy conversion, Eco upset rate, Attack A/B/C site percentages, map splits, and ACS/KAST player profiles.
  - **1-Click Export:** Generates downloadable Markdown (`.md`) and structured JSON (`.json`) scouting briefs served directly with clean MIME headers.
- **Assistant Coach Tactical Q&A + Post-Match VOD Review Cards:** Answers coaching questions grounded in both the loaded GRID series and the current live draft state, citing exact `seriesId`, game/map number, and `MM:SS` timestamps. Automatically extracts and ranks VOD review cards (`critical`, `turning-point`, `positive`) paired with scrim practice drills.
- **Calm Executive UI with Magic UI Primitives:** Dark & Light themes, collapsible 3-step guided onboarding banner, slide-over **Inspector Drawer (`•••`)** for deep GRID schema diagnostics, cross-panel entity hover highlighting, and verified **0px horizontal overflow** across Desktop (`1440×900`), Smartphone (`390×844`), and unfolded Galaxy Z Fold7 (`884×1104`).

---

## Why Not Just Use Spreadsheets or Ctrl+F?

| Coaching Need | Spreadsheets / Ctrl+F | StratForge C9 |
| --- | --- | --- |
| **Stage-Speed Draft Adjustments** | Manual lookup across static tabs; misses cross-pick synergies and counters. | Sub-millisecond live win-probability recomputation with 1-click counter-pick locking. |
| **Opponent Prep Across Multiple Bo3s** | Hours of manual aggregation before every series. | Instant multi-series aggregation with 1-click `.md` and `.json` brief exports. |
| **Post-Match VOD Triage** | Scrubbing full match recordings to locate turning points. | Automatic `MM:SS` VOD review deck sorted by largest win-probability swings + practice drills. |
| **AI Trustworthiness** | Generic chatbots hallucinate patch stats and player histories. | Every claim cites exact parsed GRID match IDs, games/maps, and timestamps. |

---

## What Happens If Something Goes Wrong?

| Failure Mode | Built-In Resilience |
| --- | --- |
| **Broken or non-GRID JSON uploaded** | Strict Pydantic v2 validation returns HTTP `422` with exact line/field errors without corrupting loaded series. |
| **No external AI keys / offline venue stage** | Draft engine, scouting aggregator, VOD extractor, and Tactical Coach Q&A run 100% locally with zero external API dependencies. |
| **Incomplete draft state** | Missing role detector surfaces uncovered roles (`Mid`, `Sentinel`, etc.) and updates composition integrity transparently. |
| **Direct download URL hit in browser** | `/api/scouting/*/export` and `/downloads/*` routes run before the SPA catch-all so files always download with proper `text/markdown` or `application/json` headers. |

---

## How We Built It (JetBrains IDE + Junie Workflow)

- **Backend:** Python 3.11, FastAPI, Pydantic v2, Uvicorn — modular analytical engines (`grid_parser.py`, `draft_engine.py`, `scouting_engine.py`, `coach_engine.py`) with 100% `pytest` coverage across parser, win-probability math, scouting aggregation, Q&A grounding, and HTTP endpoints.
- **Frontend:** React 18, TypeScript (strict), Vite, Tailwind CSS, and Magic UI primitives (`MagicCard`, `BorderBeam`, `NumberTicker`, `AnimatedCircularProgressBar`, `BlurFade`).
- **JetBrains + Junie Discipline:** Encoded architecture invariants, math determinism rules, and test verification commands in `.junie/guidelines.md` and documented the full PyCharm + WebStorm + Junie engineering loop in `METHODOLOGY.md`.
- **Packaging:** Multi-stage `Dockerfile` (Node 22 frontend build + Python 3.11-slim runtime exposing port `8000` with `/health` check).

---

## Challenges We Ran Into

- **Unifying LoL and VALORANT Telemetry Schemas:** League of Legends revolves around 10 unique champion bans/picks, jungle clear directions, and neutral objectives, whereas VALORANT allows mirror agent comps across teams and pivots on map affinity, round economy, and A/B/C site hit skews. Designing one clean canonical GRID parser that respects both games' rules without cluttering the UI took careful schema normalization.
- **Keeping Executive Clarity Without Hiding Telemetry Depth:** Coaches need a calm screen during draft pressure, while analysts want raw GRID validation metrics. Moving schema counts, model latency, and raw JSON inspection into a slide-over `•••` Inspector Drawer solved both needs cleanly.

---

## Accomplishments That We're Proud Of

- Zero-hallucination coaching intelligence: every scouting stat, ban tier, VOD review card, and Q&A citation traces directly to parsed GRID telemetry.
- True cross-title depth across both Cloud9's flagship esports titles (League of Legends and VALORANT) inside one unified workbench.
- Verified 100% passing `pytest` test suite, clean Docker container build with `/health`, and 0px horizontal overflow across Desktop, Mobile, and unfolded foldable layouts.

---

## What We Learned

Coaches do not trust black-box win percentages. Decomposing every win-probability shift into explicit, readable factors — side/map bias, patch strength, active synergy combos, direct counters, role balance, and GRID opponent comfort denial — transforms an AI score into an actual stage decision tool.

---

## What's Next for StratForge C9

- Live WebSocket streaming ingestion from the GRID Live Data Feed API for real-time scrim overlay updates during broadcast and practice blocks.
- Automated video clip deep-linking (`?t=<seconds>`) from VOD review cards directly into team replay vaults and OBS coaching overlays.
- Multi-patch meta drift tracking so coaches can compare opponent comfort pools before and after major balance updates.
