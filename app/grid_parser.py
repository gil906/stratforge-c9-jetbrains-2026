"""GRID Esports Data telemetry parser, normalizer, and strict schema validator.

Supports both canonical GRID Series State + chronological Event payloads (LoL & VALORANT)
and wrapped GRID File Download envelopes (`{"seriesState": {...}}` or `{"data": {"seriesState": {...}}}`).
"""

from __future__ import annotations

import json
from typing import Any
from pydantic import ValidationError

from app.models import (
    GameTitle,
    GridSchemaDiagnostics,
    GridSeries,
    SeriesSummary,
)


class GridValidationError(ValueError):
    """Raised when uploaded or loaded GRID telemetry fails structural validation."""

    def __init__(self, message: str, details: list[str] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or []


def format_timestamp(seconds: int) -> str:
    """Format match elapsed seconds as MM:SS."""
    secs = max(0, int(seconds))
    minutes, rem = divmod(secs, 60)
    return f"{minutes:02d}:{rem:02d}"


def _unwrap_grid_envelope(raw: dict[str, Any]) -> dict[str, Any]:
    """Unwrap standard GRID API / File Download envelopes when present."""
    if "seriesState" in raw and isinstance(raw["seriesState"], dict):
        return raw["seriesState"]
    if "data" in raw and isinstance(raw["data"], dict):
        inner = raw["data"]
        if "seriesState" in inner and isinstance(inner["seriesState"], dict):
            return inner["seriesState"]
    return raw


def _normalize_title(raw_title: Any) -> GameTitle:
    """Normalize GRID game title aliases into canonical 'lol' or 'valorant'."""
    if not isinstance(raw_title, str):
        raise GridValidationError(
            "Missing or non-string 'title' field.",
            ["Expected 'lol' (League of Legends) or 'valorant' (VALORANT)."],
        )
    token = raw_title.strip().lower().replace("-", "").replace("_", "").replace(" ", "")
    if token in {"lol", "leagueoflegends", "league"}:
        return "lol"
    if token in {"valorant", "val"}:
        return "valorant"
    raise GridValidationError(
        f"Unsupported esports title '{raw_title}'.",
        ["StratForge C9 supports GRID telemetry for 'lol' and 'valorant'."],
    )


def parse_grid_series(payload: dict[str, Any] | str | bytes) -> GridSeries:
    """Parse and validate a GRID-format telemetry JSON payload into a GridSeries model."""
    if isinstance(payload, (str, bytes)):
        try:
            raw_obj = json.loads(payload)
        except json.JSONDecodeError as exc:
            raise GridValidationError(
                "Malformed JSON payload.",
                [f"Line {exc.lineno}, column {exc.colno}: {exc.msg}"],
            ) from exc
    elif isinstance(payload, dict):
        raw_obj = payload
    else:
        raise GridValidationError("GRID telemetry payload must be a JSON object.")

    if not isinstance(raw_obj, dict):
        raise GridValidationError("Top-level GRID JSON must be an object.")

    unwrapped = dict(_unwrap_grid_envelope(raw_obj))
    if "title" not in unwrapped and "game" in unwrapped:
        unwrapped["title"] = unwrapped["game"]

    unwrapped["title"] = _normalize_title(unwrapped.get("title"))

    try:
        series = GridSeries.model_validate(unwrapped)
    except ValidationError as exc:
        field_errors = [
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
            for err in exc.errors()
        ]
        raise GridValidationError(
            "GRID telemetry payload failed schema validation.",
            field_errors,
        ) from exc

    if len(series.teams) < 2:
        raise GridValidationError(
            "GRID series must define at least 2 competing teams.",
            [f"Found {len(series.teams)} team entries."],
        )
    if len(series.games) < 1:
        raise GridValidationError(
            "GRID series must contain at least 1 game/map entry.",
            ["'games' array is empty."],
        )

    team_ids = {t.id for t in series.teams}
    for game in series.games:
        if game.winnerTeamId not in team_ids:
            raise GridValidationError(
                f"Game {game.sequenceNumber} references unknown winnerTeamId '{game.winnerTeamId}'.",
                [f"Valid team IDs: {sorted(team_ids)}"],
            )

    return series


def inspect_grid_series(series: GridSeries) -> GridSchemaDiagnostics:
    """Produce schema diagnostics for the Inspector Drawer and validation API."""
    warnings: list[str] = []
    total_drafts = sum(len(g.draftActions) for g in series.games)
    total_events = sum(len(g.events) for g in series.games)
    total_players = sum(len(g.playerStats) for g in series.games)

    if total_drafts == 0:
        warnings.append("No draftActions recorded; draft tendency analysis will rely on playerStats.")
    if total_events == 0:
        warnings.append("No chronological events found; VOD review cards cannot be synthesized.")
    for game in series.games:
        if len(game.playerStats) < 10:
            warnings.append(
                f"Game {game.sequenceNumber} ({game.mapName}) has {len(game.playerStats)} playerStats rows (expected 10)."
            )

    return GridSchemaDiagnostics(
        seriesId=series.seriesId,
        schemaVersion=series.schemaVersion,
        title=series.title,
        valid=True,
        gameCount=len(series.games),
        totalDraftActions=total_drafts,
        totalEvents=total_events,
        totalPlayerRows=total_players,
        teams=[f"{t.name} ({t.tag})" for t in series.teams],
        warnings=warnings,
    )


def summarize_series(series: GridSeries, source: str = "preloaded") -> SeriesSummary:
    """Build a compact executive summary card for a GRID series."""
    wins: dict[str, int] = {t.id: 0 for t in series.teams}
    for game in series.games:
        if game.winnerTeamId in wins:
            wins[game.winnerTeamId] += 1

    t1, t2 = series.teams[0], series.teams[1]
    scoreline = f"{t1.tag} {wins[t1.id]}–{wins[t2.id]} {t2.tag}"

    return SeriesSummary(
        seriesId=series.seriesId,
        title=series.title,
        tournament=series.tournament,
        patch=series.patch,
        format=series.format,
        startedAt=series.startedAt,
        teams=[{"id": t.id, "name": t.name, "tag": t.tag} for t in series.teams],
        gameCount=len(series.games),
        eventCount=sum(len(g.events) for g in series.games),
        draftActionCount=sum(len(g.draftActions) for g in series.games),
        scoreline=scoreline,
        source="uploaded" if source == "uploaded" else "preloaded",
    )
