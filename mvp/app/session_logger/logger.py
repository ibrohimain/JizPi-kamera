from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _now() -> datetime:
    return datetime.now(timezone.utc).astimezone()


def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


@dataclass
class PresenceGap:
    left_at: str
    returned_at: str | None = None
    duration_sec: float | None = None
    person_id: str | None = None


@dataclass
class SessionState:
    session_id: str
    start_time: str
    end_time: str | None = None
    duration_sec: float | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    utterances: list[dict[str, Any]] = field(default_factory=list)
    presence_gaps: list[dict[str, Any]] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)


class SessionLogger:
    def __init__(self, sessions_dir: str | Path):
        self.sessions_dir = Path(sessions_dir)
        self.sessions_dir.mkdir(parents=True, exist_ok=True)
        self.state: SessionState | None = None
        self._present_people: set[str] = set()
        self._current_gaps: dict[str, PresenceGap] = {}
        self._started_at: datetime | None = None

    def start(self, meta: dict[str, Any] | None = None) -> SessionState:
        sid = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
        self._started_at = _now()
        self.state = SessionState(
            session_id=sid,
            start_time=_iso(self._started_at),
            meta=meta or {},
        )
        self._present_people = set()
        self._current_gaps = {}
        self.log_event("session_start", {"message": "Sessiya boshlandi"})
        return self.state

    def log_frame(
        self,
        *,
        is_present: bool,
        mood: str,
        confidence: float,
        body_cues: list[str],
        away_confirmed: bool = False,
        people: list[dict[str, Any]] | None = None,
        center_count: int = 0,
    ) -> None:
        if self.state is None:
            return
        ts = _now()
        people = people or []
        self.state.events.append(
            {
                "session_id": self.state.session_id,
                "timestamp": _iso(ts),
                "is_present": is_present,
                "center_count": center_count,
                "mood": mood if is_present else None,
                "confidence": round(confidence, 3) if is_present else 0.0,
                "body_cues": body_cues,
                "people": people,
            }
        )

        seen_now = {p["person_id"] for p in people if p.get("person_id")}
        # yangi kelganlar
        for pid in seen_now - self._present_people:
            gap = self._current_gaps.pop(pid, None)
            if gap is not None:
                left = datetime.fromisoformat(gap.left_at)
                gap_dict = {
                    "person_id": pid,
                    "left_at": gap.left_at,
                    "returned_at": _iso(ts),
                    "duration_sec": round((ts - left).total_seconds(), 1),
                }
                self.state.presence_gaps.append(gap_dict)
                self.log_event("returned_frame", gap_dict)
            else:
                self.log_event("present", {"person_id": pid, "at": _iso(ts)})
        # ketganlar (umumiy away_confirmed yoki frame'da yo'q)
        gone = self._present_people - seen_now
        if away_confirmed or gone:
            for pid in list(gone):
                if pid not in self._current_gaps:
                    self._current_gaps[pid] = PresenceGap(
                        left_at=_iso(ts), person_id=pid
                    )
                    self.log_event("left_frame", {"person_id": pid, "at": _iso(ts)})

        self._present_people = seen_now

    def log_utterance(self, text: str, topic: dict[str, Any], started_at: str, ended_at: str) -> None:
        if self.state is None:
            return
        item = {
            "session_id": self.state.session_id,
            "started_at": started_at,
            "ended_at": ended_at,
            "text": text,
            "topic": topic,
        }
        self.state.utterances.append(item)
        self.log_event("utterance", {"text_preview": text[:120], "topic": topic.get("label")})

    def log_event(self, kind: str, payload: dict[str, Any] | None = None) -> None:
        if self.state is None:
            return
        self.state.events.append(
            {
                "session_id": self.state.session_id,
                "timestamp": _iso(_now()),
                "event": kind,
                "payload": payload or {},
            }
        )

    def stop(self) -> SessionState:
        if self.state is None:
            raise RuntimeError("Sessiya boshlanmagan")
        end = _now()
        self.state.end_time = _iso(end)
        if self._started_at:
            self.state.duration_sec = round((end - self._started_at).total_seconds(), 1)
        for pid, gap in list(self._current_gaps.items()):
            if gap.returned_at is None:
                left = datetime.fromisoformat(gap.left_at)
                self.state.presence_gaps.append(
                    {
                        "person_id": pid,
                        "left_at": gap.left_at,
                        "returned_at": None,
                        "duration_sec": round((end - left).total_seconds(), 1),
                    }
                )
        self._current_gaps.clear()
        self.log_event("session_stop", {"duration_sec": self.state.duration_sec})
        out = self.sessions_dir / f"{self.state.session_id}.json"
        out.write_text(json.dumps(asdict(self.state), ensure_ascii=False, indent=2), encoding="utf-8")
        return self.state
