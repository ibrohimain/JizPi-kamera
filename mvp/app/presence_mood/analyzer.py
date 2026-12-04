from __future__ import annotations

import logging
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Deque

import cv2
import numpy as np

from .emotion_rules import MOOD_INNER, score_emotions
from .face_id import FaceIdentityStore

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]
YUNET_PATH = ROOT / "models" / "face_detection_yunet_2023mar.onnx"


@dataclass
class PersonAnalysis:
    person_id: str
    display_name: str
    is_present: bool
    in_center: bool
    mood: str
    mood_confidence: float
    inner_state: str
    body_cues: list[str]
    face_box: tuple[int, int, int, int] | None
    match_score: float
    notes: str = ""


@dataclass
class FrameAnalysis:
    is_present: bool
    people: list[PersonAnalysis] = field(default_factory=list)
    center_count: int = 0
    notes: str = ""

    @property
    def mood(self) -> str:
        if not self.people:
            return "neutral"
        return self.people[0].mood

    @property
    def mood_confidence(self) -> float:
        if not self.people:
            return 0.0
        return self.people[0].mood_confidence

    @property
    def body_cues(self) -> list[str]:
        if not self.people:
            return ["not_in_frame"]
        return self.people[0].body_cues

    @property
    def face_box(self) -> tuple[int, int, int, int] | None:
        if not self.people:
            return None
        return self.people[0].face_box


