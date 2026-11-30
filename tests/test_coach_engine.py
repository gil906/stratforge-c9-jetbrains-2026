"""Tests for Assistant Coach Tactical Q&A and Post-Match VOD Timestamp Review Cards."""

from __future__ import annotations

from app.coach_engine import answer_coach_question, extract_vod_review_cards
from app.models import CoachAskRequest, DraftEvaluationRequest, DraftSlot
from app.sample_data import store


def test_vod_review_cards_sorted_with_critical_first() -> None:
    series = store.get_series("grid-lol-2026-lcs-c9-tl-01")
    assert series is not None
    cards = extract_vod_review_cards(series)
    assert len(cards) >= 8
    assert cards[0].severity == "critical"
    assert cards[0].winProbDelta <= -6.0
    assert ":" in cards[0].timestampDisplay


def test_coach_qa_grounds_answer_in_grid_telemetry_and_draft() -> None:
    req = CoachAskRequest(
        question="What are Team Liquid's early jungle pathing habits, top bans, and best counter-pick right now?",
        title="lol",
        opponentTeamId="tl-lol",
        draftContext=DraftEvaluationRequest(
            title="lol",
            opponentTeamId="tl-lol",
            blueBans=["Ziggs", "Maokai"],
            bluePicks=[DraftSlot(unit="Rumble", role="Top"), DraftSlot(unit="Ashe", role="Bot")],
            redPicks=[DraftSlot(unit="Sejuani", role="Jungle"), DraftSlot(unit="Tristana", role="Mid")],
        ),
    )
    res = answer_coach_question(req, store.list_series())
    assert "Team Liquid" in res.answer
    assert "win probability" in res.answer.lower()
    assert len(res.citations) >= 1
    assert len(res.keyTakeaways) >= 1
    assert len(res.recommendedActions) >= 1
    assert res.confidence >= 75.0


def test_coach_qa_valorant_economy_and_vod_review() -> None:
    req = CoachAskRequest(
        question="Why did we drop rounds to Sentinels force buys and which VOD timestamps should we review?",
        title="valorant",
        opponentTeamId="sen-val",
    )
    res = answer_coach_question(req, store.list_series())
    assert "Sentinels" in res.answer
    assert "VOD" in res.answer or "Timestamp" in res.answer or "Review" in res.answer
    assert len(res.citations) >= 1
    assert all(c.seriesId == "grid-val-2026-vct-c9-sen-01" for c in res.citations)


def test_coach_qa_falls_back_to_opponent_series_when_series_id_mismatches() -> None:
    req = CoachAskRequest(
        question="How do we punish Sentinels' force-buy economy?",
        title="valorant",
        opponentTeamId="sen-val",
        seriesId="grid-val-2026-vct-c9-100t-02",
    )
    res = answer_coach_question(req, store.list_series())
    assert len(res.citations) >= 1
    assert all(c.seriesId == "grid-val-2026-vct-c9-sen-01" for c in res.citations)

