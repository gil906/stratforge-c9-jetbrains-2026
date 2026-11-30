"""End-to-end FastAPI endpoint tests covering telemetry, draft, scouting exports, coach Q&A, VOD, and downloads."""

from __future__ import annotations

import json
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.sample_data import store

client = TestClient(app)
DOWNLOADS_DIR = Path(__file__).resolve().parent.parent / "downloads"


def test_health_endpoint() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["loadedSeries"] >= 4
    assert "lol" in body["titles"] and "valorant" in body["titles"]


def test_series_list_detail_and_custom_upload() -> None:
    res = client.get("/api/series?title=lol")
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 2

    detail = client.get("/api/series/grid-lol-2026-lcs-c9-tl-01")
    assert detail.status_code == 200
    assert detail.json()["diagnostics"]["valid"] is True

    # Upload custom GRID scrim dataset
    custom_payload = json.loads((DOWNLOADS_DIR / "sample-grid-lol-scrim.json").read_text(encoding="utf-8"))
    upload = client.post("/api/series/upload", json=custom_payload)
    assert upload.status_code == 200
    assert upload.json()["summary"]["source"] == "uploaded"
    assert upload.json()["summary"]["seriesId"] == "grid-lol-2026-scrim-c9-g2-custom"

    # Scouting now immediately works for newly uploaded opponent (G2 Esports)
    g2_scout = client.get("/api/scouting/g2-lol")
    assert g2_scout.status_code == 200
    assert g2_scout.json()["teamName"] == "G2 Esports"

    # Malformed upload returns clean 422
    bad = client.post("/api/series/upload", json={"title": "chess", "seriesId": "bad"})
    assert bad.status_code == 422

    # Clean up uploaded state so store matches preloaded baseline
    store.reload_preloaded()


def test_draft_evaluate_and_catalog_endpoints() -> None:
    cat = client.get("/api/draft/catalog?title=valorant")
    assert cat.status_code == 200
    assert "Ascent" in cat.json()["maps"]

    ev = client.post(
        "/api/draft/evaluate",
        json={
            "title": "lol",
            "opponentTeamId": "tl-lol",
            "blueBans": ["Ziggs", "Maokai"],
            "redBans": ["Vi"],
            "bluePicks": [{"unit": "Orianna", "role": "Mid"}, {"unit": "Xin Zhao", "role": "Jungle"}],
            "redPicks": [{"unit": "Sejuani", "role": "Jungle"}, {"unit": "Tristana", "role": "Mid"}],
        },
    )
    assert ev.status_code == 200
    body = ev.json()
    assert 5.0 <= body["blueWinProb"] <= 95.0
    assert len(body["recommendations"]) >= 1
    assert "computeTimeMs" in body


def test_scouting_endpoints_and_downloadable_exports() -> None:
    res = client.get("/api/scouting/tl-lol")
    assert res.status_code == 200
    assert res.json()["teamTag"] == "TL"

    md_exp = client.get("/api/scouting/tl-lol/export?format=markdown")
    assert md_exp.status_code == 200
    assert "text/markdown" in md_exp.headers["content-type"]
    assert "attachment;" in md_exp.headers["content-disposition"]
    assert "# StratForge C9 — Automated Scouting Brief: Team Liquid (TL)" in md_exp.text

    json_exp = client.get("/api/scouting/sen-val/export?format=json")
    assert json_exp.status_code == 200
    assert "application/json" in json_exp.headers["content-type"]
    parsed = json.loads(json_exp.text)
    assert parsed["teamTag"] == "SEN"


def test_coach_ask_vod_and_downloads_mime() -> None:
    qa = client.post(
        "/api/coach/ask",
        json={
            "question": "How should we counter Sentinels on Haven and what economy traps exist?",
            "title": "valorant",
            "opponentTeamId": "sen-val",
        },
    )
    assert qa.status_code == 200
    assert len(qa.json()["citations"]) >= 1

    vod = client.get("/api/vod/grid-val-2026-vct-c9-sen-01")
    assert vod.status_code == 200
    assert vod.json()["count"] >= 5

    dl = client.get("/downloads/sample-grid-lol-scrim.json")
    assert dl.status_code == 200
    assert "application/json" in dl.headers["content-type"]
    assert json.loads(dl.text)["seriesId"] == "grid-lol-2026-scrim-c9-g2-custom"

    # Verify multipart file upload works cleanly
    sample_bytes = (DOWNLOADS_DIR / "sample-grid-lol-scrim.json").read_bytes()
    mp = client.post(
        "/api/series/upload-file",
        files={"file": ("sample-grid-lol-scrim.json", sample_bytes, "application/json")},
    )
    assert mp.status_code == 200
    assert mp.json()["summary"]["seriesId"] == "grid-lol-2026-scrim-c9-g2-custom"
    store.reload_preloaded()


def test_spa_fallback_404_and_download_security() -> None:
    # SPA root serves built HTML when frontend/dist exists
    root = client.get("/")
    assert root.status_code == 200
    assert "text/html" in root.headers["content-type"]
    assert "StratForge C9" in root.text

    # Unknown API / series / scouting / download traversal requests return 404 (not SPA HTML or leaked files)
    assert client.get("/api/series/does-not-exist").status_code == 404
    assert client.get("/api/scouting/does-not-exist").status_code == 404
    assert client.get("/api/vod/does-not-exist").status_code == 404
    assert client.get("/downloads/missing-brief.json").status_code == 404
    assert client.get("/downloads/%2e%2e/requirements.txt").status_code == 404

