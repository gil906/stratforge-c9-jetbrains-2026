"""Automated Scouting Report Generator from multi-match GRID telemetry.

Aggregates opponent draft tendencies, ban priorities, early-game jungle pathing (LoL) or
economy/pistol conversion & site splits (VALORANT), player pools, and actionable counter-plans.
Supports deterministic export to executive Markdown (.md) and structured JSON (.json).
"""

from __future__ import annotations

from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from app.models import (
    BanPriorityItem,
    EarlyGamePattern,
    GameTitle,
    GridSeries,
    PlayerTendency,
    ScoutingReport,
)


class TeamNotFoundError(LookupError):
    """Raised when no GRID telemetry exists for the requested team ID."""


def list_scouting_teams(series_list: list[GridSeries], title: GameTitle | None = None) -> list[dict[str, Any]]:
    """Return unique teams available in the loaded GRID telemetry."""
    teams_map: dict[str, dict[str, Any]] = {}
    game_counts: Counter[str] = Counter()
    series_counts: Counter[str] = Counter()

    for series in series_list:
        if title and series.title != title:
            continue
        for t in series.teams:
            series_counts[t.id] += 1
            game_counts[t.id] += len(series.games)
            if t.id not in teams_map:
                teams_map[t.id] = {
                    "id": t.id,
                    "name": t.name,
                    "tag": t.tag,
                    "region": t.region,
                    "title": series.title,
                    "isCloud9": t.tag.upper() == "C9" or "cloud9" in t.name.lower(),
                }

    results = []
    for tid, info in teams_map.items():
        results.append(
            {
                **info,
                "seriesCount": series_counts[tid],
                "gameCount": game_counts[tid],
            }
        )
    # Show opponent teams first, then Cloud9
    results.sort(key=lambda r: (r["isCloud9"], -r["gameCount"], r["name"]))
    return results


