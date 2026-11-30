"""Live Draft Simulator & Counter-Pick Win-Probability Engine for LoL and VALORANT.

Uses an interpretable additive log-odds model mapped through a logistic sigmoid:
    P(blue win) = clamp(100 / (1 + exp(-k * total_delta)), 5.0, 95.0)
Every percentage point shift is decomposed into transparent coaching factors:
  - Side / Map Baseline
  - Meta Patch Strength
  - Team Synergy Matrix
  - Head-to-Head Counter-Pick Matrix
  - Role Coverage & Composition Balance
  - Opponent Comfort Denial (from live GRID scouting telemetry)
"""

from __future__ import annotations

import math
from typing import Any

from app.models import (
    CounterMatchup,
    DraftEvaluationRequest,
    DraftEvaluationResponse,
    DraftRecommendation,
    GameTitle,
    GridSeries,
    SynergyLink,
    WinProbFactor,
)

# ---------------------------------------------------------------------------
# League of Legends Competitive Meta, Synergy & Counter Matrices (Patch 16.8)
# ---------------------------------------------------------------------------

LOL_ROLES = ["Top", "Jungle", "Mid", "Bot", "Support"]

LOL_CHAMPIONS: dict[str, dict[str, Any]] = {
    "Rumble":    {"roles": ["Top"],          "meta": 2.6, "archetype": "Teamfight"},
    "Gnar":      {"roles": ["Top"],          "meta": 1.6, "archetype": "Teamfight"},
    "K'Sante":   {"roles": ["Top"],          "meta": 1.9, "archetype": "Frontline"},
    "Renekton":  {"roles": ["Top"],          "meta": 1.2, "archetype": "Dive"},
    "Jax":       {"roles": ["Top"],          "meta": 1.7, "archetype": "Split"},
    "Ornn":      {"roles": ["Top"],          "meta": 1.4, "archetype": "Scaling"},
    "Aatrox":    {"roles": ["Top"],          "meta": 1.1, "archetype": "Teamfight"},
    "Urgot":     {"roles": ["Top"],          "meta": 1.5, "archetype": "Frontline"},
    "Vi":        {"roles": ["Jungle"],       "meta": 2.4, "archetype": "Pick"},
    "Skarner":   {"roles": ["Jungle"],       "meta": 2.7, "archetype": "Frontline"},
    "Maokai":    {"roles": ["Jungle"],       "meta": 2.3, "archetype": "Engage"},
    "Sejuani":   {"roles": ["Jungle"],       "meta": 1.8, "archetype": "Frontline"},
    "Xin Zhao":  {"roles": ["Jungle"],       "meta": 2.0, "archetype": "Dive"},
    "Viego":     {"roles": ["Jungle"],       "meta": 1.8, "archetype": "Pick"},
    "Ivern":     {"roles": ["Jungle"],       "meta": 1.5, "archetype": "Scaling"},
    "Orianna":   {"roles": ["Mid"],          "meta": 2.3, "archetype": "Teamfight"},
    "Azir":      {"roles": ["Mid"],          "meta": 2.2, "archetype": "Scaling"},
    "Taliyah":   {"roles": ["Mid"],          "meta": 2.1, "archetype": "Pick"},
    "Tristana":  {"roles": ["Mid", "Bot"],   "meta": 1.9, "archetype": "Dive"},
    "Ziggs":     {"roles": ["Mid", "Bot"],   "meta": 1.8, "archetype": "Poke"},
    "Syndra":    {"roles": ["Mid"],          "meta": 2.0, "archetype": "Pick"},
    "Ahri":      {"roles": ["Mid"],          "meta": 1.9, "archetype": "Pick"},
    "Cassiopeia":{"roles": ["Mid"],          "meta": 1.4, "archetype": "Scaling"},
    "Hwei":      {"roles": ["Mid"],          "meta": 1.6, "archetype": "Poke"},
    "Varus":     {"roles": ["Bot"],          "meta": 2.3, "archetype": "Poke"},
    "Kai'Sa":    {"roles": ["Bot"],          "meta": 2.2, "archetype": "Dive"},
    "Ashe":      {"roles": ["Bot"],          "meta": 2.1, "archetype": "Pick"},
    "Jinx":      {"roles": ["Bot"],          "meta": 1.7, "archetype": "Scaling"},
    "Kalista":   {"roles": ["Bot"],          "meta": 2.0, "archetype": "Dive"},
    "Ezreal":    {"roles": ["Bot"],          "meta": 1.4, "archetype": "Poke"},
    "Rell":      {"roles": ["Support"],      "meta": 2.4, "archetype": "Engage"},
    "Rakan":     {"roles": ["Support"],      "meta": 2.2, "archetype": "Engage"},
    "Nautilus":  {"roles": ["Support"],      "meta": 1.8, "archetype": "Pick"},
    "Leona":     {"roles": ["Support"],      "meta": 1.7, "archetype": "Engage"},
    "Braum":     {"roles": ["Support"],      "meta": 1.9, "archetype": "Frontline"},
    "Alistar":   {"roles": ["Support"],      "meta": 1.6, "archetype": "Engage"},
    "Poppy":     {"roles": ["Support", "Jungle"], "meta": 2.1, "archetype": "Frontline"},
}

