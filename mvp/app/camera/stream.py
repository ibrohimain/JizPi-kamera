from __future__ import annotations

import logging
import sys
import time
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class CameraStream:
    """USB / RTSP / demo kamera oqimi."""

    def __init__(
        self,
        device_index: int = 0,
        width: int = 1280,
        height: int = 720,
        source: str | int | None = None,
    ):
        self.device_index = device_index
        self.width = width
        self.height = height
        self.source = source
        self._cap: cv2.VideoCapture | None = None
        self._last_error: str | None = None
        self._reconnect_at = 0.0
        self._demo = False
        self._demo_t0 = time.time()

    def _resolved_source(self) -> str | int:
        if self.source is not None and str(self.source).strip() != "":
            raw = str(self.source).strip()
            if raw.lower() in {"demo", "test", "placeholder"}:
                return "demo"
            if raw.isdigit():
                return int(raw)
            return raw
        return int(self.device_index)

    def open(self) -> bool:
        self.close()
        src = self._resolved_source()
        if src == "demo":
            self._demo = True
            self._demo_t0 = time.time()
            self._last_error = None
            logger.info("Demo kamera rejimi yoqildi")
            return True

        self._demo = False
        backends: list[int] = []
        if sys.platform.startswith("win"):
            backends = [cv2.CAP_DSHOW, cv2.CAP_ANY]
        else:
            backends = [cv2.CAP_FFMPEG, cv2.CAP_V4L2, cv2.CAP_ANY]

        cap = None
        for backend in backends:
            try:
                candidate = cv2.VideoCapture(src, backend)
            except Exception:
                candidate = cv2.VideoCapture(src)
            if candidate is not None and candidate.isOpened():
                cap = candidate
                break
            if candidate is not None:
                candidate.release()

        if cap is None or not cap.isOpened():
            self._last_error = f"Kamera ochilmadi (source={src!r})"
            logger.error(self._last_error)
            return False

        if isinstance(src, int):
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)

        self._cap = cap
        self._last_error = None
        logger.info("Kamera ochildi: source=%s", src)
        return True

    def _demo_frame(self) -> np.ndarray:
        w, h = self.width, self.height
        frame = np.zeros((h, w, 3), dtype=np.uint8)
        t = time.time() - self._demo_t0
        # Soft vertical gradient
        for y in range(h):
            v = int(16 + 28 * (y / max(1, h - 1)))
            frame[y, :] = (v + 8, v + 4, v)
        cx, cy = w // 2, h // 2
        r = int(90 + 18 * np.sin(t * 1.4))
        cv2.circle(frame, (cx, cy - 40), r, (80, 160, 120), 2)
        cv2.ellipse(frame, (cx, cy - 55), (28, 36), 0, 0, 360, (180, 200, 210), -1)
        cv2.putText(
            frame,
            "EduVision DEMO",
            (40, 64),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (180, 170, 120),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            frame,
            "USB/RTSP kamera ulanganda jonli kadr chiqadi",
            (40, h - 48),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (150, 160, 170),
            1,
            cv2.LINE_AA,
        )
        return frame

    def read(self) -> tuple[bool, np.ndarray | None]:
        if self._demo:
            return True, self._demo_frame()

        if self._cap is None or not self._cap.isOpened():
            now = time.time()
            if now >= self._reconnect_at:
                logger.warning("Kamera qayta ulanmoqda...")
                if self.open():
                    return self.read()
                self._reconnect_at = now + 2.0
            return False, None
        ok, frame = self._cap.read()
        if not ok or frame is None:
            self._last_error = "Kadr o'qilmadi"
            logger.warning(self._last_error)
            self.close()
            self._reconnect_at = time.time() + 1.0
            return False, None
        return True, frame

    def close(self) -> None:
        self._demo = False
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    @property
    def last_error(self) -> str | None:
        return self._last_error

    def status(self) -> dict[str, Any]:
        src = self._resolved_source()
        return {
            "open": self._demo or (self._cap is not None and self._cap.isOpened()),
            "device_index": self.device_index,
            "source": src,
            "demo": self._demo,
            "error": self._last_error,
        }