def generate_scouting_report(
    team_id: str,
    series_list: list[GridSeries],
) -> ScoutingReport:
    """Synthesize a full coaching scouting brief for `team_id` from GRID series."""
    matching_series: list[GridSeries] = []
    target_team = None

    for s in series_list:
        for t in s.teams:
            if t.id == team_id:
                matching_series.append(s)
                target_team = t
                break

    if not matching_series or target_team is None:
        raise TeamNotFoundError(f"No GRID telemetry found for team '{team_id}'.")

    title: GameTitle = matching_series[0].title
    games_analyzed = 0
    games_won = 0

    unit_picks: Counter[str] = Counter()
    unit_bans_against: Counter[str] = Counter()
    unit_wins: Counter[str] = Counter()
    unit_roles: dict[str, str] = {}

    player_records: dict[str, dict[str, Any]] = {}
    side_or_map_records: dict[str, dict[str, int]] = defaultdict(lambda: {"games": 0, "wins": 0})

    # Title-specific accumulators
    lol_gd10: list[float] = []
    lol_gd15: list[float] = []
    lol_fb_count = 0
    lol_path_starts: Counter[str] = Counter()
    lol_voidgrubs: list[int] = []
    lol_dragons: list[int] = []
    lol_vision: list[float] = []

    val_pistol_wins = 0
    val_pistol_total = 0
    val_force_wins = 0
    val_force_attempts = 0
    val_eco_wins = 0
    val_eco_attempts = 0
    val_fb_conv_rates: list[float] = []
    val_site_totals: dict[str, list[float]] = defaultdict(list)
    val_attack_wins = 0
    val_defense_wins = 0

    for series in matching_series:
        for game in series.games:
            games_analyzed += 1
            won = game.winnerTeamId == team_id
            if won:
                games_won += 1

            t_stats = game.teamStats.get(team_id, {})

            # Side / Map splits
            if title == "lol":
                side = str(t_stats.get("side") or ("blue" if game.blueSideTeamId == team_id else "red")).title() + " Side"
                side_or_map_records[side]["games"] += 1
                if won:
                    side_or_map_records[side]["wins"] += 1
            else:
                side_or_map_records[game.mapName]["games"] += 1
                if won:
                    side_or_map_records[game.mapName]["wins"] += 1

            # Draft presence & ban tracking
            for action in game.draftActions:
                if action.type == "ban" and action.teamId != team_id:
                    unit_bans_against[action.draftable] += 1
                    if action.role:
                        unit_roles.setdefault(action.draftable, action.role)
                elif action.type == "pick" and action.teamId == team_id:
                    unit_picks[action.draftable] += 1
                    if won:
                        unit_wins[action.draftable] += 1
                    if action.role:
                        unit_roles.setdefault(action.draftable, action.role)

            # Player telemetry
            for p in game.playerStats:
                if p.get("teamId") != team_id:
                    continue
                handle = str(p.get("handle", "Unknown"))
                role = str(p.get("role", "Flex"))
                unit = str(p.get("champion") or p.get("agent") or "Unknown")
                unit_roles.setdefault(unit, role)
                if unit_picks[unit] == 0:
                    # Fallback if draftActions omitted picks
                    unit_picks[unit] += 1
                    if won:
                        unit_wins[unit] += 1

                rec = player_records.setdefault(
                    handle,
                    {
                        "role": role,
                        "games": 0,
                        "wins": 0,
                        "units": Counter(),
                        "kills": 0,
                        "deaths": 0,
                        "assists": 0,
                        "gd15": [],
                        "acs": [],
                        "kast": [],
                        "fk": 0,
                    },
                )
                rec["games"] += 1
                if won:
                    rec["wins"] += 1
                rec["units"][unit] += 1
                rec["kills"] += int(p.get("kills", 0))
                rec["deaths"] += int(p.get("deaths", 0))
                rec["assists"] += int(p.get("assists", 0))
                if "goldDiffAt15" in p and p["goldDiffAt15"] is not None:
                    rec["gd15"].append(float(p["goldDiffAt15"]))
                if "acs" in p and p["acs"] is not None:
                    rec["acs"].append(float(p["acs"]))
                if "kast" in p and p["kast"] is not None:
                    rec["kast"].append(float(p["kast"]))
                rec["fk"] += int(p.get("firstKills", 0))

            # Early-game & Economy metrics
            if title == "lol":
                if "goldDiffAt10" in t_stats:
                    lol_gd10.append(float(t_stats["goldDiffAt10"]))
                if "goldDiffAt15" in t_stats:
                    lol_gd15.append(float(t_stats["goldDiffAt15"]))
                if t_stats.get("firstBlood"):
                    lol_fb_count += 1
                if t_stats.get("junglePathStart"):
                    lol_path_starts[str(t_stats["junglePathStart"])] += 1
                if "voidgrubs" in t_stats:
                    lol_voidgrubs.append(int(t_stats["voidgrubs"]))
                if "dragons" in t_stats:
                    lol_dragons.append(int(t_stats["dragons"]))
                if "visionScorePerMin" in t_stats:
                    lol_vision.append(float(t_stats["visionScorePerMin"]))
            else:
                val_pistol_wins += int(t_stats.get("pistolWins", 0))
                val_pistol_total += int(t_stats.get("pistolTotal", 0))
                val_force_wins += int(t_stats.get("forceBuyConversions", 0))
                val_force_attempts += int(t_stats.get("forceBuyAttempts", 0))
                val_eco_wins += int(t_stats.get("ecoConversions", 0))
                val_eco_attempts += int(t_stats.get("ecoAttempts", 0))
                if "firstBloodConversionRate" in t_stats:
                    val_fb_conv_rates.append(float(t_stats["firstBloodConversionRate"]))
                for site, ratio in (t_stats.get("sitePreference") or {}).items():
                    val_site_totals[site].append(float(ratio))
                val_attack_wins += int(t_stats.get("attackRoundsWon", 0))
                val_defense_wins += int(t_stats.get("defenseRoundsWon", 0))

    overall_wr = round((games_won / games_analyzed) * 100.0, 1) if games_analyzed else 0.0

    # 1. Ban Priorities
    all_units = set(unit_picks.keys()) | set(unit_bans_against.keys())
    ban_priorities: list[BanPriorityItem] = []
    for unit in all_units:
        picks = unit_picks[unit]
        bans = unit_bans_against[unit]
        presence = round(min(100.0, ((picks + bans) / max(1, games_analyzed)) * 100.0), 1)
        wr = round((unit_wins[unit] / picks) * 100.0, 1) if picks > 0 else 65.0
        # Weighted score combining presence, opponent bans drawn, and win rate
        priority_score = round(min(99.0, presence * 0.52 + (bans / max(1, games_analyzed)) * 28.0 + wr * 0.28), 1)
        if priority_score >= 68.0:
            tier = "Must-Ban"
        elif priority_score >= 48.0:
            tier = "High Priority"
        else:
            tier = "Situational"

        rationale = (
            f"Picked {picks}x / banned away {bans}x across {games_analyzed} games ({presence:.0f}% presence, {wr:.0f}% WR)."
            if picks > 0
            else f"Target-banned {bans}x in {games_analyzed} games — opponent pocket priority."
        )
        ban_priorities.append(
            BanPriorityItem(
                unit=unit,
                role=unit_roles.get(unit, "Flex"),
                presencePct=presence,
                opponentWinRate=wr,
                priorityScore=priority_score,
                tier=tier,
                rationale=rationale,
            )
        )
    ban_priorities.sort(key=lambda b: (b.priorityScore, b.presencePct), reverse=True)
    ban_priorities = ban_priorities[:6]

    # 2. Early-game Pathing (LoL) or Economy/Pistol Patterns (VALORANT)
    early_patterns: list[EarlyGamePattern] = []
    game_plan_counters: list[str] = []

    if title == "lol":
        top_path, path_cnt = lol_path_starts.most_common(1)[0] if lol_path_starts else ("Balanced", 0)
        path_pct = round((path_cnt / max(1, games_analyzed)) * 100.0)
        avg_gd10 = round(sum(lol_gd10) / max(1, len(lol_gd10)))
        avg_gd15 = round(sum(lol_gd15) / max(1, len(lol_gd15)))
        fb_pct = round((lol_fb_count / max(1, games_analyzed)) * 100.0)
        avg_grubs = round(sum(lol_voidgrubs) / max(1, len(lol_voidgrubs)), 1)
        avg_drakes = round(sum(lol_dragons) / max(1, len(lol_dragons)), 1)

        early_patterns.extend(
            [
                EarlyGamePattern(
                    metric="Primary Jungle Pathing",
                    value=f"{top_path} ({path_pct}%)",
                    benchmark="50% split",
                    signal="exploitable" if path_pct >= 65 else "neutral",
                    detail=f"{target_team.tag} starts {top_path} in {path_cnt}/{games_analyzed} games, telegraphing level-3 river timing.",
                ),
                EarlyGamePattern(
                    metric="Early Gold Diff (@10 / @15)",
                    value=f"{avg_gd10:+d}g / {avg_gd15:+d}g",
                    benchmark="+0g even",
                    signal="threat" if avg_gd15 >= 500 else ("exploitable" if avg_gd15 <= -500 else "neutral"),
                    detail="Measures early lane-to-objective conversion before Baron spawn.",
                ),
                EarlyGamePattern(
                    metric="First Blood Rate",
                    value=f"{fb_pct}% ({lol_fb_count}/{games_analyzed})",
                    benchmark="50% league avg",
                    signal="threat" if fb_pct >= 60 else "exploitable",
                    detail="Tracks pre-6 skirmish lethality around river crab and dive timers.",
                ),
                EarlyGamePattern(
                    metric="Neutral Objective Control",
                    value=f"{avg_grubs} Grubs · {avg_drakes} Drakes",
                    benchmark="3.0 Grubs / 2.0 Drakes",
                    signal="threat" if avg_grubs >= 3.5 or avg_drakes >= 2.5 else "exploitable",
                    detail="Average Voidgrubs and Elemental Drakes secured per game.",
                ),
            ]
        )

        if top_path == "Top-to-Bot" and path_pct >= 65:
            game_plan_counters.append(
                f"Ward {target_team.tag}'s topside raptors at 01:25 and mirror Top-to-Bot clear to counter-gank their predictable level-3 Bot dive."
            )
        elif top_path == "Bot-to-Top" and path_pct >= 65:
            game_plan_counters.append(
                f"Shadow topside at 03:15 and contest first Voidgrubs at 06:00 — {target_team.tag} heavily paths Bot-to-Top ({path_pct}%)."
            )
        if ban_priorities:
            must_bans = ", ".join(b.unit for b in ban_priorities[:2])
            game_plan_counters.append(
                f"First-rotation ban targets: {must_bans} to force {target_team.tag} onto lower-comfort secondary picks."
            )
        game_plan_counters.append(
            f"Secure mid-wave priority 20 seconds before objective spawns to punish {target_team.tag}'s late river facechecks."
        )
    else:
        pistol_pct = round((val_pistol_wins / max(1, val_pistol_total)) * 100.0)
        force_pct = round((val_force_wins / max(1, val_force_attempts)) * 100.0)
        eco_pct = round((val_eco_wins / max(1, val_eco_attempts)) * 100.0)
        fb_conv = round((sum(val_fb_conv_rates) / max(1, len(val_fb_conv_rates))) * 100.0)

        avg_sites = {
            site: round((sum(vals) / len(vals)) * 100.0)
            for site, vals in sorted(val_site_totals.items())
        }
        top_site, top_site_pct = max(avg_sites.items(), key=lambda kv: kv[1]) if avg_sites else ("A", 50)
        site_summary = " / ".join(f"{s} {pct}%" for s, pct in avg_sites.items())

        early_patterns.extend(
            [
                EarlyGamePattern(
                    metric="Pistol Round Win Rate",
                    value=f"{pistol_pct}% ({val_pistol_wins}/{val_pistol_total})",
                    benchmark="50% VCT avg",
                    signal="threat" if pistol_pct >= 55 else "exploitable",
                    detail="Controls Round 2 anti-eco economy snowballs on both halves.",
                ),
                EarlyGamePattern(
                    metric="Force-Buy Conversion",
                    value=f"{force_pct}% ({val_force_wins}/{val_force_attempts})",
                    benchmark="34% VCT avg",
                    signal="threat" if force_pct >= 45 else "neutral",
                    detail=f"{target_team.tag} aggressively forces Stinger/Sheriff bursts after pistol losses.",
                ),
                EarlyGamePattern(
                    metric="Attack Site Tendency",
                    value=site_summary or "Balanced",
                    benchmark="Even split",
                    signal="exploitable" if top_site_pct >= 55 else "neutral",
                    detail=f"Heavily leans toward {top_site}-site hits ({top_site_pct}%), enabling anti-exec utility stacking.",
                ),
                EarlyGamePattern(
                    metric="First-Blood Conversion",
                    value=f"{fb_conv}% · Eco {eco_pct}%",
                    benchmark="73% VCT avg",
                    signal="threat" if fb_conv >= 75 else "exploitable",
                    detail="Round win rate after securing opening pick plus thrifty eco upset threat.",
                ),
            ]
        )

        if force_pct >= 45:
            game_plan_counters.append(
                f"Play long-angle anti-force spacing on Round 2 & Round 14 — {target_team.tag} converts {force_pct}% of Stinger/Sheriff force buys."
            )
        if top_site_pct >= 55:
            game_plan_counters.append(
                f"Pre-stack info utility (KAY/O knife / Sova dart) toward {top_site}-Main early — {target_team.tag} attacks {top_site} {top_site_pct}% of rounds."
            )
        if ban_priorities:
            top_agent = ban_priorities[0].unit
            game_plan_counters.append(
                f"Prepare direct utility counters for {target_team.tag}'s signature {top_agent} ({ban_priorities[0].presencePct:.0f}% presence)."
            )

    # 3. Player Tendencies
    player_tendencies: list[PlayerTendency] = []
    for handle, rec in player_records.items():
        g = max(1, rec["games"])
        wr = round((rec["wins"] / g) * 100.0, 1)
        sig_units = [u for u, _ in rec["units"].most_common(3)]
        kda = round((rec["kills"] + rec["assists"]) / max(1, rec["deaths"]), 2)

        if title == "lol":
            avg_p_gd15 = round(sum(rec["gd15"]) / max(1, len(rec["gd15"])), 0)
            note = (
                f"Strong early lane threat ({avg_p_gd15:+.0f}g @15); prioritize counter-pick or jungle cover."
                if avg_p_gd15 >= 250
                else f"Exploitable early lane ({avg_p_gd15:+.0f}g @15); punish wave states before 14 minutes."
            )
            player_tendencies.append(
                PlayerTendency(
                    handle=handle,
                    role=rec["role"],
                    gamesPlayed=g,
                    signatureUnits=sig_units,
                    winRate=wr,
                    primaryMetricLabel="KDA",
                    primaryMetricValue=kda,
                    secondaryMetricLabel="Avg GD@15",
                    secondaryMetricValue=avg_p_gd15,
                    scoutingNote=note,
                )
            )
        else:
            avg_acs = round(sum(rec["acs"]) / max(1, len(rec["acs"])), 1)
            avg_kast = round((sum(rec["kast"]) / max(1, len(rec["kast"]))) * 100.0, 1)
            note = (
                f"Primary entry engine ({avg_acs:.0f} ACS, {rec['fk']} FKs); trade immediately on contact."
                if avg_acs >= 225
                else f"Anchor/support role ({avg_kast:.0f}% KAST); test lurk timings and late-round utility."
            )
            player_tendencies.append(
                PlayerTendency(
                    handle=handle,
                    role=rec["role"],
                    gamesPlayed=g,
                    signatureUnits=sig_units,
                    winRate=wr,
                    primaryMetricLabel="Avg ACS",
                    primaryMetricValue=avg_acs,
                    secondaryMetricLabel="KAST %",
                    secondaryMetricValue=avg_kast,
                    scoutingNote=note,
                )
            )

    player_tendencies.sort(key=lambda p: p.primaryMetricValue, reverse=True)

    map_or_side_splits = [
        {
            "label": label,
            "games": vals["games"],
            "wins": vals["wins"],
            "winRate": round((vals["wins"] / max(1, vals["games"])) * 100.0, 1),
        }
        for label, vals in sorted(side_or_map_records.items())
    ]

    # Threat Rating (0..100)
    threat_raw = 42.0 + overall_wr * 0.38
    if title == "lol" and lol_gd15:
        threat_raw += max(-12.0, min(12.0, (sum(lol_gd15) / len(lol_gd15)) / 220.0))
    if title == "valorant" and val_force_attempts:
        threat_raw += (val_force_wins / val_force_attempts) * 14.0
    threat_rating = max(18, min(96, int(round(threat_raw))))

    top_ban_str = ", ".join(b.unit for b in ban_priorities[:2]) if ban_priorities else "N/A"
    star_player = player_tendencies[0].handle if player_tendencies else "their carry"
    exec_summary = (
        f"{target_team.name} ({target_team.tag}) holds a {overall_wr:.0f}% game win rate across "
        f"{games_analyzed} GRID-tracked {'games' if title == 'lol' else 'maps'} "
        f"({len(matching_series)} series). Primary draft pressure revolves around {top_ban_str} "
        f"and {star_player}. {game_plan_counters[0] if game_plan_counters else ''}"
    ).strip()

    return ScoutingReport(
        teamId=team_id,
        teamName=target_team.name,
        teamTag=target_team.tag,
        title=title,
        seriesAnalyzed=[s.seriesId for s in matching_series],
        gamesAnalyzed=games_analyzed,
        overallWinRate=overall_wr,
        threatRating=threat_rating,
        executiveSummary=exec_summary,
        banPriorities=ban_priorities,
        earlyPatterns=early_patterns,
        playerTendencies=player_tendencies,
        mapOrSideSplits=map_or_side_splits,
        gamePlanCounters=game_plan_counters,
        generatedAt=datetime.now(timezone.utc).isoformat(),
    )