LOL_SYNERGIES: list[tuple[str, str, float, str]] = [
    ("Orianna", "Xin Zhao", 2.4, "Ball delivery on Crescent Guard dive guarantees multi-target Shockwave"),
    ("Orianna", "Rell", 2.6, "Magnet Storm pulls enemies directly into Orianna Command: Shockwave"),
    ("Orianna", "Vi", 2.5, "Cease and Desist unstoppable ball delivery onto enemy carry"),
    ("Ahri", "Vi", 2.7, "Point-and-click lockdown chains directly into Charm for high-percentage picks"),
    ("Ahri", "Viego", 2.2, "Charm pick bursts trigger immediate Viego Sovereign's Domination reset chain"),
    ("Kai'Sa", "Rell", 2.4, "Multi-man engage stacks Plasma instantly for Killer Instinct follow-up"),
    ("Kai'Sa", "Nautilus", 2.2, "Reliable Depth Charge + Passive CC guarantees early bot lane kill threat"),
    ("Ashe", "Braum", 2.5, "Frost Shot slow guarantees fast Concussive Blows proc and safe disengage"),
    ("Ashe", "Maokai", 2.1, "Global Crystal Arrow setup chains into Nature's Grasp objective zoning"),
    ("Rumble", "Maokai", 2.6, "Nature's Grasp locks teams inside Equalizer corridor at Voidgrubs/Dragon"),
    ("Rumble", "Skarner", 2.3, "Impale drags carries across Equalizer burn line"),
    ("Taliyah", "Maokai", 2.4, "Twisted Advance guarantees Seismic Shove combo in early mid 2v2"),
    ("Varus", "Rakan", 2.0, "Chain of Corruption + Grand Entrance creates chained AoE engage"),
    ("Sejuani", "Renekton", 2.3, "Fast melee Permafrost stacking enables early top/mid dive execution"),
    ("Sejuani", "Jax", 2.1, "Melee skirmish synergy spikes at 6 for Voidgrubs contests"),
    ("Jinx", "Ornn", 2.1, "Masterwork scaling frontline protects Jinx Excited! reset windows"),
    ("Azir", "Gnar", 2.0, "GNAR! wall-slam combos cleanly into Emperor's Divide displacement"),
]

