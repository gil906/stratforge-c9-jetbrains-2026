"""Tests for GRID-format telemetry parsing, envelope unwrapping, and strict validation."""

from __future__ import annotations

import json
from pathlib import Path
import pytest

from app.grid_parser import (
    GridValidationError,
    format_timestamp,
    inspect_grid_series,
    parse_grid_series,
    summarize_series,
)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def test_parse_all_preloaded_grid_datasets() -> None:
    files = sorted(DATA_DIR.glob("*.json"))
    assert len(files) >= 4
    for path in files:
        series = parse_grid_series(path.read_text(encoding="utf-8"))
        diag = inspect_grid_series(series)
        assert diag.valid is True
        assert diag.gameCount >= 2
        assert diag.totalEvents >= 1
        assert diag.totalPlayerRows >= 20
        summary = summarize_series(series)
        assert summary.seriesId == series.seriesId
        assert "–" in summary.scoreline


def test_parse_wrapped_grid_envelope_and_title_aliases() -> None:
    sample = json.loads((DATA_DIR / "lol_c9_vs_tl_lcs_bo3.json").read_text(encoding="utf-8"))
    sample["title"] = "League of Legends"
    wrapped = {"data": {"seriesState": sample}}
    series = parse_grid_series(wrapped)
    assert series.title == "lol"
    assert series.seriesId == "grid-lol-2026-lcs-c9-tl-01"


def test_reject_unsupported_title() -> None:
    sample = json.loads((DATA_DIR / "lol_c9_vs_tl_lcs_bo3.json").read_text(encoding="utf-8"))
    sample["title"] = "dota2"
    with pytest.raises(GridValidationError) as exc:
        parse_grid_series(sample)
    assert "Unsupported esports title" in exc.value.message


def test_reject_malformed_json_and_unknown_winner() -> None:
    with pytest.raises(GridValidationError) as bad_json:
        parse_grid_series("{invalid json")
    assert "Malformed JSON" in bad_json.value.message

    sample = json.loads((DATA_DIR / "val_c9_vs_sen_vct_bo3.json").read_text(encoding="utf-8"))
    sample["games"][0]["winnerTeamId"] = "nonexistent-team"
    with pytest.raises(GridValidationError) as bad_winner:
        parse_grid_series(sample)
    assert "unknown winnerTeamId" in bad_winner.value.message


def test_format_timestamp_bounds() -> None:
    assert format_timestamp(0) == "00:00"
    assert format_timestamp(232) == "03:52"
    assert format_timestamp(-10) == "00:00"
