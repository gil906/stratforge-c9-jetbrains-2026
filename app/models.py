"""Canonical Pydantic v2 domain models for GRID telemetry, live drafts, scouting briefs, and coach Q&A."""

from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, ConfigDict

GameTitle = Literal["lol", "valorant"]


class GridPlayer(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    handle: str
    role: str


class GridTeam(BaseModel):
    model_config = ConfigDict(extra="allow")

    id: str
    name: str
    tag: str
    region: str = "NA"
    players: list[GridPlayer] = Field(default_factory=list)


class GridDraftAction(BaseModel):
    model_config = ConfigDict(extra="allow")

    sequenceNumber: int = Field(ge=1)
    type: Literal["ban", "pick"]
    teamId: str
    draftable: str
    role: str = ""


class GridEvent(BaseModel):
    model_config = ConfigDict(extra="allow")

    gameTimeSec: int = Field(ge=0)
    type: str
    teamId: str
    actor: str
    champion: str | None = None
    agent: str | None = None
    target: str | None = None
    location: str = "Map"
    roundNumber: int | None = None
    winProbDelta: float = 0.0
    note: str = ""


class GridGame(BaseModel):
    model_config = ConfigDict(extra="allow")

    gameId: str
    sequenceNumber: int = Field(ge=1)
    mapName: str
    durationSeconds: int = Field(gt=0)
    winnerTeamId: str
    blueSideTeamId: str | None = None
    redSideTeamId: str | None = None
    attackStartTeamId: str | None = None
    defenseStartTeamId: str | None = None
    score: dict[str, int] | None = None
    draftActions: list[GridDraftAction] = Field(default_factory=list)
    teamStats: dict[str, dict[str, Any]] = Field(default_factory=dict)
    playerStats: list[dict[str, Any]] = Field(default_factory=list)
    events: list[GridEvent] = Field(default_factory=list)


class GridSeries(BaseModel):
    model_config = ConfigDict(extra="allow")

    schemaVersion: str = "grid-series-state/2.1"
    seriesId: str
    title: GameTitle
    tournament: str
    patch: str = "latest"
    format: str = "Bo3"
    startedAt: str
    teams: list[GridTeam]
    games: list[GridGame]


class SeriesSummary(BaseModel):
    seriesId: str
    title: GameTitle
    tournament: str
    patch: str
    format: str
    startedAt: str
    teams: list[dict[str, str]]
    gameCount: int
    eventCount: int
    draftActionCount: int
    scoreline: str
    source: Literal["preloaded", "uploaded"] = "preloaded"


class GridSchemaDiagnostics(BaseModel):
    seriesId: str
    schemaVersion: str
    title: GameTitle
    valid: bool
    gameCount: int
    totalDraftActions: int
    totalEvents: int
    totalPlayerRows: int
    teams: list[str]
    warnings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Draft Simulator & Win-Probability Engine Models
# ---------------------------------------------------------------------------

class DraftSlot(BaseModel):
    unit: str
    role: str = ""


class DraftEvaluationRequest(BaseModel):
    title: GameTitle = "lol"
    mapName: str | None = None
    blueTeamName: str = "Cloud9"
    redTeamName: str = "Team Liquid"
    opponentTeamId: str | None = None
    blueSideFocus: bool = True
    blueBans: list[str] = Field(default_factory=list)
    redBans: list[str] = Field(default_factory=list)
    bluePicks: list[DraftSlot] = Field(default_factory=list)
    redPicks: list[DraftSlot] = Field(default_factory=list)


class WinProbFactor(BaseModel):
    factor: str
    label: str
    delta: float
    explanation: str


class SynergyLink(BaseModel):
    unitA: str
    unitB: str
    team: Literal["blue", "red"]
    bonus: float
    reason: str


class CounterMatchup(BaseModel):
    ourUnit: str
    enemyUnit: str
    delta: float
    reason: str


class DraftRecommendation(BaseModel):
    unit: str
    role: str
    actionType: Literal["pick", "ban"]
    projectedWinProb: float
    winProbDelta: float
    synergyScore: float
    counterScore: float
    comfortDenialScore: float
    archetype: str
    rationale: str


class DraftEvaluationResponse(BaseModel):
    title: GameTitle
    mapName: str
    blueWinProb: float
    redWinProb: float
    deltaFromBaseline: float
    confidence: float
    blueArchetype: str
    redArchetype: str
    missingRolesBlue: list[str]
    missingRolesRed: list[str]
    deltaBreakdown: list[WinProbFactor]
    synergies: list[SynergyLink]
    counters: list[CounterMatchup]
    recommendations: list[DraftRecommendation]
    nextPhaseHint: str


# ---------------------------------------------------------------------------
# Automated Scouting Report Models
# ---------------------------------------------------------------------------

class BanPriorityItem(BaseModel):
    unit: str
    role: str
    presencePct: float
    opponentWinRate: float
    priorityScore: float
    tier: Literal["Must-Ban", "High Priority", "Situational"]
    rationale: str


class PlayerTendency(BaseModel):
    handle: str
    role: str
    gamesPlayed: int
    signatureUnits: list[str]
    winRate: float
    primaryMetricLabel: str
    primaryMetricValue: float
    secondaryMetricLabel: str
    secondaryMetricValue: float
    scoutingNote: str


class EarlyGamePattern(BaseModel):
    metric: str
    value: str
    benchmark: str
    signal: Literal["threat", "exploitable", "neutral"]
    detail: str


class ScoutingReport(BaseModel):
    teamId: str
    teamName: str
    teamTag: str
    title: GameTitle
    seriesAnalyzed: list[str]
    gamesAnalyzed: int
    overallWinRate: float
    threatRating: int = Field(ge=0, le=100)
    executiveSummary: str
    banPriorities: list[BanPriorityItem]
    earlyPatterns: list[EarlyGamePattern]
    playerTendencies: list[PlayerTendency]
    mapOrSideSplits: list[dict[str, Any]]
    gamePlanCounters: list[str]
    generatedAt: str


# ---------------------------------------------------------------------------
# Assistant Coach Q&A & VOD Review Models
# ---------------------------------------------------------------------------

class CoachCitation(BaseModel):
    seriesId: str
    gameNumber: int
    mapName: str
    timestamp: str
    evidence: str


class CoachAskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    title: GameTitle = "lol"
    opponentTeamId: str | None = None
    seriesId: str | None = None
    draftContext: DraftEvaluationRequest | None = None


class CoachAskResponse(BaseModel):
    answer: str
    keyTakeaways: list[str]
    recommendedActions: list[str]
    citations: list[CoachCitation]
    confidence: float
    mode: Literal["telemetry-grounded-deterministic", "hybrid-llm"] = "telemetry-grounded-deterministic"


class VodReviewCard(BaseModel):
    id: str
    seriesId: str
    gameNumber: int
    mapName: str
    timestampDisplay: str
    gameTimeSec: int
    roundNumber: int | None = None
    eventType: str
    teamTag: str
    actor: str
    unit: str
    location: str
    winProbDelta: float
    severity: Literal["critical", "turning-point", "positive"]
    headline: str
    coachingTakeaway: str
    drillFocus: str