LOL_COUNTERS: list[tuple[str, str, float, str]] = [
    ("Taliyah", "Tristana", 2.8, "Unraveled Earth punishes Rocket Jump resets in lane and teamfights"),
    ("Taliyah", "Kai'Sa", 2.2, "Minefield blocks Killer Instinct dash angles into backline"),
    ("Poppy", "Vi", 2.9, "Steadfast Presence cancels Vault Breaker engage on reaction"),
    ("Poppy", "Rakan", 2.7, "W zone stops Grand Entrance initiation cold"),
    ("Poppy", "Sejuani", 2.2, "Cancels Arctic Assault dash and knocks frontline out of pit"),
    ("Braum", "Ornn", 2.6, "Unbreakable blocks Call of the Forge ram recast in river choke points"),
    ("Braum", "Varus", 2.1, "Shield intercepts Piercing Arrow poke and Chain of Corruption"),
    ("Braum", "Leona", 2.0, "Stand Behind Me + Concussive Blows turns Leona all-in dives"),
    ("Rumble", "K'Sante", 2.5, "Flamespitter harasses K'Sante off early waves and controls Voidgrub priority"),
    ("Rumble", "Ornn", 2.2, "Dominates early top priority and melts tank resistances with Equalizer"),
    ("Gnar", "Renekton", 2.1, "Range advantage bullies Renekton before first recall and outscales side-lane"),
    ("Jax", "Aatrox", 2.2, "Counter Strike dodges passive auto and outscales in 1v1 sidelane pressure"),
    ("Ahri", "Tristana", 2.3, "Charm interrupts Rocket Jump trajectory during mid skirmishes"),
    ("Ashe", "Varus", 1.9, "Longer range + Hawkshot tracks enemy bot-side jungle pathing early"),
    ("Xin Zhao", "Sejuani", 2.0, "Wins level 3-4 river crab skirmish and punishes predictable Top-to-Bot clears"),
    ("Viego", "Sejuani", 1.8, "Out-tempos full clear and snowballs resets off frontline tank picks"),
    ("Skarner", "Xin Zhao", 2.1, "Higher early skirmish durability and objective wall-gank pressure"),
    ("Syndra", "Azir", 2.0, "Out-ranges early lane and punishes Shurima Shuffle attempts with Scatter the Weak"),
    ("Orianna", "Taliyah", 1.8, "Superior wave control and zone threat around Dragon/Baron pits"),
    ("Maokai", "Varus", 2.2, "Vision sapling control + unavoidable Twisted Advance punishes immobile ADC"),
]

# ---------------------------------------------------------------------------
# VALORANT Competitive Meta, Map Affinity, Synergy & Counter Matrices
# ---------------------------------------------------------------------------

VAL_ROLES = ["Duelist", "Initiator", "Controller", "Sentinel"]
VAL_MAPS = ["Ascent", "Lotus", "Haven", "Bind", "Split", "Sunset", "Abyss"]

VAL_AGENTS: dict[str, dict[str, Any]] = {
    "Jett":      {"roles": ["Duelist"],    "meta": 2.4, "archetype": "Fast-Exec",  "maps": {"Ascent": 2.4, "Haven": 1.8, "Abyss": 2.2}},
    "Raze":      {"roles": ["Duelist"],    "meta": 2.5, "archetype": "Explosive",  "maps": {"Lotus": 2.6, "Bind": 2.7, "Split": 2.6, "Sunset": 2.2}},
    "Neon":      {"roles": ["Duelist"],    "meta": 2.3, "archetype": "Fast-Exec",  "maps": {"Haven": 2.6, "Sunset": 2.4, "Lotus": 1.9}},
    "Sova":      {"roles": ["Initiator"],  "meta": 2.3, "archetype": "Info-Default","maps": {"Ascent": 2.7, "Haven": 2.3, "Abyss": 2.2}},
    "Fade":      {"roles": ["Initiator"],  "meta": 2.1, "archetype": "Explosive",  "maps": {"Lotus": 2.5, "Bind": 2.1, "Split": 2.0}},
    "Breach":    {"roles": ["Initiator"],  "meta": 2.0, "archetype": "Fast-Exec",  "maps": {"Haven": 2.5, "Sunset": 2.1, "Lotus": 1.8}},
    "KAY/O":     {"roles": ["Initiator"],  "meta": 2.1, "archetype": "Anti-Exec",  "maps": {"Ascent": 2.5, "Abyss": 1.8}},
    "Gekko":     {"roles": ["Initiator"],  "meta": 2.0, "archetype": "Post-Plant", "maps": {"Bind": 2.4, "Sunset": 2.3, "Lotus": 1.7}},
    "Skye":      {"roles": ["Initiator"],  "meta": 1.9, "archetype": "Info-Default","maps": {"Split": 2.4, "Bind": 2.1}},
    "Omen":      {"roles": ["Controller"], "meta": 2.6, "archetype": "Default",    "maps": {"Ascent": 2.6, "Lotus": 2.5, "Haven": 2.5, "Split": 2.4, "Sunset": 2.3}},
    "Viper":     {"roles": ["Controller"], "meta": 2.4, "archetype": "Post-Plant", "maps": {"Lotus": 2.6, "Bind": 2.6, "Split": 2.5}},
    "Brimstone": {"roles": ["Controller"], "meta": 1.8, "archetype": "Post-Plant", "maps": {"Bind": 2.5, "Fracture": 2.2}},
    "Astra":     {"roles": ["Controller"], "meta": 1.9, "archetype": "Info-Default","maps": {"Abyss": 2.3, "Split": 2.0}},
    "Killjoy":   {"roles": ["Sentinel"],   "meta": 2.3, "archetype": "Anti-Exec",  "maps": {"Ascent": 2.6, "Lotus": 2.2}},
    "Cypher":    {"roles": ["Sentinel"],   "meta": 2.5, "archetype": "Info-Default","maps": {"Haven": 2.6, "Split": 2.5, "Sunset": 2.6, "Abyss": 2.4}},
}

