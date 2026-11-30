# StratForge C9 — AI Assistant Coach & Automated GRID Scouting Workbench

**Esports coaches lose draft phases and post-match reviews because raw match telemetry lives in dense JSON dumps and scattered spreadsheets that take hours to turn into actionable ban priorities, counter-picks, and VOD timestamps.**

StratForge C9 turns GRID-format League of Legends and VALORANT match telemetry into a calm, real-time coaching workbench: live pick/ban win-probability modeling, automated multi-series opponent scouting briefs (exportable to Markdown and JSON), evidence-cited tactical Q&A, and high-leverage post-match VOD review cards.

Built for the **Cloud9 x JetBrains: Sky's The Limit Hackathon 2026**.

- **Live Interactive Workbench:** https://stratforge.gilbertcv.com
- **Demo Video (1080p HD):** https://youtu.be/FmmF3TliJxc

![StratForge C9 Championship Coaching Booth](docs/images/01-cover.jpg)

### Visual Overview

| Championship Coaching Booth | Live Draft & Scouting Desk | GRID Telemetry Architecture |
| :---: | :---: | :---: |
| ![StratForge Coaching Booth](docs/images/01-cover.jpg) | ![StratForge Tactical Strategy Desk](docs/images/02-workflow.jpg) | ![StratForge Architecture Diorama](docs/images/03-architecture.jpg) |

---

## How It Works in 30 Seconds

| Step | What the Coach Does | What StratForge C9 Delivers Immediately |
| --- | --- | --- |
| **1. Load GRID Series** | Choose a preloaded LTA LoL or VCT VALORANT Bo3 series — or upload any custom GRID Series State JSON file. | Validates the GRID schema (`grid-series-state/2.1`), indexes every draft action, player stat row, and chronological event in `<5ms`. |
| **2. Simulate Live Draft** | Lock bans and picks (or load a Pro Playoff preset) and click AI counter-pick cards. | Computes live Cloud9 win probability (`5%–95%`), transparent factor deltas (synergy, counters, role balance, opponent comfort denial), and ranked next picks/bans. |
| **3. Scout & Review VODs** | Switch to **Scouting Report** or **Coach Q&A & VODs** and hover any champion, agent, or player pill. | Generates opponent early-game pathing / economy patterns, Must-Ban priorities, 1-click `.md`/`.json` brief downloads, cited Q&A, and sorted `MM:SS` VOD review cards. |

---

## Why Not Just Use Spreadsheets or Ctrl+F?

| Capability | Manual Spreadsheets / Ctrl+F | StratForge C9 |
| --- | --- | --- |
| **Live Draft Counter-Picks** | Static tier lists disconnected from enemy picks and team combos. | Real-time synergy + counter + GRID opponent comfort denial recomputed on every click. |
| **Multi-Series Opponent Scouting** | Hours of copying KDA, jungle clears, and pistol stats per Bo3. | Automatic aggregation across all loaded GRID series with 1-click Markdown & JSON briefs. |
| **Early-Game & Economy Traps** | Buried across raw round/timestamp logs. | Surfaces exploitable skews automatically (e.g., `Top-to-Bot 100%` clear or `58% A-Site` attack bias). |
| **Post-Match VOD Review** | Scrubbing 40-minute VODs manually to find where momentum swung. | Ranked `MM:SS` VOD timestamp cards sorted by win-probability swing (`critical` first) with practice drills. |
| **Hallucination Risk** | Generic LLM chat guesses stats without match context. | 100% grounded in parsed GRID telemetry with exact `seriesId`, game/map, and timestamp citations. |

---

## What Happens If Something Goes Wrong? (Failure Modes)

| Failure Scenario | How StratForge C9 Handles It Safely |
| --- | --- |
| **Malformed or non-GRID JSON uploaded** | `app/grid_parser.py` raises `GridValidationError` and returns HTTP `422` with exact line/field diagnostics; existing telemetry remains untouched. |
| **Unsupported game title uploaded** | Rejects non-LoL/VALORANT payloads cleanly with supported title hints instead of crashing. |
| **No external LLM API key configured** | Tactical Coach Q&A runs 100% locally via the deterministic telemetry-grounded coaching engine with full match citations — zero broken states offline. |
| **Incomplete draft or missing roles** | Role coverage detector explicitly lists missing roles (e.g., `Mid`, `Support`) and adjusts composition integrity score transparently. |
| **Direct artifact/brief download requested** | `/api/scouting/{team_id}/export` and `/downloads/*` are registered strictly before the SPA catch-all with explicit `text/markdown` and `application/json` headers. |

---

## Judge Verification Instructions (Under 2 Minutes)

1. **Launch locally or via Docker:**
   ```bash
   docker build -t stratforge-c9 .
   docker run --rm -p 8000:8000 stratforge-c9
   ```
   Open `http://localhost:8000` (and check `http://localhost:8000/health`).
2. **Test Live Draft Win-Probability (20s):**
   - On the default **League of Legends** workspace, observe Cloud9's live Win-% gauge and factor breakdown for the loaded *LTA Playoffs G3 (C9 vs Team Liquid)* preset.
   - Click the top card under **AI Counter-Pick & Target-Ban Engine** (e.g., `Taliyah` or `Braum`) — watch the pick lock into Cloud9's roster and the Win-% gauge + delta animate immediately.
   - Hover over `Rumble`, `Tristana`, or `Sejuani` pills to see cross-panel highlight linking across draft slots, synergies, and counters.
3. **Test Automated Scouting Report & Export (30s):**
   - Click **Scouting Report** — inspect Team Liquid's `Top-to-Bot` early jungle pathing skew, Must-Ban priorities, player pools, and Cloud9 counter game-plan.
   - Click **Brief (.md)** or **Brief (.json)** to download a complete scouting brief file.
4. **Test VALORANT Mode, Coach Q&A & VOD Review (30s):**
   - Click **VALORANT** in the top bar (switches to *VCT Americas: C9 vs Sentinels* & *C9 vs 100 Thieves*).
   - Click **Coach Q&A & VODs** → click any quick coaching prompt → verify grounded answer + GRID match timestamp citations (`G1 · Ascent @ 03:35`, etc.).
5. **Test Custom GRID Telemetry Upload & Inspector Drawer (20s):**
   - Click **Upload GRID** → click **Load Sample Scrim (C9 vs G2)** → click **Ingest & Analyze GRID JSON** → verify `G2 Esports` immediately appears as a scoutable opponent.
   - Click the **`•••`** button in the top-right header to open the **GRID Telemetry & Engine Inspector Drawer** with schema validation counts and raw JSON preview.

---

## JetBrains IDE & Junie Workflow

StratForge C9 includes full JetBrains **PyCharm / WebStorm + Junie** project documentation:
- [`.junie/guidelines.md`](.junie/guidelines.md) — Autonomous coding invariants, Pydantic v2 & TypeScript contracts, and verification commands for JetBrains Junie.
- [`METHODOLOGY.md`](METHODOLOGY.md) — Detailed engineering workflow and mathematical specification of the additive log-odds draft model and scouting aggregators.

---

## Local Development & Test Suite

```bash
# Backend setup & full pytest verification
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pytest -v

# Frontend build (React 18 + TypeScript + Tailwind + Magic UI)
cd frontend && npm install && npm run build && cd ..

# Run production FastAPI server on port 8000
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## License

MIT License — see [`LICENSE`](LICENSE).
