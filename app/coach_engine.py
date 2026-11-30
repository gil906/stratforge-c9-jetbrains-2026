"""Assistant Coach Tactical Q&A & Post-Match VOD Timestamp Review Card Engine.

Every coaching answer and VOD review card is grounded directly in parsed GRID telemetry
and live draft evaluations — zero unverified hallucinations and zero external API keys required.
"""

from __future__ import annotations

from app.draft_engine import evaluate_draft
from app.grid_parser import format_timestamp
from app.models import (
    CoachAskRequest,
    CoachAskResponse,
    CoachCitation,
    GridSeries,
    VodReviewCard,
)
from app.scouting_engine import generate_scouting_report


def extract_vod_review_cards(
    series: GridSeries,
    focus_team_tag: str = "C9",
) -> list[VodReviewCard]:
    """Extract and rank high-leverage coaching VOD review timestamps from a GRID series."""
    team_tags = {t.id: t.tag for t in series.teams}
    cards: list[VodReviewCard] = []

    for game in series.games:
        for idx, ev in enumerate(game.events):
            delta = float(ev.winProbDelta)
            team_tag = team_tags.get(ev.teamId, ev.teamId)
            unit = ev.champion or ev.agent or "Utility"
            ts = format_timestamp(ev.gameTimeSec)

            if delta <= -6.0:
                severity = "critical"
                drill = (
                    "Review 20s pre-objective vision setup and jungle tracking comms"
                    if series.title == "lol"
                    else "Drill anti-force spacing, crossfire discipline, and late-lurk flank timing"
                )
            elif delta >= 6.0:
                severity = "positive"
                drill = (
                    "Replicate wave-sync + support roam tempo into neutral pit"
                    if series.title == "lol"
                    else "Bookmark execute utility timing as playbook template for upcoming series"
                )
            else:
                severity = "turning-point"
                drill = (
                    "Audit early river priority and level-3 pathing counter-call"
                    if series.title == "lol"
                    else "Check default info utility and opening duel trade angle"
                )

            round_prefix = f"R{ev.roundNumber} · " if ev.roundNumber is not None else ""
            headline = f"{round_prefix}{ev.type.replace('-', ' ').title()} — {ev.actor} ({unit}) @ {ev.location}"

            takeaway = ev.note or (
                f"{team_tag} generated a {delta:+.1f}% win-probability swing at {ts} via {ev.actor} ({unit})."
            )

            cards.append(
                VodReviewCard(
                    id=f"{series.seriesId}-g{game.sequenceNumber}-e{idx}",
                    seriesId=series.seriesId,
                    gameNumber=game.sequenceNumber,
                    mapName=game.mapName,
                    timestampDisplay=ts,
                    gameTimeSec=ev.gameTimeSec,
                    roundNumber=ev.roundNumber,
                    eventType=ev.type,
                    teamTag=team_tag,
                    actor=ev.actor,
                    unit=unit,
                    location=ev.location,
                    winProbDelta=round(delta, 1),
                    severity=severity,
                    headline=headline,
                    coachingTakeaway=takeaway,
                    drillFocus=drill,
                )
            )

    # Sort critical coaching review moments first, then largest absolute win-prob impact
    severity_rank = {"critical": 0, "turning-point": 1, "positive": 2}
    cards.sort(key=lambda c: (severity_rank[c.severity], -abs(c.winProbDelta), c.gameNumber, c.gameTimeSec))
    return cards