VAL_SYNERGIES: list[tuple[str, str, float, str]] = [
    ("Neon", "Breach", 2.9, "Fault Line + Flashpoint guarantees clean High Gear site entry bursts"),
    ("Raze", "Fade", 2.8, "Seize + Paint Shells combo delivers high-percentage choke kills on Lotus/Bind"),
    ("Jett", "Sova", 2.5, "Recon Bolt + Dash timing breaks anchor crosshairs on Ascent/Haven"),
    ("Jett", "KAY/O", 2.3, "FLASH/drive pop-flash + ZERO/point knife clears Sentinel setups for Jett entry"),
    ("Omen", "Viper", 2.6, "Double-controller smoke layering dominates Lotus/Split mid-round conditioning"),
    ("Brimstone", "Viper", 2.5, "Orbital Strike + Snake Bite post-plant denial locks Bind retakes"),
    ("Omen", "Killjoy", 2.2, "Paranoia + Nanoswarm combo punishes tight site chokes"),
    ("Gekko", "Raze", 2.2, "Wingman plant frees Raze to take aggressive post-plant space"),
    ("Skye", "Omen", 2.1, "Trailblazer clear + Paranoia enables explosive Split Mid-Mail splits"),
]

VAL_COUNTERS: list[tuple[str, str, float, str]] = [
    ("KAY/O", "Killjoy", 2.7, "ZERO/point suppression disables Turret, Alarmbot, and Lockdown timings"),
    ("KAY/O", "Cypher", 2.5, "Suppresses Trapwires and Cage setups before fast site crunches"),
    ("Sova", "Cypher", 2.6, "Shock Darts reliably clear default Cypher Trapwires from safety"),
    ("Raze", "Cypher", 2.4, "Blast Pack + Paint Shells break Sentinel trips while taking entry space"),
    ("Breach", "Cypher", 2.3, "Aftershock clears corner anchors and forces Sentinel off trip lineups"),
    ("Cypher", "Jett", 2.2, "Unbreakable site Trapwires punish Jett cloudburst-dash entries"),
    ("Cypher", "Neon", 2.4, "Tripwire setups hard-stop Neon High Gear slides on Haven/Sunset"),
    ("Killjoy", "Raze", 2.0, "Turret chip + Lockdown retakes punish over-committed Raze execs"),
    ("Viper", "Jett", 2.1, "Decay + Toxic Screen cuts Operator sightlines on long angles"),
    ("Fade", "Omen", 1.9, "Prowlers and Haunt flush Omen off one-way smoke angles"),
]


def _get_catalog(title: GameTitle) -> dict[str, dict[str, Any]]:
    return LOL_CHAMPIONS if title == "lol" else VAL_AGENTS


def _get_synergies(title: GameTitle) -> list[tuple[str, str, float, str]]:
    return LOL_SYNERGIES if title == "lol" else VAL_SYNERGIES


def _get_counters(title: GameTitle) -> list[tuple[str, str, float, str]]:
    return LOL_COUNTERS if title == "lol" else VAL_COUNTERS


def _get_roles(title: GameTitle) -> list[str]:
    return LOL_ROLES if title == "lol" else VAL_ROLES


