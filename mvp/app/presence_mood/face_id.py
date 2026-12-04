from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
SFACE_PATH = ROOT / "models" / "face_recognition_sface_2021dec.onnx"
YUNET_PATH = ROOT / "models" / "face_detection_yunet_2023mar.onnx"


class FaceIdentityStore:
    """
    Ro'yxatdan o'tgan yuzlar (Davlat, Ibrohim, ...) — SFace embedding.
    Papka: data/identities/<Ism>/*.jpg|png
    """

    def __init__(
        self,
        identities_dir: str | Path,
        match_threshold: float = 0.363,
    ):
        self.identities_dir = Path(identities_dir)
        self.match_threshold = float(match_threshold)
        self._recognizer = None
        self._detector = None
        self.gallery: dict[str, list[np.ndarray]] = {}
        if SFACE_PATH.exists():
            self._recognizer = cv2.FaceRecognizerSF_create(str(SFACE_PATH), "")
        else:
            logger.warning("SFace model yo'q: %s — identifikatsiya o'chirilgan", SFACE_PATH)
        if YUNET_PATH.exists():
            self._detector = cv2.FaceDetectorYN_create(
                str(YUNET_PATH), "", (320, 320), 0.7, 0.3, 5000
            )
        self._load_gallery()

    def _load_gallery(self) -> None:
        if self._recognizer is None or not self.identities_dir.exists():
            return
        for person_dir in sorted(self.identities_dir.iterdir()):
            if not person_dir.is_dir():
                continue
            name = person_dir.name
            embeds: list[np.ndarray] = []
            for img_path in person_dir.glob("*"):
                if img_path.suffix.lower() not in {".jpg", ".jpeg", ".png", ".bmp", ".webp"}:
                    continue
                img = cv2.imread(str(img_path))
                if img is None:
                    continue
                emb = self._embed_image(img)
                if emb is not None:
                    embeds.append(emb)
            if embeds:
                self.gallery[name] = embeds
                logger.info("Identity yuklandi: %s (%d ta namuna)", name, len(embeds))
        if not self.gallery:
            logger.warning("Identities bo'sh: %s", self.identities_dir)

    def _detect_best_face(self, image: np.ndarray) -> np.ndarray | None:
        if self._detector is None:
            return None
        h, w = image.shape[:2]
        self._detector.setInputSize((w, h))
        _, faces = self._detector.detect(image)
        if faces is None or len(faces) == 0:
            return None
        return max(faces, key=lambda b: float(b[2]) * float(b[3]))

    def _embed_face_row(self, image: np.ndarray, face_row: np.ndarray) -> np.ndarray | None:
        if self._recognizer is None:
            return None
        try:
            aligned = self._recognizer.alignCrop(image, face_row)
            feat = self._recognizer.feature(aligned)
            return np.asarray(feat, dtype=np.float32).reshape(-1)
        except Exception as e:
            logger.debug("Embedding xato: %s", e)
            return None

    def _embed_image(self, image: np.ndarray) -> np.ndarray | None:
        face = self._detect_best_face(image)
        if face is None:
            return None
        return self._embed_face_row(image, face)

    def identify(self, frame: np.ndarray, face_row: np.ndarray) -> tuple[str, float]:
        """
        Qaytaradi: (ism yoki 'Noma'lum', o'xshashlik 0..1).
        Cosine similarity; OpenCV default threshold ~0.363.
        """
        emb = self._embed_face_row(frame, face_row)
        if emb is None or not self.gallery or self._recognizer is None:
            return "Noma'lum", 0.0

        best_name = "Noma'lum"
        best_score = -1.0
        for name, refs in self.gallery.items():
            for ref in refs:
                score = float(self._recognizer.match(emb, ref, cv2.FaceRecognizerSF_FR_COSINE))
                if score > best_score:
                    best_score = score
                    best_name = name

        if best_score < self.match_threshold:
            return "Noma'lum", max(0.0, best_score)
        return best_name, best_score
