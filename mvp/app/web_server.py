from __future__ import annotations

import logging
import threading
import time
from pathlib import Path
from typing import Any

import cv2
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from app.config_loader import load_config
from app.engine import SessionEngine

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "web" / "static"

MOOD_UZ = {
    "happy": "Xursand",
    "sad": "Xafa",
    "neutral": "Neytral",
    "angry": "Jahldor",
    "surprise": "Hayron",
    "fear": "Xavotirli",
    "disgust": "Jirkangan",
    "focused": "Diqqatli",
    "fatigued": "Charchagan",
    "positive": "Ijobiy/Faol",
    "stressed": "Qiynalgan",
    "withdrawn": "Yopiq",
    "absent": "Kadrda yo'q",
}

app = FastAPI(title="EduVision Hybrid", version="1.0.0")
_config = load_config()
_engine = SessionEngine(_config)
_lock = threading.Lock()
_last_report: dict[str, Any] | None = None
_utterances: list[dict[str, str]] = []


def _on_update(live: dict[str, Any]) -> None:
    text = str(live.get("last_utterance") or "").strip()
    if not text:
        return
    topic = str(live.get("last_topic") or "")
    with _lock:
        if _utterances and _utterances[-1].get("text") == text:
            return
        _utterances.append({"text": text, "topic": topic})
        if len(_utterances) > 40:
            del _utterances[:-40]


_engine.set_update_callback(_on_update)

if STATIC.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC)), name="static")


@app.get("/")
def index() -> FileResponse:
    index_path = STATIC / "index.html"
    if not index_path.exists():
        raise HTTPException(404, "UI topilmadi")
    return FileResponse(index_path)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "status": _engine.live.get("status", "idle"),
        "camera": _engine.camera.status(),
    }


@app.get("/api/live")
def live() -> dict[str, Any]:
    data = _engine.live
    people = []
    for p in data.get("people") or []:
        mood = p.get("mood", "neutral")
        people.append(
            {
                **p,
                "mood_uz": MOOD_UZ.get(mood, mood),
            }
        )
    with _lock:
        utterances = list(_utterances)
    return {
        **data,
        "people": people,
        "utterances": utterances,
        "mood_uz": MOOD_UZ.get(data.get("mood", "neutral"), data.get("mood")),
        "last_report": _last_report,
    }


@app.post("/api/session/start")
def start_session() -> JSONResponse:
    with _lock:
        global _last_report, _utterances
        try:
            sid = _engine.start()
        except Exception as e:
            raise HTTPException(400, str(e)) from e
        _last_report = None
        _utterances = []
        ids = list(_engine.analyzer.identity.gallery.keys())
        return JSONResponse(
            {
                "ok": True,
                "session_id": sid,
                "identities": ids,
                "camera": _engine.camera.status(),
            }
        )


@app.post("/api/session/stop")
def stop_session() -> JSONResponse:
    global _last_report
    live = _engine.live
    if live.get("status") not in {"running", "camera_error"}:
        raise HTTPException(400, "Faol sessiya yo'q")
    try:
        result = _engine.stop()
    except Exception as e:
        raise HTTPException(500, str(e)) from e
    report = result.get("report") or {}
    paths = result.get("paths") or {}
    payload = {
        "ok": True,
        "report": report,
        "paths": paths,
        "summary": report.get("summary"),
        "advice": report.get("advice"),
        "people": report.get("people") or [],
    }
    with _lock:
        _last_report = payload
    return JSONResponse(payload)


@app.get("/api/reports")
def list_reports() -> dict[str, Any]:
    reports_dir = Path(_config["paths"]["reports_dir"])
    items = []
    for path in sorted(reports_dir.glob("*.md"), reverse=True)[:30]:
        items.append(
            {
                "id": path.stem,
                "name": path.name,
                "markdown_url": f"/api/reports/{path.stem}",
            }
        )
    return {"items": items}


@app.get("/api/reports/{report_id}")
def get_report(report_id: str) -> FileResponse:
    reports_dir = Path(_config["paths"]["reports_dir"])
    md = reports_dir / f"{report_id}.md"
    if not md.exists():
        raise HTTPException(404, "Hisobot topilmadi")
    return FileResponse(md, media_type="text/markdown; charset=utf-8")


def _mjpeg_generator():
    boundary = b"--frame"
    while True:
        frame = _engine.get_preview_bgr()
        if frame is None:
            # Idle placeholder
            frame = np_placeholder()
        try:
            small = cv2.resize(frame, (960, 540))
            ok, buf = cv2.imencode(".jpg", small, [int(cv2.IMWRITE_JPEG_QUALITY), 72])
            if not ok:
                time.sleep(0.2)
                continue
            jpg = buf.tobytes()
            yield boundary + b"\r\nContent-Type: image/jpeg\r\n\r\n" + jpg + b"\r\n"
        except Exception:
            time.sleep(0.2)
            continue
        time.sleep(0.12)


def np_placeholder():
    import numpy as np

    h, w = 540, 960
    frame = np.zeros((h, w, 3), dtype=np.uint8)
    frame[:] = (28, 24, 18)
    cv2.putText(
        frame,
        "EduVision",
        (40, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.4,
        (166, 163, 198),
        2,
        cv2.LINE_AA,
    )
    cv2.putText(
        frame,
        "Start bosing — sessiya boshlanadi",
        (40, h - 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (140, 150, 160),
        1,
        cv2.LINE_AA,
    )
    return frame


@app.get("/api/stream.mjpg")
def stream_mjpg() -> StreamingResponse:
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@app.get("/api/snapshot.jpg")
def snapshot_jpg() -> Response:
    frame = _engine.get_preview_bgr()
    if frame is None:
        frame = np_placeholder()
    small = cv2.resize(frame, (960, 540))
    ok, buf = cv2.imencode(".jpg", small, [int(cv2.IMWRITE_JPEG_QUALITY), 78])
    if not ok:
        raise HTTPException(500, "Snapshot yaratilmadi")
    return Response(
        content=buf.tobytes(),
        media_type="image/jpeg",
        headers={"Cache-Control": "no-store, no-cache, must-revalidate"},
    )


def create_app() -> FastAPI:
    return app
