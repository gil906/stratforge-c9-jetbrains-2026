# Engineering Methodology & JetBrains + Junie Workflow

## 1. JetBrains IDE & Junie Autonomous Engineering Workflow

StratForge C9 was designed and engineered to exemplify a modern **JetBrains PyCharm + WebStorm + Junie** multi-stack workflow with explicit machine-readable project invariants in [`.junie/guidelines.md`](.junie/guidelines.md).

### How Junie Accelerated Delivery Without Sacrificing Rigor
| Engineering Phase | JetBrains Tooling | Concrete Output |
| --- | --- | --- |
| **1. Domain Contract First** | PyCharm + Pydantic v2 inspections + Junie | Defined strict `GridSeries`, `DraftEvaluationResponse`, `ScoutingReport`, and `VodReviewCard` schemas in `app/models.py` before writing route handlers. |
| **2. GRID Telemetry Ingestion** | PyCharm Test Runner + Junie | Implemented `app/grid_parser.py` to normalize both raw GRID Series State files and nested `data.seriesState` envelopes while surfacing field-level HTTP `422` diagnostics instead of silent drops. |
| **3. Deterministic Draft Math** | PyCharm Scientific/Debug + `pytest` | Built `app/draft_engine.py` with bounded `[5.0%, 95.0%]` additive log-odds win probability and verified monotonic counter/synergy deltas in `tests/test_draft_engine.py`. |
| **4. Multi-Title Scouting & Exports** | PyCharm Refactoring + Junie | Separated LoL early-game pathing (`Top-to-Bot`, Voidgrubs, GD@10/15) from VALORANT economy/site splits (Pistol WR, Force-Buy conversion, A/B/C attack skew) in `app/scouting_engine.py`. |
| **5. Type-Safe React + Magic UI SPA** | WebStorm TypeScript Strict + Vite | Enforced strict TypeScript parity between `frontend/src/lib/api.ts` and FastAPI response models, plus cross-panel hover linking and zero-overflow responsive layouts. |

### Guardrails Encoded in `.junie/guidelines.md`
Every autonomous Junie task operates under six enforceable invariants:
1. **Zero Hallucinated Telemetry:** Every scouting figure, coach Q&A answer, and VOD review card must cite parsed GRID `seriesId`, game/map number, and elapsed `MM:SS` timestamp.
2. **Deterministic, Explainable Math:** Win-probability calculations are pure functions returning an explicit `deltaBreakdown` list.
3. **Strict Upload Validation:** Malformed JSON or unsupported titles return structured `422` errors.
4. **Download Route Precedence:** Export endpoints and `/downloads/*` precede SPA catch-all routing with explicit `Content-Type` headers.
5. **Responsive Zero-Overflow:** Verified `scrollWidth <= clientWidth` across Desktop (`1440×900`), Mobile (`390×844`), and unfolded foldable (`884×1104`).
6. **Public-Safe Hygiene:** Zero secrets, hardcoded internal hosts, or private metadata.

---

## 2. Analytical Modeling Methodology

### A. Live Draft Win-Probability Engine (`app/draft_engine.py`)
Rather than hiding behind an opaque black-box score that coaches distrust on stage, StratForge C9 uses an **interpretable additive log-odds model**:

$$P(\text{Cloud9 Win}) = \text{clamp}\!\left(\frac{100}{1 + e^{-0.135 \cdot S}}, \; 5.0, \; 95.0\right)$$

where composite draft score $S$ is the sum of six auditable terms:
1. **Side / Map Tempo Bias ($S_{\text{side}}$):** Blue-side first-pick advantage in LoL (`+1.1`), or map-specific tempo weighting in VALORANT (`Ascent`, `Split`, `Bind`, `Haven`, `Lotus`, `Sunset`, `Abyss`).
2. **Patch Meta & Map Affinity ($S_{\text{meta}}$):** Net tier strength across locked picks, incorporating per-map agent affinity weights for VALORANT.
3. **Team Synergy Matrix ($S_{\text{syn}}$):** Active two-unit execution combos (e.g., `Orianna + Rell`, `Ahri + Vi`, `Neon + Breach`, `Raze + Fade`, `Omen + Viper`).
4. **Head-to-Head Counter Matrix ($S_{\text{cnt}}$):** Directional lane and utility counters (e.g., `Taliyah → Tristana`, `Poppy → Vi/Rakan`, `Braum → Ornn`, `KAY/O → Killjoy/Cypher`, `Sova → Cypher`).
5. **Role Coverage & Comp Integrity ($S_{\text{role}}$):** Penalizes incomplete 5-role coverage (`Top/Jungle/Mid/Bot/Support` in LoL; `Duelist/Initiator/Controller/Sentinel` in VALORANT) once 4+ picks are locked.
6. **GRID Opponent Comfort Denial ($S_{\text{comfort}}$):** Derived live from parsed GRID series for the selected opponent. Banning or taking an opponent's high-presence/high-WR comfort unit adds positive denial leverage; conceding it applies negative threat pressure.

For **Counter-Pick Recommendations**, the engine simulates locking each legal open candidate into Cloud9's next slot and ranks candidates by marginal win-probability gain $\Delta P = P_{\text{next}} - P_{\text{current}}$.

### B. Automated Opponent Scouting Engine (`app/scouting_engine.py`)
Aggregates across every loaded GRID series featuring the target team:
- **Ban Priority Score:** Weighted composite of pick+ban presence %, opponent-targeted bans drawn, and realized win rate, categorized into **Must-Ban** ($\ge 68$), **High Priority** ($\ge 48$), and **Situational**.
- **League of Legends Early-Game Signals:** Computes Jungle Pathing Start skew (`Top-to-Bot` vs `Bot-to-Top`), Gold Diff @ 10 and @ 15, First Blood rate, and Voidgrubs / Dragon averages to flag predictable dive or objective timers.
- **VALORANT Economy & Site Signals:** Computes Pistol round win rate, Force-Buy conversion (flagging aggressive Round-2/14 Stinger/Sheriff bursts), Eco upset rate, First-Blood conversion, and Attack A/B/C site percentages.
- **Threat Rating (`0–100`):** Calibrated from win rate, early gold differentials (LoL), or force-buy volatility (VALORANT).

### C. Grounded Assistant Coach & VOD Timestamp Synthesis (`app/coach_engine.py`)
- **VOD Timestamp Extraction:** Scans GRID chronological `events[]`, formats `gameTimeSec` to `MM:SS`, classifies swings into `critical` ($\Delta \le -6.0\%$), `positive` ($\Delta \ge +6.0\%$), and `turning-point`, and pairs every moment with a concrete scrim practice drill.
- **Zero-Hallucination Tactical Q&A:** Combines the active Live Draft evaluation, opponent Scouting Report, and ranked VOD events into a structured response with explicit `seriesId` + game/map + timestamp citations — running 100% locally with zero external API keys required.