def _extract_opponent_comfort(
    series_list: list[GridSeries],
    title: GameTitle,
    opponent_team_id: str | None,
) -> dict[str, float]:
    """Compute opponent unit comfort score (0..3.0) from parsed GRID series."""
    if not opponent_team_id:
        return {}
    appearances: dict[str, int] = {}
    wins: dict[str, int] = {}
    total_games = 0

    for series in series_list:
        if series.title != title:
            continue
        if not any(t.id == opponent_team_id for t in series.teams):
            continue
        for game in series.games:
            total_games += 1
            won = game.winnerTeamId == opponent_team_id
            for p in game.playerStats:
                if p.get("teamId") != opponent_team_id:
                    continue
                unit = p.get("champion") or p.get("agent")
                if not unit:
                    continue
                appearances[unit] = appearances.get(unit, 0) + 1
                if won:
                    wins[unit] = wins.get(unit, 0) + 1

    if total_games == 0:
        return {}

    comfort: dict[str, float] = {}
    for unit, count in appearances.items():
        wr = wins.get(unit, 0) / count
        presence = count / total_games
        comfort[unit] = round(min(3.0, presence * 1.8 + wr * 1.2), 2)
    return comfort


def _dominant_archetype(units: list[str], catalog: dict[str, dict[str, Any]]) -> str:
    if not units:
        return "Unassigned"
    counts: dict[str, int] = {}
    for u in units:
        arch = catalog.get(u, {}).get("archetype", "Flex")
        counts[arch] = counts.get(arch, 0) + 1
    return max(counts.items(), key=lambda kv: kv[1])[0]


def _missing_roles(picks: list[tuple[str, str]], title: GameTitle, catalog: dict[str, dict[str, Any]]) -> list[str]:
    required = _get_roles(title)
    covered: set[str] = set()
    for unit, explicit_role in picks:
        if explicit_role in required:
            covered.add(explicit_role)
        else:
            for r in catalog.get(unit, {}).get("roles", []):
                if r in required and r not in covered:
                    covered.add(r)
                    break
    return [r for r in required if r not in covered]


