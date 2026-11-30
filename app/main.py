"""StratForge C9 — FastAPI application serving GRID telemetry analytics, downloads, and SPA."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from fastapi import Body, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles

from app import __version__
from app.coach_engine import answer_coach_question, extract_vod_review_cards
from app.draft_engine import evaluate_draft, get_draft_catalog
from app.grid_parser import GridValidationError, inspect_grid_series, summarize_series
from app.models import (
    CoachAskRequest,
    DraftEvaluationRequest,
    GameTitle,
)
from app.sample_data import store
from app.scouting_engine import (
    TeamNotFoundError,
    generate_scouting_report,
    list_scouting_teams,
    render_scouting_markdown,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
DOWNLOADS_DIR = PROJECT_ROOT / "downloads"
DOCS_IMAGES_DIR = PROJECT_ROOT / "docs" / "images"

app = FastAPI(
    title="StratForge C9 API",
    description="AI-Powered Assistant Coach, Live Draft Win-Probability Simulator, and Automated GRID Scouting Engine.",
    version=__version__,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, Any]:
    all_series = store.list_series()
    return {
        "status": "ok",
        "service": "stratforge-c9",
        "version": __version__,
        "loadedSeries": len(all_series),
        "titles": sorted({s.title for s in all_series}),
        "frontendBuilt": (FRONTEND_DIST / "index.html").exists(),
    }


# ---------------------------------------------------------------------------
# GRID Telemetry Series Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/series")
def api_list_series(title: GameTitle | None = Query(default=None)) -> dict[str, Any]:
    series_list = store.list_series(title=title)
    summaries = [summarize_series(s, source=store.get_source(s.seriesId)).model_dump() for s in series_list]
    teams = list_scouting_teams(store.list_series(), title=title)
    return {
        "series": summaries,
        "teams": teams,
        "count": len(summaries),
    }


@app.get("/api/series/{series_id}")
def api_get_series(series_id: str) -> dict[str, Any]:
    series = store.get_series(series_id)
    if not series:
        raise HTTPException(status_code=404, detail=f"GRID series '{series_id}' not found.")
    return {
        "summary": summarize_series(series, source=store.get_source(series_id)).model_dump(),
        "diagnostics": inspect_grid_series(series).model_dump(),
        "series": series.model_dump(),
    }


@app.post("/api/series/upload")
async def api_upload_series(
    payload: dict[str, Any] | None = Body(default=None),
) -> dict[str, Any]:
    if payload is None:
        raise HTTPException(status_code=422, detail={"message": "Request body must be a GRID JSON object.", "details": []})
    t0 = time.perf_counter()
    try:
        series = store.add_uploaded(payload)
    except GridValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": exc.message, "details": exc.details},
        ) from exc
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "status": "loaded",
        "parseTimeMs": elapsed_ms,
        "summary": summarize_series(series, source="uploaded").model_dump(),
        "diagnostics": inspect_grid_series(series).model_dump(),
    }


@app.post("/api/series/upload-file")
async def api_upload_series_file(file: UploadFile = File(...)) -> dict[str, Any]:
    raw_bytes = await file.read()
    t0 = time.perf_counter()
    try:
        series = store.add_uploaded(raw_bytes)
    except GridValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail={"message": exc.message, "details": exc.details},
        ) from exc
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "status": "loaded",
        "filename": file.filename,
        "parseTimeMs": elapsed_ms,
        "summary": summarize_series(series, source="uploaded").model_dump(),
        "diagnostics": inspect_grid_series(series).model_dump(),
    }


# ---------------------------------------------------------------------------
# Draft Simulator & Win-Probability Engine Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/draft/catalog")
def api_draft_catalog(title: GameTitle = Query(default="lol")) -> dict[str, Any]:
    return get_draft_catalog(title)


@app.post("/api/draft/evaluate")
def api_draft_evaluate(req: DraftEvaluationRequest) -> dict[str, Any]:
    t0 = time.perf_counter()
    result = evaluate_draft(req, store.list_series())
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        **result.model_dump(),
        "computeTimeMs": elapsed_ms,
    }


# ---------------------------------------------------------------------------
# Automated Scouting Report & Export Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/scouting/teams")
def api_scouting_teams(title: GameTitle | None = Query(default=None)) -> dict[str, Any]:
    return {"teams": list_scouting_teams(store.list_series(), title=title)}


@app.get("/api/scouting/{team_id}")
def api_scouting_report(team_id: str) -> dict[str, Any]:
    t0 = time.perf_counter()
    try:
        report = generate_scouting_report(team_id, store.list_series())
    except TeamNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        **report.model_dump(),
        "computeTimeMs": elapsed_ms,
    }


@app.get("/api/scouting/{team_id}/export")
def api_scouting_export(
    team_id: str,
    format: str = Query(default="markdown", pattern="^(markdown|json)$"),
) -> Response:
    try:
        report = generate_scouting_report(team_id, store.list_series())
    except TeamNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    slug = f"stratforge-c9-scouting-{report.teamTag.lower()}-{report.title}"
    if format == "json":
        content = json.dumps(report.model_dump(), indent=2)
        return Response(
            content=content,
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{slug}.json"'},
        )

    md_text = render_scouting_markdown(report)
    return PlainTextResponse(
        content=md_text,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{slug}.md"'},
    )


# ---------------------------------------------------------------------------
# Assistant Coach Q&A & Post-Match VOD Timestamp Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/coach/ask")
def api_coach_ask(req: CoachAskRequest) -> dict[str, Any]:
    t0 = time.perf_counter()
    res = answer_coach_question(req, store.list_series())
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        **res.model_dump(),
        "computeTimeMs": elapsed_ms,
    }


@app.get("/api/vod/{series_id}")
def api_vod_cards(series_id: str) -> dict[str, Any]:
    series = store.get_series(series_id)
    if not series:
        raise HTTPException(status_code=404, detail=f"GRID series '{series_id}' not found.")
    cards = extract_vod_review_cards(series)
    return {
        "seriesId": series.seriesId,
        "title": series.title,
        "tournament": series.tournament,
        "cards": [c.model_dump() for c in cards],
        "count": len(cards),
    }


# ---------------------------------------------------------------------------
# Explicit Companion Downloads & Media Routes (MUST precede SPA catch-all!)
# ---------------------------------------------------------------------------

MIME_MAP = {
    ".json": "application/json",
    ".md": "text/markdown; charset=utf-8",
    ".zip": "application/zip",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".mp4": "video/mp4",
}


@app.get("/downloads/{filename:path}")
def serve_download(filename: str) -> FileResponse:
    base_dir = DOWNLOADS_DIR.resolve()
    safe_path = (base_dir / filename).resolve()
    if not safe_path.is_relative_to(base_dir) or not safe_path.is_file():
        raise HTTPException(status_code=404, detail="Download artifact not found.")
    media_type = MIME_MAP.get(safe_path.suffix.lower(), "application/octet-stream")
    return FileResponse(
        path=safe_path,
        media_type=media_type,
        filename=safe_path.name,
    )


if DOCS_IMAGES_DIR.exists():
    app.mount("/media", StaticFiles(directory=str(DOCS_IMAGES_DIR)), name="media")

if (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str) -> Response:
    if full_path.startswith(("api/", "downloads/", "media/")):
        raise HTTPException(status_code=404, detail="Resource not found.")
    index_html = FRONTEND_DIST / "index.html"
    if index_html.exists():
        return FileResponse(index_html, media_type="text/html; charset=utf-8")
    return JSONResponse(
        {
            "service": "StratForge C9 API",
            "status": "running",
            "hint": "Build frontend with `cd frontend && npm run build` to serve the SPA.",
            "health": "/health",
        }
    )
