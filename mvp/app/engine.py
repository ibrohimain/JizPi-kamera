from __future__ import annotations

import logging
import threading
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any, Callable

import cv2

from app.audio_ai import AudioAI
from app.camera import CameraStream
from app.presence_mood import PresenceMoodAnalyzer
from app.reporter import build_report, save_report
from app.session_logger import SessionLogger

logger = logging.getLogger(__name__)

MOOD_COLOR = {
    "happy": (40, 200, 100),
    "positive": (40, 200, 120),
    "focused": (40, 180, 80),
    "neutral": (40, 160, 220),
    "surprise": (0, 200, 220),
    "fatigued": (0, 140, 220),
    "stressed": (40, 40, 220),
    "fear": (80, 60, 200),
    "sad": (180, 100, 40),
    "angry": (0, 0, 220),
    "disgust": (0, 120, 180),
    "withdrawn": (160, 80, 160),
    "absent": (80, 80, 80),
}


class SessionEngine:
    """UI dan mustaqil ishlaydigan sessiya dvigateli (worker thread)."""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        cam = config.get("camera", {})
        sess = config.get("session", {})
        ident = config.get("identity", {})
        self.absence_seconds = float(sess.get("absence_seconds", 6))
        self.frame_interval = float(sess.get("frame_interval_ms", 200)) / 1000.0
        self.camera = CameraStream(
            device_index=int(cam.get("device_index", 0)),
            width=int(cam.get("width", 1280)),
            height=int(cam.get("height", 720)),
            source=cam.get("source"),
        )
        self.analyzer = PresenceMoodAnalyzer(
            mood_window=int(sess.get("mood_window_size", 8)),
            body_window=int(sess.get("body_window_size", 6)),
            identities_dir=ident.get("dir") or config["paths"].get("identities_dir"),
            center_margin=float(ident.get("center_margin", 0.18)),
            match_threshold=float(ident.get("match_threshold", 0.363)),
            max_people=int(ident.get("max_people", 8)),
        )
        self.logger = SessionLogger(config["paths"]["sessions_dir"])
        self.audio: AudioAI | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self._latest_frame = None
        self._latest_overlay = None
        self._live: dict[str, Any] = {"status": "idle"}
        self._away_started: float | None = None
        self._report_paths: dict[str, str] | None = None
        self._on_update: Callable[[dict[str, Any]], None] | None = None

    def set_update_callback(self, cb: Callable[[dict[str, Any]], None]) -> None:
        self._on_update = cb

    @property
    def live(self) -> dict[str, Any]:
        with self._lock:
            return dict(self._live)

    def get_preview_bgr(self):
        with self._lock:
            if self._latest_overlay is not None:
                return self._latest_overlay.copy()
            if self._latest_frame is not None:
                return self._latest_frame.copy()
        return None

    def start(self) -> str:
        if self._thread and self._thread.is_alive():
            raise RuntimeError("Sessiya allaqachon ishlayapti")
        if not self.camera.open():
            raise RuntimeError(self.camera.last_error or "Kamera ochilmadi")
        state = self.logger.start(
            meta={
                "camera": self.camera.status(),
                "hybrid": True,
                "multi_person": True,
                "identities": list(self.analyzer.identity.gallery.keys()),
            }
        )
        session_dir = Path(self.config["paths"]["sessions_dir"]) / state.session_id
        session_dir.mkdir(parents=True, exist_ok=True)
        self.audio = AudioAI(self.config.get("audio", {}), session_dir)
        self.audio.start(on_utterance=self._on_utterance)
        self._stop.clear()
        self._away_started = None
        self._report_paths = None
        self._thread = threading.Thread(target=self._run, name="session-engine", daemon=True)
        self._thread.start()
        return state.session_id

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)
        if self.audio:
            self.audio.stop()
        self.camera.close()
        state = self.logger.stop()
        report = build_report(asdict(state))
        paths = save_report(report, self.config["paths"]["reports_dir"])
        self._report_paths = paths
        with self._lock:
            self._live = {
                "status": "finished",
                "session_id": state.session_id,
                "report": report,
                "paths": paths,
            }
        return {"session": asdict(state), "report": report, "paths": paths}

    def _on_utterance(self, utt) -> None:
        self.logger.log_utterance(utt.text, utt.topic, utt.started_at, utt.ended_at)
        with self._lock:
            self._live["last_utterance"] = utt.text
            self._live["last_topic"] = utt.topic.get("label")
            self._live["audio_status"] = self.audio.status if self.audio else ""

    def _run(self) -> None:
        while not self._stop.is_set():
            t0 = time.time()
            ok, frame = self.camera.read()
            if not ok or frame is None:
                with self._lock:
                    self._live.update(
                        {
                            "status": "camera_error",
                            "error": self.camera.last_error,
                            "audio_status": self.audio.status if self.audio else "",
                        }
                    )
                time.sleep(0.5)
                continue

            analysis = self.analyzer.analyze(frame)
            now = time.time()
            away_confirmed = False
            if not analysis.is_present:
                if self._away_started is None:
                    self._away_started = now
                elif now - self._away_started >= self.absence_seconds:
                    away_confirmed = True
            else:
                self._away_started = None

            people_payload = [
                {
                    "person_id": p.person_id,
                    "display_name": p.display_name,
                    "mood": p.mood,
                    "mood_confidence": p.mood_confidence,
                    "inner_state": p.inner_state,
                    "body_cues": p.body_cues,
                    "face_box": list(p.face_box) if p.face_box else None,
                    "match_score": p.match_score,
                    "in_center": p.in_center,
                }
                for p in analysis.people
            ]

            self.logger.log_frame(
                is_present=analysis.is_present,
                mood=analysis.mood,
                confidence=analysis.mood_confidence,
                body_cues=analysis.body_cues,
                away_confirmed=away_confirmed,
                people=people_payload,
                center_count=analysis.center_count,
            )

            overlay = frame.copy()
            h, w = overlay.shape[:2]
            m = float(self.config.get("identity", {}).get("center_margin", 0.0))
            if m > 0.001:
                x0, y0 = int(m * w), int(m * h)
                x1, y1 = int((1 - m) * w), int((1 - m) * h)
                cv2.rectangle(overlay, (x0, y0), (x1, y1), (90, 90, 90), 1)
                zone_label = "MONITOR ZONE"
            else:
                x0, y0 = 8, 8
                zone_label = "FULL FRAME"
            cv2.putText(
                overlay,
                zone_label,
                (x0 + 6, y0 + 18 if m > 0.001 else 28),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (140, 200, 140) if m <= 0.001 else (140, 140, 140),
                1,
            )

            if analysis.people:
                for p in analysis.people:
                    if not p.face_box:
                        continue
                    x, y, bw, bh = p.face_box
                    color = MOOD_COLOR.get(p.mood, (40, 160, 220))
                    cv2.rectangle(overlay, (x, y), (x + bw, y + bh), color, 2)
                    label = f"{p.display_name} | {p.mood} {p.mood_confidence:.2f}"
                    cv2.putText(
                        overlay,
                        label,
                        (x, max(20, y - 8)),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.55,
                        color,
                        2,
                    )
                    cv2.putText(
                        overlay,
                        p.inner_state[:40],
                        (x, y + bh + 18),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.45,
                        color,
                        1,
                    )
            else:
                cv2.putText(
                    overlay,
                    "NO FACE IN FRAME",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (0, 0, 255),
                    2,
                )

            audio_status = self.audio.status if self.audio else ""
            audio_rms = self.audio.last_rms if self.audio else 0.0
            mic_name = self.audio.device_name if self.audio else ""
            with self._lock:
                self._latest_frame = frame
                self._latest_overlay = overlay
                self._live = {
                    "status": "running",
                    "is_present": analysis.is_present,
                    "center_count": analysis.center_count,
                    "people": people_payload,
                    "mood": analysis.mood,
                    "confidence": analysis.mood_confidence,
                    "body_cues": analysis.body_cues,
                    "audio_status": audio_status,
                    "audio_rms": round(audio_rms, 4),
                    "mic_name": mic_name,
                    "last_utterance": self._live.get("last_utterance", ""),
                    "last_topic": self._live.get("last_topic", ""),
                    "session_id": self.logger.state.session_id if self.logger.state else "",
                }
            if self._on_update:
                try:
                    self._on_update(self.live)
                except Exception:
                    pass

            elapsed = time.time() - t0
            time.sleep(max(0.0, self.frame_interval - elapsed))
