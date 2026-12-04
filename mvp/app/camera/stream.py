from __future__ import annotations

import logging
import time
from typing import Any

import cv2
import numpy as np

logger = logging.getLogger(__name__)


class CameraStream:
    """USB kamera oqimi. Keyinchalik RTSP uchun shu interfeys saqlanadi."""

    def __init__(self, device_index: int = 0, width: int = 1280, height: int = 720):
        self.device_index = device_index
        self.width = width
        self.height = height
        self._cap: cv2.VideoCapture | None = None
        self._last_error: str | None = None
        self._reconnect_at = 0.0

    def open(self) -> bool:
        self.close()
        cap = cv2.VideoCapture(self.device_index, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(self.device_index)
        if not cap.isOpened():
            self._last_error = f"Kamera ochilmadi (index={self.device_index})"
            logger.error(self._last_error)
            return False
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
        self._cap = cap
        self._last_error = None
        logger.info("Kamera ochildi: index=%s", self.device_index)
        return True

    def read(self) -> tuple[bool, np.ndarray | None]:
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
        return {
            "open": self._cap is not None and self._cap.isOpened(),
            "device_index": self.device_index,
            "error": self._last_error,
        }