def render_scouting_markdown(report: ScoutingReport) -> str:
    """Render a judge- and coach-ready Markdown scouting brief."""
    title_label = "League of Legends" if report.title == "lol" else "VALORANT"
    lines = [
        f"# StratForge C9 — Automated Scouting Brief: {report.teamName} ({report.teamTag})",
        "",
        f"- **Title:** {title_label}",
        f"- **GRID Series Analyzed:** {', '.join(report.seriesAnalyzed)} ({report.gamesAnalyzed} games/maps)",
        f"- **Win Rate:** {report.overallWinRate:.1f}% · **Threat Rating:** {report.threatRating}/100",
        f"- **Generated:** {report.generatedAt}",
        "",
        "## Executive Summary",
        report.executiveSummary,
        "",
        "## Ban & Draft Priorities",
        "| Unit | Role | Presence | Opponent WR | Priority | Tier | Rationale |",
        "| --- | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for b in report.banPriorities:
        lines.append(
            f"| {b.unit} | {b.role} | {b.presencePct:.0f}% | {b.opponentWinRate:.0f}% | {b.priorityScore:.1f} | **{b.tier}** | {b.rationale} |"
        )

    lines.extend(
        [
            "",
            "## Early-Game Pathing & Economy Patterns" if report.title == "lol" else "## Economy, Pistol & Site Tendencies",
            "| Pattern | Value | Benchmark | Signal | Coaching Detail |",
            "| --- | --- | --- | --- | --- |",
        ]
    )
    for ep in report.earlyPatterns:
        lines.append(
            f"| {ep.metric} | **{ep.value}** | {ep.benchmark} | `{ep.signal}` | {ep.detail} |"
        )

    lines.extend(
        [
            "",
            "## Player Pools & Tendencies",
            "| Player | Role | Signature Pool | WR | Primary | Secondary | Scouting Note |",
            "| --- | --- | --- | ---: | ---: | ---: | --- |",
        ]
    )
    for p in report.playerTendencies:
        pool = ", ".join(p.signatureUnits)
        lines.append(
            f"| **{p.handle}** | {p.role} | {pool} | {p.winRate:.0f}% | "
            f"{p.primaryMetricLabel}: {p.primaryMetricValue} | {p.secondaryMetricLabel}: {p.secondaryMetricValue} | {p.scoutingNote} |"
        )

    lines.extend(["", "## Cloud9 Actionable Game-Plan Adjustments"])
    for idx, item in enumerate(report.gamePlanCounters, start=1):
        lines.append(f"{idx}. {item}")

    lines.append("")
    return "\n".join(lines)