def _evaluate_core(
    title: GameTitle,
    map_name: str,
    blue_units: list[tuple[str, str]],
    red_units: list[tuple[str, str]],
    blue_bans: list[str],
    red_bans: list[str],
    comfort: dict[str, float],
) -> tuple[float, list[WinProbFactor], list[SynergyLink], list[CounterMatchup], list[str], list[str]]:
    """Core deterministic log-odds evaluation returning win prob & transparent breakdown."""
    catalog = _get_catalog(title)
    synergy_table = _get_synergies(title)
    counter_table = _get_counters(title)

    factors: list[WinProbFactor] = []

    # 1. Side / Map baseline advantage
    side_delta = 1.1 if title == "lol" else (0.8 if map_name in {"Ascent", "Split", "Bind"} else -0.4)
    factors.append(
        WinProbFactor(
            factor="side_map_bias",
            label="Blue Side First-Pick" if title == "lol" else f"{map_name} Comp Tempo",
            delta=round(side_delta, 2),
            explanation=(
                "Blue side holds first-pick priority on Summoner's Rift (+1.1% baseline)."
                if title == "lol"
                else f"Map baseline adjustment for {map_name} defensive/attack side economy."
            ),
        )
    )

    # 2. Patch meta & map affinity delta
    def unit_strength(unit: str) -> float:
        entry = catalog.get(unit)
        if not entry:
            return 1.5
        base = float(entry["meta"])
        if title == "valorant":
            map_bonus = float(entry.get("maps", {}).get(map_name, 1.5)) - 1.5
            return base + map_bonus * 0.7
        return base

    blue_names = [u for u, _ in blue_units]
    red_names = [u for u, _ in red_units]
    meta_delta = sum(unit_strength(u) for u in blue_names) - sum(unit_strength(u) for u in red_names)
    factors.append(
        WinProbFactor(
            factor="meta_strength",
            label="Patch Meta & Map Affinity",
            delta=round(meta_delta, 2),
            explanation=f"Aggregate tier & map win-rate strength across {len(blue_names)} Cloud9 vs {len(red_names)} opponent picks.",
        )
    )

    # 3. Synergy matrix delta
    synergies: list[SynergyLink] = []
    blue_syn = 0.0
    red_syn = 0.0
    blue_set = set(blue_names)
    red_set = set(red_names)
    for a, b, bonus, reason in synergy_table:
        if a in blue_set and b in blue_set:
            blue_syn += bonus
            synergies.append(SynergyLink(unitA=a, unitB=b, team="blue", bonus=bonus, reason=reason))
        if a in red_set and b in red_set:
            red_syn += bonus
            synergies.append(SynergyLink(unitA=a, unitB=b, team="red", bonus=bonus, reason=reason))
    syn_delta = blue_syn - red_syn
    factors.append(
        WinProbFactor(
            factor="synergy_matrix",
            label="Combo & Execution Synergy",
            delta=round(syn_delta, 2),
            explanation=f"Detected {len([s for s in synergies if s.team == 'blue'])} Cloud9 combo pairs vs {len([s for s in synergies if s.team == 'red'])} opponent pairs.",
        )
    )

    # 4. Head-to-head counter-pick matrix delta
    counters: list[CounterMatchup] = []
    counter_delta = 0.0
    for winner, loser, weight, reason in counter_table:
        if winner in blue_set and loser in red_set:
            counter_delta += weight
            counters.append(CounterMatchup(ourUnit=winner, enemyUnit=loser, delta=weight, reason=reason))
        if winner in red_set and loser in blue_set:
            counter_delta -= weight
            counters.append(CounterMatchup(ourUnit=loser, enemyUnit=winner, delta=-weight, reason=f"Countered by {winner}: {reason}"))
    factors.append(
        WinProbFactor(
            factor="counter_matrix",
            label="Head-to-Head Matchup Counters",
            delta=round(counter_delta, 2),
            explanation=f"Evaluated {len(counters)} direct lane/utility counter interactions.",
        )
    )

    # 5. Role completeness & composition integrity
    missing_blue = _missing_roles(blue_units, title, catalog)
    missing_red = _missing_roles(red_units, title, catalog)
    role_delta = 0.0
    if len(blue_names) >= 4:
        role_delta -= len(missing_blue) * 1.4
    if len(red_names) >= 4:
        role_delta += len(missing_red) * 1.4
    if title == "lol" and len(blue_names) == 5 and not missing_blue:
        role_delta += 1.2
    if title == "valorant" and len(blue_names) == 5 and not missing_blue:
        role_delta += 1.2
    factors.append(
        WinProbFactor(
            factor="role_coverage",
            label="Role Balance & Comp Integrity",
            delta=round(role_delta, 2),
            explanation=(
                "All core roles covered cleanly."
                if not missing_blue
                else f"Cloud9 still needs: {', '.join(missing_blue)}."
            ),
        )
    )

    # 6. Opponent comfort denial (from GRID series telemetry)
    comfort_delta = 0.0
    denied_units: list[str] = []
    conceded_units: list[str] = []
    for u, score in comfort.items():
        if u in blue_bans or u in blue_set:
            comfort_delta += score * 0.65
            denied_units.append(u)
        elif u in red_set:
            comfort_delta -= score * 0.85
            conceded_units.append(u)
    factors.append(
        WinProbFactor(
            factor="opponent_comfort",
            label="GRID Scouting Comfort Denial",
            delta=round(comfort_delta, 2),
            explanation=(
                f"Denied {', '.join(denied_units[:3]) or 'none'}; opponent holds {', '.join(conceded_units[:3]) or 'none'}."
                if comfort
                else "Select an opponent team to activate GRID comfort-pick adjustments."
            ),
        )
    )

    total_score = sum(f.delta for f in factors)
    # Logistic mapping centered at 50%, calibrated so +10 composite delta ≈ +28% win prob
    prob = 100.0 / (1.0 + math.exp(-0.135 * total_score))
    prob = round(max(5.0, min(95.0, prob)), 1)
    return prob, factors, synergies, counters, missing_blue, missing_red


