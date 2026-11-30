"""Telemetry dataset loader and in-memory registry for preloaded & uploaded GRID series."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.grid_parser import parse_grid_series
from app.models import GameTitle, GridSeries

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TelemetryStore:
    """Thread-safe-enough in-process registry holding preloaded + user-uploaded GRID series."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self._data_dir = data_dir or DATA_DIR
        self._series: dict[str, GridSeries] = {}
        self._sources: dict[str, str] = {}
        self.reload_preloaded()

    def reload_preloaded(self) -> None:
        self._series.clear()
        self._sources.clear()
        if not self._data_dir.exists():
            return
        for path in sorted(self._data_dir.glob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8"))
            series = parse_grid_series(raw)
            self._series[series.seriesId] = series
            self._sources[series.seriesId] = "preloaded"

    def add_uploaded(self, payload: dict[str, Any] | str | bytes) -> GridSeries:
        series = parse_grid_series(payload)
        self._series[series.seriesId] = series
        self._sources[series.seriesId] = "uploaded"
        return series

    def list_series(self, title: GameTitle | None = None) -> list[GridSeries]:
        items = list(self._series.values())
        if title:
            items = [s for s in items if s.title == title]
        return items

    def get_series(self, series_id: str) -> GridSeries | None:
        return self._series.get(series_id)

    def get_source(self, series_id: str) -> str:
        return self._sources.get(series_id, "preloaded")


store = TelemetryStore()