class PresenceMoodAnalyzer:
    """
    Butun kadr (full) yoki markaz zonasidagi barcha yuzlar +
    identifikatsiya (Davlat/Ibrohim) + Pease/emotsiya klasterlari.
    """

    def __init__(
        self,
        mood_window: int = 8,
        body_window: int = 6,
        identities_dir: str | Path | None = None,
        center_margin: float = 0.0,
        match_threshold: float = 0.363,
        max_people: int = 8,
    ):
        self.mood_window = mood_window
        self.body_window = body_window
        self.center_margin = float(center_margin)
        self.full_frame = self.center_margin <= 0.001
        self.max_people = int(max_people)
        self._mood_hist: dict[str, Deque[str]] = defaultdict(
            lambda: deque(maxlen=mood_window)
        )
        self._body_hist: dict[str, Deque[str]] = defaultdict(
            lambda: deque(maxlen=body_window)
        )
        self._inner_hist: dict[str, Deque[str]] = defaultdict(
            lambda: deque(maxlen=mood_window)
        )
        self._anon_tracks: list[dict] = []  # {id, box, last_seen}
        self._anon_seq = 0
        if not YUNET_PATH.exists():
            raise RuntimeError(
                f"YuNet model yo'q: {YUNET_PATH}. "
                "Avval models/face_detection_yunet_2023mar.onnx ni yuklang."
            )
        self._detector = cv2.FaceDetectorYN_create(
            str(YUNET_PATH),
            "",
            (320, 320),
            0.6,
            0.3,
            5000,
        )
        id_dir = Path(identities_dir) if identities_dir else ROOT / "data" / "identities"
        self.identity = FaceIdentityStore(id_dir, match_threshold=match_threshold)

    def analyze(self, frame: np.ndarray) -> FrameAnalysis:
        h, w = frame.shape[:2]
        self._detector.setInputSize((w, h))
        _, faces = self._detector.detect(frame)
        if faces is None or len(faces) == 0:
            return FrameAnalysis(
                is_present=False,
                people=[],
                center_count=0,
                notes="Yuz topilmadi",
            )

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        people: list[PersonAnalysis] = []
        used_names: set[str] = set()

        # kattalik + markazga yaqinlik bo'yicha tartib
        ranked = sorted(
            faces,
            key=lambda b: self._priority(b, w, h),
            reverse=True,
        )

        for face in ranked:
            if len(people) >= self.max_people:
                break
            x, y, fw, fh = [int(v) for v in face[:4]]
            x = max(0, x)
            y = max(0, y)
            fw = max(1, min(fw, w - x))
            fh = max(1, min(fh, h - y))
            score = float(face[-1]) if len(face) else 0.8
            in_zone = True if self.full_frame else self._in_center(x, y, fw, fh, w, h)
            if not in_zone:
                continue

            landmarks = None
            if face.shape[0] >= 15:
                landmarks = {
                    "right_eye": (float(face[4]), float(face[5])),
                    "left_eye": (float(face[6]), float(face[7])),
                    "nose": (float(face[8]), float(face[9])),
                    "right_mouth": (float(face[10]), float(face[11])),
                    "left_mouth": (float(face[12]), float(face[13])),
                }

            name, match_score = self.identity.identify(frame, face)
            if name != "Noma'lum" and name in used_names:
                name = "Noma'lum"
                match_score = 0.0
            if name != "Noma'lum":
                used_names.add(name)
                track_key = name
                display = name
            else:
                track_key = self._match_anon((x, y, fw, fh))
                display = track_key

            face_roi = gray[y : y + fh, x : x + fw]
            color_roi = frame[y : y + fh, x : x + fw]
            mood, conf, cues, inner = self._infer_mood_and_cues(
                face_roi, color_roi, x, y, fw, fh, w, h, landmarks, score
            )

            self._mood_hist[track_key].append(mood)
            self._inner_hist[track_key].append(inner)
            for c in cues:
                self._body_hist[track_key].append(c)

            smooth_mood, smooth_conf = self._smooth_mood(track_key)
            smooth_inner = self._smooth_inner(track_key)
            body = self._smooth_body(track_key)

            people.append(
                PersonAnalysis(
                    person_id=track_key,
                    display_name=display,
                    is_present=True,
                    in_center=in_zone,
                    mood=smooth_mood,
                    mood_confidence=smooth_conf,
                    inner_state=smooth_inner,
                    body_cues=body,
                    face_box=(x, y, fw, fh),
                    match_score=round(float(match_score), 3),
                    notes="OK",
                )
            )

        self._prune_anon_tracks()

        zone = "kadrda" if self.full_frame else "markazda"
        return FrameAnalysis(
            is_present=len(people) > 0,
            people=people,
            center_count=len(people),
            notes=f"{len(people)} shaxs {zone}" if people else f"Yuz topilmadi ({zone})",
        )

    def _priority(self, face: np.ndarray, frame_w: int, frame_h: int) -> float:
        x, y, fw, fh = [float(v) for v in face[:4]]
        area = fw * fh
        cx = x + fw / 2
        cy = y + fh / 2
        dx = abs(cx - frame_w / 2) / (frame_w / 2)
        dy = abs(cy - frame_h / 2) / (frame_h / 2)
        center_bonus = 1.0 - min(1.0, (dx + dy) / 2)
        return area * (0.4 + 0.6 * center_bonus)

    def _in_center(self, x: int, y: int, fw: int, fh: int, w: int, h: int) -> bool:
        if self.full_frame:
            return True
        m = self.center_margin
        cx = x + fw / 2
        cy = y + fh / 2
        return (m * w) <= cx <= ((1 - m) * w) and (m * h) <= cy <= ((1 - m) * h)

    @staticmethod
    def _iou(a: tuple[int, int, int, int], b: tuple[int, int, int, int]) -> float:
        ax, ay, aw, ah = a
        bx, by, bw, bh = b
        x1, y1 = max(ax, bx), max(ay, by)
        x2, y2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
        inter = max(0, x2 - x1) * max(0, y2 - y1)
        union = aw * ah + bw * bh - inter
        return inter / union if union > 0 else 0.0

    def _match_anon(self, box: tuple[int, int, int, int]) -> str:
        best_i = -1
        best_iou = 0.25
        for i, tr in enumerate(self._anon_tracks):
            iou = self._iou(box, tr["box"])
            if iou > best_iou:
                best_iou = iou
                best_i = i
        if best_i >= 0:
            self._anon_tracks[best_i]["box"] = box
            self._anon_tracks[best_i]["miss"] = 0
            self._anon_tracks[best_i]["touched"] = True
            return self._anon_tracks[best_i]["id"]
        self._anon_seq += 1
        pid = f"Noma'lum-{self._anon_seq}"
        self._anon_tracks.append({"id": pid, "box": box, "miss": 0, "touched": True})
        return pid

    def _prune_anon_tracks(self) -> None:
        kept = []
        for tr in self._anon_tracks:
            if tr.pop("touched", False):
                tr["miss"] = 0
                kept.append(tr)
            else:
                tr["miss"] = tr.get("miss", 0) + 1
                if tr["miss"] < 15:
                    kept.append(tr)
        self._anon_tracks = kept

    def _infer_mood_and_cues(
        self,
        face_gray: np.ndarray,
        face_bgr: np.ndarray,
        x: int,
        y: int,
        fw: int,
        fh: int,
        frame_w: int,
        frame_h: int,
        landmarks: dict | None,
        det_score: float,
    ) -> tuple[str, float, list[str], str]:
        """
        Pease + emotsiya rasmlari (jahl / qayg'u / jirkanish):
        yakka belgi emas — klaster.
        """
        cues: list[str] = []
        cx = x + fw / 2
        cy = y + fh / 2
        offset_x = (cx - frame_w / 2) / (frame_w / 2)
        offset_y = (cy - frame_h / 2) / (frame_h / 2)

        if abs(offset_x) > 0.28:
            cues.append("gaze_averted")
        if offset_y > 0.22:
            cues.append("head_down")
        elif offset_y < -0.18:
            cues.append("head_up")
        else:
            cues.append("head_neutral")

        face_ratio = (fw * fh) / float(frame_w * frame_h)
        if face_ratio > 0.12:
            cues.append("close_to_camera")
        elif face_ratio < 0.03:
            cues.append("far_from_camera")
        else:
            cues.append("seated_distance_ok")

        scores, extra, flags = score_emotions(
            face_gray=face_gray,
            face_bgr=face_bgr,
            fw=fw,
            fh=fh,
            landmarks=landmarks,
            det_score=det_score,
            offset_x=offset_x,
            offset_y=offset_y,
            cues=cues,
        )
        cues.extend(extra)

        mood = max(scores, key=scores.get)
        total = sum(max(v, 0) for v in scores.values()) or 1.0
        conf = float(min(0.95, max(0.35, max(scores[mood], 0) / total)))
        # Ichki holat faqat g'olib mood bo'yicha (klaster override qilmasin)
        inner = MOOD_INNER.get(mood, MOOD_INNER["neutral"])

        return mood, conf, cues, inner

    def _smooth_mood(self, key: str) -> tuple[str, float]:
        present = [m for m in self._mood_hist[key] if m != "absent"]
        if not present:
            return "neutral", 0.0
        counts = Counter(present)
        mood, n = counts.most_common(1)[0]
        return mood, n / len(present)

    def _smooth_inner(self, key: str) -> str:
        hist = list(self._inner_hist[key])
        if not hist:
            return "noma'lum"
        return Counter(hist).most_common(1)[0][0]

    def _smooth_body(self, key: str) -> list[str]:
        hist = self._body_hist[key]
        if not hist:
            return []
        counts = Counter(hist)
        return [c for c, _ in counts.most_common(5)]