def evaluate_draft(
    req: DraftEvaluationRequest,
    series_list: list[GridSeries],
) -> DraftEvaluationResponse:
    """Evaluate current live draft state and compute ranked Counter-Pick / Ban recommendations."""
    catalog = _get_catalog(req.title)
    map_name = req.mapName or ("Summoner's Rift" if req.title == "lol" else "Ascent")

    blue_units = [(s.unit, s.role) for s in req.bluePicks]
    red_units = [(s.unit, s.role) for s in req.redPicks]

    comfort = _extract_opponent_comfort(series_list, req.title, req.opponentTeamId)

    blue_prob, factors, synergies, counters, missing_blue, missing_red = _evaluate_core(
        title=req.title,
        map_name=map_name,
        blue_units=blue_units,
        red_units=red_units,
        blue_bans=req.blueBans,
        red_bans=req.redBans,
        comfort=comfort,
    )

    # Determine unavailable units (LoL forbids any duplicate across bans & both teams;
    # VALORANT allows mirror agent comps between teams, forbidding only duplicates on the same team or banned maps)
    taken_blue = {u for u, _ in blue_units}
    taken_red = {u for u, _ in red_units}
    banned = set(req.blueBans) | set(req.redBans)
    if req.title == "lol":
        unavailable = taken_blue | taken_red | banned
    else:
        unavailable = taken_blue | banned

    need_ban = req.title == "lol" and len(req.blueBans) < 5 and len(req.bluePicks) < 3
    recs: list[DraftRecommendation] = []

    for unit, meta in catalog.items():
        if unit in unavailable:
            continue
        unit_roles: list[str] = meta["roles"]
        primary_role = next((r for r in unit_roles if r in missing_blue), unit_roles[0])

        # Skip redundant role recommendations if Blue already has all roles or already filled this role when other roles are missing
        if len(blue_units) < 5 and missing_blue and primary_role not in missing_blue and req.title == "lol":
            continue

        # Simulate adding this unit as Cloud9's next pick
        sim_blue = [*blue_units, (unit, primary_role)]
        sim_prob, _, sim_syn, sim_cnt, _, _ = _evaluate_core(
            title=req.title,
            map_name=map_name,
            blue_units=sim_blue,
            red_units=red_units,
            blue_bans=req.blueBans,
            red_bans=req.redBans,
            comfort=comfort,
        )
        delta = round(sim_prob - blue_prob, 1)

        unit_syn = round(sum(s.bonus for s in sim_syn if s.team == "blue" and (s.unitA == unit or s.unitB == unit)), 1)
        unit_cnt = round(sum(c.delta for c in sim_cnt if c.ourUnit == unit and c.delta > 0), 1)
        unit_comfort = round(comfort.get(unit, 0.0), 1)

        rationale_parts: list[str] = []
        if unit_cnt > 0:
            best_c = next((c for c in sim_cnt if c.ourUnit == unit and c.delta > 0), None)
            if best_c:
                rationale_parts.append(f"Counters {best_c.enemyUnit} ({best_c.reason})")
        if unit_syn > 0:
            best_s = next((s for s in sim_syn if s.team == "blue" and (s.unitA == unit or s.unitB == unit)), None)
            if best_s:
                partner = best_s.unitB if best_s.unitA == unit else best_s.unitA
                rationale_parts.append(f"Synergizes with {partner}")
        if unit_comfort >= 1.2:
            rationale_parts.append(f"Denies opponent GRID comfort pick ({unit_comfort:.1f} threat)")
        if not rationale_parts:
            rationale_parts.append(
                f"High patch priority {primary_role} ({meta['archetype']} profile)"
                if req.title == "lol"
                else f"Top {map_name} {primary_role} ({meta['archetype']} profile)"
            )

        recs.append(
            DraftRecommendation(
                unit=unit,
                role=primary_role,
                actionType="pick",
                projectedWinProb=sim_prob,
                winProbDelta=delta,
                synergyScore=unit_syn,
                counterScore=unit_cnt,
                comfortDenialScore=unit_comfort,
                archetype=meta["archetype"],
                rationale="; ".join(rationale_parts),
            )
        )

    recs.sort(key=lambda r: (r.winProbDelta, r.counterScore, r.synergyScore, r.comfortDenialScore), reverse=True)
    top_recs = recs[:6]

    # If in ban phase for LoL and opponent comfort picks are open, surface top target ban too
    if need_ban and comfort:
        ban_candidates = [
            (u, score)
            for u, score in sorted(comfort.items(), key=lambda kv: kv[1], reverse=True)
            if u not in unavailable and u in catalog
        ]
        if ban_candidates:
            ban_unit, score = ban_candidates[0]
            sim_prob_ban, _, _, _, _, _ = _evaluate_core(
                title=req.title,
                map_name=map_name,
                blue_units=blue_units,
                red_units=red_units,
                blue_bans=[*req.blueBans, ban_unit],
                red_bans=req.redBans,
                comfort=comfort,
            )
            top_recs = [
                DraftRecommendation(
                    unit=ban_unit,
                    role=catalog[ban_unit]["roles"][0],
                    actionType="ban",
                    projectedWinProb=sim_prob_ban,
                    winProbDelta=round(sim_prob_ban - blue_prob, 1),
                    synergyScore=0.0,
                    counterScore=0.0,
                    comfortDenialScore=score,
                    archetype=catalog[ban_unit]["archetype"],
                    rationale=f"Target Ban: Opponent's top GRID comfort signature ({score:.1f}/3.0 threat index).",
                ),
                *top_recs[:5],
            ]

    total_picks = len(blue_units) + len(red_units)
    confidence = round(min(96.0, 58.0 + total_picks * 3.6 + (4.0 if comfort else 0.0)), 1)

    if len(blue_units) >= 5 and len(red_units) >= 5:
        next_hint = "Draft Locked — Ready for Game-Plan & Coach Q&A"
    elif len(blue_units) <= len(red_units):
        next_hint = f"Cloud9 Pick #{len(blue_units) + 1} ({', '.join(missing_blue[:2]) or 'Flex'})"
    else:
        next_hint = f"Opponent Response Pick #{len(red_units) + 1}"

    return DraftEvaluationResponse(
        title=req.title,
        mapName=map_name,
        blueWinProb=blue_prob,
        redWinProb=round(100.0 - blue_prob, 1),
        deltaFromBaseline=round(blue_prob - 50.0, 1),
        confidence=confidence,
        blueArchetype=_dominant_archetype([u for u, _ in blue_units], catalog),
        redArchetype=_dominant_archetype([u for u, _ in red_units], catalog),
        missingRolesBlue=missing_blue,
        missingRolesRed=missing_red,
        deltaBreakdown=factors,
        synergies=synergies,
        counters=counters,
        recommendations=top_recs,
        nextPhaseHint=next_hint,
    )


