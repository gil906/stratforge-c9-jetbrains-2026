"""Tests for the Live Draft Simulator & Counter-Pick Win-Probability Engine."""

from __future__ import annotations

from app.draft_engine import evaluate_draft, get_draft_catalog
from app.models import DraftEvaluationRequest, DraftSlot
from app.sample_data import store


def test_lol_draft_synergy_and_counter_raise_win_prob() -> None:
    series = store.list_series()

    baseline = evaluate_draft(
        DraftEvaluationRequest(
            title="lol",
            opponentTeamId="tl-lol",
            bluePicks=[DraftSlot(unit="Orianna", role="Mid")],
            redPicks=[DraftSlot(unit="Tristana", role="Mid"), DraftSlot(unit="Sejuani", role="Jungle")],
        ),
        series,
    )

    with_synergy_and_counter = evaluate_draft(
        DraftEvaluationRequest(
            title="lol",
            opponentTeamId="tl-lol",
            blueBans=["Maokai", "Varus"],
            bluePicks=[
                DraftSlot(unit="Orianna", role="Mid"),
                DraftSlot(unit="Xin Zhao", role="Jungle"),
                DraftSlot(unit="Rell", role="Support"),
                DraftSlot(unit="Rumble", role="Top"),
                DraftSlot(unit="Ashe", role="Bot"),
            ],
            redPicks=[
                DraftSlot(unit="Tristana", role="Mid"),
                DraftSlot(unit="Sejuani", role="Jungle"),
                DraftSlot(unit="K'Sante", role="Top"),
                DraftSlot(unit="Varus", role="Bot"),
                DraftSlot(unit="Leona", role="Support"),
            ],
        ),
        series,
    )

    assert 5.0 <= baseline.blueWinProb <= 95.0
    assert 5.0 <= with_synergy_and_counter.blueWinProb <= 95.0
    assert with_synergy_and_counter.blueWinProb > baseline.blueWinProb
    assert round(with_synergy_and_counter.blueWinProb + with_synergy_and_counter.redWinProb, 1) == 100.0
    assert len(with_synergy_and_counter.synergies) >= 2
    assert len(with_synergy_and_counter.counters) >= 2
    assert with_synergy_and_counter.missingRolesBlue == []


def test_lol_recommendations_exclude_banned_and_picked_units() -> None:
    series = store.list_series()
    res = evaluate_draft(
        DraftEvaluationRequest(
            title="lol",
            opponentTeamId="tl-lol",
            blueBans=["Ziggs", "Maokai", "Varus"],
            redBans=["Vi", "Orianna"],
            bluePicks=[DraftSlot(unit="Rumble", role="Top"), DraftSlot(unit="Xin Zhao", role="Jungle")],
            redPicks=[DraftSlot(unit="Sejuani", role="Jungle"), DraftSlot(unit="Tristana", role="Mid")],
        ),
        series,
    )
    unavailable = {"Ziggs", "Maokai", "Varus", "Vi", "Orianna", "Rumble", "Xin Zhao", "Sejuani", "Tristana"}
    assert len(res.recommendations) > 0
    for rec in res.recommendations:
        assert rec.unit not in unavailable
        assert 5.0 <= rec.projectedWinProb <= 95.0


def test_valorant_map_affinity_and_breach_neon_synergy() -> None:
    series = store.list_series()
    res = evaluate_draft(
        DraftEvaluationRequest(
            title="valorant",
            mapName="Haven",
            opponentTeamId="sen-val",
            bluePicks=[
                DraftSlot(unit="Neon", role="Duelist"),
                DraftSlot(unit="Breach", role="Initiator"),
                DraftSlot(unit="Sova", role="Initiator"),
                DraftSlot(unit="Omen", role="Controller"),
                DraftSlot(unit="Cypher", role="Sentinel"),
            ],
            redPicks=[
                DraftSlot(unit="Jett", role="Duelist"),
                DraftSlot(unit="Omen", role="Controller"),
                DraftSlot(unit="Cypher", role="Sentinel"),
            ],
        ),
        series,
    )
    assert res.mapName == "Haven"
    assert any(s.unitA == "Neon" and s.unitB == "Breach" for s in res.synergies)
    assert any(c.ourUnit == "Sova" and c.enemyUnit == "Cypher" for c in res.counters)
    assert res.blueWinProb > 55.0


def test_catalog_exposes_presets_for_both_titles() -> None:
    lol_cat = get_draft_catalog("lol")
    val_cat = get_draft_catalog("valorant")
    assert len(lol_cat["units"]) >= 25
    assert len(val_cat["units"]) >= 12
    assert lol_cat["preset"]["opponentTeamId"] == "tl-lol"
    assert val_cat["preset"]["mapName"] == "Haven"
