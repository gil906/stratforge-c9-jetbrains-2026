"""Tests for the Automated Scouting Report Generator and Markdown/JSON brief exports."""

from __future__ import annotations

import pytest

from app.sample_data import store
from app.scouting_engine import (
    TeamNotFoundError,
    generate_scouting_report,
    list_scouting_teams,
    render_scouting_markdown,
)


def test_lol_scouting_report_for_team_liquid() -> None:
    report = generate_scouting_report("tl-lol", store.list_series())
    assert report.teamName == "Team Liquid"
    assert report.teamTag == "TL"
    assert report.title == "lol"
    assert report.gamesAnalyzed == 3
    assert 0 <= report.threatRating <= 100
    assert len(report.banPriorities) >= 4
    assert len(report.earlyPatterns) == 4
    assert any("Top-to-Bot" in ep.value for ep in report.earlyPatterns)
    assert len(report.playerTendencies) == 5
    assert len(report.gamePlanCounters) >= 2

    md = render_scouting_markdown(report)
    assert "# StratForge C9 — Automated Scouting Brief: Team Liquid (TL)" in md
    assert "## Ban & Draft Priorities" in md
    assert "Top-to-Bot" in md


def test_valorant_scouting_report_for_sentinels() -> None:
    report = generate_scouting_report("sen-val", store.list_series())
    assert report.teamName == "Sentinels"
    assert report.title == "valorant"
    assert report.gamesAnalyzed == 3
    assert any("Force-Buy" in ep.metric for ep in report.earlyPatterns)
    assert any("Attack Site" in ep.metric for ep in report.earlyPatterns)
    assert len(report.mapOrSideSplits) == 3

    md = render_scouting_markdown(report)
    assert "Sentinels (SEN)" in md
    assert "Economy, Pistol & Site Tendencies" in md


def test_list_teams_and_unknown_team_raises() -> None:
    lol_teams = list_scouting_teams(store.list_series(), title="lol")
    assert any(t["id"] == "tl-lol" for t in lol_teams)
    assert any(t["id"] == "fly-lol" for t in lol_teams)

    with pytest.raises(TeamNotFoundError):
        generate_scouting_report("unknown-team-xyz", store.list_series())