def answer_coach_question(
    req: CoachAskRequest,
    series_list: list[GridSeries],
) -> CoachAskResponse:
    """Answer a coach's tactical question with direct GRID telemetry citations and draft context."""
    q_lower = req.question.lower()
    relevant_series = [s for s in series_list if s.title == req.title]
    if req.seriesId:
        filtered = [s for s in relevant_series if s.seriesId == req.seriesId]
        if filtered:
            relevant_series = filtered

    # Determine opponent team ID from explicit param or question keywords
    opponent_id = req.opponentTeamId
    if not opponent_id:
        for s in relevant_series:
            for t in s.teams:
                if t.tag.lower() != "c9" and (
                    t.name.lower() in q_lower or t.tag.lower() in q_lower
                ):
                    opponent_id = t.id
                    break
            if opponent_id:
                break
    if not opponent_id and relevant_series:
        for t in relevant_series[0].teams:
            if t.tag.lower() != "c9":
                opponent_id = t.id
                break

    scouting = None
    if opponent_id:
        try:
            scouting = generate_scouting_report(opponent_id, series_list)
        except Exception:
            scouting = None

    draft_eval = None
    if req.draftContext:
        draft_eval = evaluate_draft(req.draftContext, series_list)

    citations: list[CoachCitation] = []
    takeaways: list[str] = []
    actions: list[str] = []
    answer_sections: list[str] = []

    # Collect top matching VOD events for citations (fall back to all opponent series if seriesId is a different matchup)
    all_vod_cards: list[VodReviewCard] = []
    for s in relevant_series:
        if opponent_id and not any(t.id == opponent_id for t in s.teams):
            continue
        all_vod_cards.extend(extract_vod_review_cards(s))
    if not all_vod_cards and opponent_id:
        for s in series_list:
            if s.title == req.title and any(t.id == opponent_id for t in s.teams):
                all_vod_cards.extend(extract_vod_review_cards(s))

    # Intent routing: Draft/Counter, Ban, Pathing/Early, Economy/Pistol/Site, VOD/Review, Player
    wants_draft = any(k in q_lower for k in ["draft", "pick", "counter", "synergy", "comp", "win prob", "last pick"])
    wants_ban = any(k in q_lower for k in ["ban", "deny", "priority", "first rotation"])
    wants_early = any(k in q_lower for k in ["path", "jungle", "early", "grub", "dragon", "herald", "first blood", "level 3", "lv3"])
    wants_econ = any(k in q_lower for k in ["econ", "eco", "pistol", "force", "buy", "site", "attack", "lurk", "bonus"])
    wants_vod = any(k in q_lower for k in ["vod", "mistake", "loss", "lost", "swing", "review", "timestamp", "why did"])

    if draft_eval and (wants_draft or wants_ban):
        top_rec = draft_eval.recommendations[0] if draft_eval.recommendations else None
        answer_sections.append(
            f"Live Draft Assessment ({draft_eval.mapName}): Cloud9 currently projects at "
            f"**{draft_eval.blueWinProb:.1f}% win probability** ({draft_eval.deltaFromBaseline:+.1f}% vs baseline, "
            f"{draft_eval.blueArchetype} vs {draft_eval.redArchetype})."
        )
        if top_rec:
            answer_sections.append(
                f"Top recommended {top_rec.actionType}: **{top_rec.unit} ({top_rec.role})** → "
                f"shifts win probability by **{top_rec.winProbDelta:+.1f}%** to **{top_rec.projectedWinProb:.1f}%**. "
                f"Reason: {top_rec.rationale}."
            )
            takeaways.append(f"Lock/prioritize {top_rec.unit} ({top_rec.winProbDelta:+.1f}% win-prob delta).")
            actions.append(f"Execute {top_rec.actionType.upper()} on {top_rec.unit} ({top_rec.role}) in the next phase.")
        if draft_eval.counters:
            strongest_counter = max(draft_eval.counters, key=lambda c: abs(c.delta))
            takeaways.append(
                f"Key matchup edge: {strongest_counter.ourUnit} vs {strongest_counter.enemyUnit} ({strongest_counter.delta:+.1f} pts)."
            )

    if scouting:
        if wants_ban or (not wants_draft and not wants_early and not wants_econ and not wants_vod):
            top_bans = scouting.banPriorities[:3]
            ban_summary = ", ".join(f"{b.unit} ({b.tier}, {b.presencePct:.0f}% presence)" for b in top_bans)
            answer_sections.append(
                f"Scouting Ban Priority vs **{scouting.teamName} ({scouting.teamTag})**: {ban_summary}."
            )
            for b in top_bans[:2]:
                takeaways.append(f"{b.tier}: {b.unit} ({b.role}) — {b.rationale}")
                actions.append(f"Deny {b.unit} in Phase 1 or prepare its direct counter from the Draft Workbench.")

        if wants_early and req.title == "lol":
            for ep in scouting.earlyPatterns[:3]:
                takeaways.append(f"{ep.metric}: {ep.value} — {ep.detail}")
            answer_sections.append(
                f"Early-Game Pathing vs **{scouting.teamName}**: "
                + " ".join(f"{ep.metric} is {ep.value} ({ep.detail})" for ep in scouting.earlyPatterns[:2])
            )

        if wants_econ and req.title == "valorant":
            for ep in scouting.earlyPatterns[:3]:
                takeaways.append(f"{ep.metric}: {ep.value} — {ep.detail}")
            answer_sections.append(
                f"Economy & Site Tendencies vs **{scouting.teamName}**: "
                + " ".join(f"{ep.metric}: {ep.value} ({ep.detail})" for ep in scouting.earlyPatterns[:2])
            )

        # Check if user asked about a specific player handle
        mentioned_players = [
            p for p in scouting.playerTendencies if p.handle.lower() in q_lower
        ]
        if mentioned_players:
            p = mentioned_players[0]
            answer_sections.append(
                f"Player Focus — **{p.handle} ({p.role})**: Signature pool {', '.join(p.signatureUnits)} "
                f"({p.winRate:.0f}% WR, {p.primaryMetricLabel} {p.primaryMetricValue}, "
                f"{p.secondaryMetricLabel} {p.secondaryMetricValue}). {p.scoutingNote}"
            )
            takeaways.append(f"Target {p.handle}'s signature pool ({', '.join(p.signatureUnits[:2])}).")

        if not answer_sections:
            answer_sections.append(scouting.executiveSummary)

        for gp in scouting.gamePlanCounters[:2]:
            if gp not in actions:
                actions.append(gp)

    # Cite matching VOD timestamps (prioritize critical swings when asked about VODs/mistakes)
    if wants_vod:
        picked_cards = [c for c in all_vod_cards if c.severity == "critical"][:3] or all_vod_cards[:3]
        if picked_cards:
            answer_sections.append(
                "Highest-Leverage VOD Timestamps to Review: "
                + "; ".join(
                    f"Game {c.gameNumber} ({c.mapName}) @ {c.timestampDisplay}: {c.headline} ({c.winProbDelta:+.1f}%)"
                    for c in picked_cards
                )
                + "."
            )
            for c in picked_cards:
                takeaways.append(f"[{c.timestampDisplay} · G{c.gameNumber}] {c.coachingTakeaway}")
                actions.append(c.drillFocus)
    else:
        picked_cards = all_vod_cards[:3]

    for c in picked_cards[:3]:
        citations.append(
            CoachCitation(
                seriesId=c.seriesId,
                gameNumber=c.gameNumber,
                mapName=c.mapName,
                timestamp=c.timestampDisplay,
                evidence=f"{c.headline} ({c.winProbDelta:+.1f}%): {c.coachingTakeaway}",
            )
        )

    if not answer_sections:
        answer_sections.append(
            "Loaded GRID telemetry is ready. Select an opponent series or lock draft picks to get cited coaching breakdowns."
        )

    # Deduplicate cleanly preserving order
    takeaways = list(dict.fromkeys(takeaways))[:4]
    actions = list(dict.fromkeys(actions))[:4]
    confidence = round(min(95.0, 74.0 + len(citations) * 5.0 + (6.0 if draft_eval else 0.0)), 1)

    return CoachAskResponse(
        answer="\n\n".join(answer_sections),
        keyTakeaways=takeaways,
        recommendedActions=actions,
        citations=citations,
        confidence=confidence,
        mode="telemetry-grounded-deterministic",
    )