def get_draft_catalog(title: GameTitle) -> dict[str, Any]:
    """Return selectable champions/agents, roles, maps, and pro presets for the SPA."""
    catalog = _get_catalog(title)
    units = [
        {
            "name": name,
            "roles": meta["roles"],
            "meta": meta["meta"],
            "archetype": meta["archetype"],
            "maps": meta.get("maps", {}),
        }
        for name, meta in sorted(catalog.items(), key=lambda kv: kv[1]["meta"], reverse=True)
    ]

    if title == "lol":
        preset = {
            "name": "LTA Playoffs G3 — C9 vs Team Liquid",
            "mapName": "Summoner's Rift",
            "opponentTeamId": "tl-lol",
            "blueBans": ["Ziggs", "Maokai", "Varus"],
            "redBans": ["Vi", "Orianna", "Xin Zhao"],
            "bluePicks": [
                {"unit": "Rumble", "role": "Top"},
                {"unit": "Viego", "role": "Jungle"},
                {"unit": "Ashe", "role": "Bot"},
            ],
            "redPicks": [
                {"unit": "Sejuani", "role": "Jungle"},
                {"unit": "Tristana", "role": "Mid"},
                {"unit": "Ezreal", "role": "Bot"},
                {"unit": "K'Sante", "role": "Top"},
            ],
        }
    else:
        preset = {
            "name": "VCT Americas Semifinal — C9 vs Sentinels (Haven)",
            "mapName": "Haven",
            "opponentTeamId": "sen-val",
            "blueBans": ["Abyss"],
            "redBans": ["Bind"],
            "bluePicks": [
                {"unit": "Neon", "role": "Duelist"},
                {"unit": "Omen", "role": "Controller"},
                {"unit": "Cypher", "role": "Sentinel"},
            ],
            "redPicks": [
                {"unit": "Jett", "role": "Duelist"},
                {"unit": "Sova", "role": "Initiator"},
                {"unit": "Omen", "role": "Controller"},
                {"unit": "Cypher", "role": "Sentinel"},
            ],
        }

    return {
        "title": title,
        "roles": _get_roles(title),
        "maps": ["Summoner's Rift"] if title == "lol" else VAL_MAPS,
        "units": units,
        "preset": preset,
    }
