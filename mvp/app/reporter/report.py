from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any


MOOD_UZ = {
    "happy": "xursand/mamnun",
    "sad": "xafa/tushkun",
    "neutral": "neytral/xotirjam",
    "angry": "jahldor/norozi",
    "surprise": "hayron/hayrat",
    "fear": "qo'rqqan/xavotirli",
    "disgust": "jirkangan",
    "focused": "diqqatli/ishchi",
    "fatigued": "charchagan/loqayd",
    "positive": "ijobiy/faol",
    "stressed": "qiynalgan/stress",
    "withdrawn": "yopiq/ichki zo'riqish",
    "absent": "kadrda yo'q",
}

CUE_UZ = {
    "head_down": "bosh pastga (charchoq/salbiy proxy)",
    "head_up": "bosh yuqoriga",
    "head_neutral": "bosh odatiy holatda",
    "gaze_averted": "nigoh chetga",
    "eyes_open": "ko'zlar ochiq",
    "eyes_not_visible": "ko'zlar ko'rinmayapti",
    "close_to_camera": "kameraga yaqin",
    "far_from_camera": "kameradan uzoq",
    "seated_distance_ok": "o'tirish masofasi normal",
    "mouth_active": "og'iz faol (gapirish/ifoda)",
    "face_tension_proxy": "yuzda zo'riqish belgisi",
    "brow_darker": "qosh zonasi qorong'u",
    "brows_drawn": "qoshlar tortilgan (jahl proxy)",
    "mouth_corners_down": "og'iz burchaklari past (qayg'u)",
    "lips_compressed": "lablar siqilgan (o'zini tutish)",
    "head_tilted_forward": "bosh oldinga egilgan",
    "head_tilt_side": "bosh yonbosh (baholash/noaniqlik)",
    "self_holding": "o'zini tutish / ichki holat",
    "face_asymmetry": "yuz asimmetriyasi",
    "incongruent_signals": "uyg'un bo'lmagan signallar (Pease)",
    "glabella_wrinkle": "qoshlar orasida ajin",
    "nose_wrinkle": "burun ajinlari (jirkanish)",
    "upper_lip_raised": "tepa lab ko'tarilgan",
    "teeth_visible_proxy": "tishlar ko'rinishi",
    "lower_lids_tense": "pastki qovoq zo'riqishi",
    "inner_brow_raise_proxy": "ichki qosh ko'tarilishi (qayg'u)",
    "anger_cluster": "jahl klasteri",
    "sadness_cluster": "qayg'u/xafa klasteri",
    "qaygu_strong": "kuchli qayg'u belgilari",
    "xafa_proxy": "xafa proxy (lab past)",
    "gaze_down_sad": "nigoh past (qayg'u)",
    "lower_lip_raised_pout": "pastki lab oldinga (qayg'u)",
    "disgust_cluster": "jirkanish klasteri",
    "happy_cluster": "xursand klasteri",
    "surprise_cluster": "hayron klasteri",
    "fear_cluster": "qo'rquv/xavotir klasteri",
    "qorquv_strong": "kuchli qo'rquv belgilari",
    "stress_cluster": "stress/qiynalgan klasteri",
    "stress_strong": "kuchli stress belgilari",
    "jahl_strong": "kuchli jahl belgilari",
    "hayron_strong": "kuchli hayron belgilari",
    "jirkanish_strong": "kuchli jirkanish belgilari",
    "fatigue_cluster": "charchoq klasteri",
    "face_tension_stress": "yuz tarangligi (stress)",
    "mouth_corners_up": "lab burchaklari yuqoriga",
    "mouth_open": "og'iz ochiq",
    "brows_raised": "qoshlar yuqoriga",
    "eyes_wide": "ko'zlar keng ochiq",
    "crow_feet": "ko'z atrofida ajin",
    "lids_heavy": "qovoqlar og'ir",
    "not_in_frame": "kadrda yo'q",
}


def _parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s)


def _person_stats(
    person_id: str,
    samples: list[dict[str, Any]],
    duration: float,
    gaps: list[dict[str, Any]],
) -> dict[str, Any]:
    present_samples = samples
    total_frames_hint = max(len(present_samples), 1)
    # person samples already filtered as present for this id
    mood_counter: Counter[str] = Counter()
    cue_counter: Counter[str] = Counter()
    inner_counter: Counter[str] = Counter()
    for e in present_samples:
        m = e.get("mood")
        if m:
            mood_counter[m] += 1
        for c in e.get("body_cues") or []:
            cue_counter[c] += 1
        inner = e.get("inner_state")
        if inner:
            inner_counter[inner] += 1

    mood_total = sum(mood_counter.values()) or 1
    mood_share = {
        k: {
            "count": v,
            "percent": round(100.0 * v / mood_total, 1),
            "label_uz": MOOD_UZ.get(k, k),
        }
        for k, v in mood_counter.most_common()
    }
    top_cues = [
        {"cue": c, "label_uz": CUE_UZ.get(c, c), "count": n}
        for c, n in cue_counter.most_common(8)
    ]
    dominant_mood = mood_counter.most_common(1)[0][0] if mood_counter else "neutral"
    dominant_inner = inner_counter.most_common(1)[0][0] if inner_counter else "noma'lum"
    person_gaps = [g for g in gaps if g.get("person_id") == person_id]
    # taxminiy presence: shu odam uchun sample soni
    present_ratio = min(1.0, len(present_samples) / max(total_frames_hint, 1))
    # yaxshiroq: session duration * fraction of frames where person seen
    # caller beradi session frame count — shu yerda samples = person frames
    summary = (
        f"{person_id}: asosiy kayfiyat — {MOOD_UZ.get(dominant_mood, dominant_mood)}. "
        f"Ichki holat: {dominant_inner}. "
        f"Kuzatilgan kadrlar: {len(present_samples)}. "
        f"Kadrdan chiqish: {len(person_gaps)} marta."
    )
    advice_parts = []
    if dominant_mood == "sad":
        advice_parts.append(
            "Qayg'u/xafa aniqlandi (lab past, ichki qosh yoki nigoh past) — "
            "yumshoq muloqot, bosimni kamaytirish; bu tibbiy tashxis emas."
        )
    if dominant_mood == "angry":
        advice_parts.append("Jahldor/norozi — pauza va aniq savollar; bu tibbiy tashxis emas.")
    if dominant_mood == "fear":
        advice_parts.append("Qo'rquv/xavotir — yumshoq ohang, bosimni kamaytirish, aniq yo'l-yo'riq.")
    if dominant_mood == "surprise":
        advice_parts.append("Hayron/hayrat — yangi ma'lumotga reaksiya; qisqa tushuntirish foydali.")
    if dominant_mood == "disgust":
        advice_parts.append("Jirkanish — mavzu yoki muhit noqulay bo'lishi mumkin.")
    if dominant_mood == "withdrawn":
        advice_parts.append("Yopiq/ichki zo'riqish — ochiq savol va xavfsiz muhit.")
    if dominant_mood == "fatigued":
        advice_parts.append("Charchoq/loqayd — qisqa tanaffus tavsiya etiladi.")
    if dominant_mood == "focused":
        advice_parts.append("Diqqat yaxshi — shu ritmni saqlang.")
    if dominant_mood == "stressed":
        advice_parts.append("Stress/qiynalgan — tempo va nafas; yakka belgi emas, klaster.")
    if dominant_mood == "happy":
        advice_parts.append("Xursand/mamnun — ijobiy ishtirok; shu ritmni qo'llab-quvvatlang.")
    if not advice_parts:
        advice_parts.append("Umumiy holat barqaror ko'rinadi.")

    return {
        "person_id": person_id,
        "display_name": person_id,
        "frames_seen": len(present_samples),
        "present_percent_of_own_frames": round(100 * present_ratio, 1),
        "mood_share": mood_share,
        "dominant_mood": dominant_mood,
        "dominant_mood_uz": MOOD_UZ.get(dominant_mood, dominant_mood),
        "inner_state": dominant_inner,
        "body_language_top": top_cues,
        "left_count": len(person_gaps),
        "gaps": person_gaps,
        "summary": summary,
        "advice": " ".join(advice_parts),
        "approx_present_sec": round(duration * (len(present_samples) / max(total_frames_hint, 1)), 1),
    }


def build_report(session: dict[str, Any]) -> dict[str, Any]:
    events = session.get("events", [])
    frame_events = [e for e in events if "is_present" in e]
    duration = float(session.get("duration_sec") or 0)
    gaps = session.get("presence_gaps") or []
    utterances = session.get("utterances") or []
    topics = [u.get("topic", {}).get("label") for u in utterances if u.get("topic")]
    topic_counter = Counter([t for t in topics if t])

    # per-person samples from people[] arrays
    by_person: dict[str, list[dict[str, Any]]] = defaultdict(list)
    any_present = 0
    for e in frame_events:
        people = e.get("people") or []
        if e.get("is_present"):
            any_present += 1
        if people:
            for p in people:
                pid = p.get("person_id") or p.get("display_name") or "Noma'lum"
                by_person[pid].append(
                    {
                        "timestamp": e.get("timestamp"),
                        "mood": p.get("mood"),
                        "confidence": p.get("mood_confidence", p.get("confidence")),
                        "body_cues": p.get("body_cues") or [],
                        "inner_state": p.get("inner_state"),
                        "match_score": p.get("match_score"),
                    }
                )
        elif e.get("is_present") and e.get("mood"):
            # eski format fallback
            by_person["Noma'lum"].append(
                {
                    "timestamp": e.get("timestamp"),
                    "mood": e.get("mood"),
                    "confidence": e.get("confidence"),
                    "body_cues": e.get("body_cues") or [],
                    "inner_state": None,
                    "match_score": None,
                }
            )

    total_samples = max(len(frame_events), 1)
    present_ratio = any_present / total_samples
    present_sec = round(duration * present_ratio, 1)
    absent_sec = round(duration - present_sec, 1)

    # global mood (barcha odamlar birlashtirilgan)
    mood_counter: Counter[str] = Counter()
    for samples in by_person.values():
        for s in samples:
            if s.get("mood"):
                mood_counter[s["mood"]] += 1
    mood_total = sum(mood_counter.values()) or 1
    mood_share = {
        k: {
            "count": v,
            "percent": round(100.0 * v / mood_total, 1),
            "approx_seconds": round(duration * present_ratio * (v / mood_total), 1),
            "label_uz": MOOD_UZ.get(k, k),
        }
        for k, v in mood_counter.most_common()
    }

    people_reports = []
    for pid, samples in sorted(by_person.items(), key=lambda x: (-len(x[1]), x[0])):
        # approx_present_sec: person frames / all frames * duration
        pr = len(samples) / total_samples
        stats = _person_stats(pid, samples, duration, gaps)
        stats["approx_present_sec"] = round(duration * pr, 1)
        stats["present_percent_of_session"] = round(100 * pr, 1)
        people_reports.append(stats)

    dominant_mood = mood_counter.most_common(1)[0][0] if mood_counter else "neutral"
    names = [p["person_id"] for p in people_reports]
    summary = (
        f"Sessiya: kadrda ~{present_ratio*100:.0f}%. "
        f"Markazda kuzatilgan shaxslar: {', '.join(names) if names else 'yoʻq'}. "
        f"Umumiy asosiy kayfiyat: {MOOD_UZ.get(dominant_mood, dominant_mood)}. "
    )
    if utterances:
        top_topic = topic_counter.most_common(1)[0][0] if topic_counter else "umumiy"
        summary += f"Gapirishlar: {len(utterances)}. Mavzu: {top_topic}."
    else:
        summary += "Nutq qayd etilmadi yoki STT o'chirilgan."

    advice = "Har bir shaxs uchun alohida bo'limga qarang. Bu tibbiy tashxis emas — Pease proxy klasterlari."

    return {
        "session_id": session.get("session_id"),
        "start_time": session.get("start_time"),
        "end_time": session.get("end_time"),
        "duration_sec": duration,
        "duration_min": round(duration / 60.0, 2),
        "presence": {
            "present_sec": present_sec,
            "absent_sec": absent_sec,
            "present_percent": round(100 * present_ratio, 1),
            "left_count": len(gaps),
            "gaps": gaps,
        },
        "people": people_reports,
        "people_count": len(people_reports),
        "mood_share": mood_share,
        "body_language_top": people_reports[0]["body_language_top"] if people_reports else [],
        "speech": {
            "utterance_count": len(utterances),
            "topics": [{"label": k, "count": v} for k, v in topic_counter.most_common()],
            "utterances": utterances,
        },
        "summary": summary,
        "advice": advice,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Sessiya hisoboti — {report.get('session_id')}",
        "",
        f"- Boshlanish: {report.get('start_time')}",
        f"- Tugash: {report.get('end_time')}",
        f"- Davomiylik: {report.get('duration_min')} daqiqa ({report.get('duration_sec')} s)",
        f"- Kuzatilgan shaxslar: {report.get('people_count', 0)}",
        "",
        "## Umumiy presence",
        f"- Kadrda: {report['presence']['present_sec']} s ({report['presence']['present_percent']}%)",
        f"- Kadrdan tashqari: {report['presence']['absent_sec']} s",
        f"- Chiqishlar: {report['presence']['left_count']}",
        "",
        "## Umumiy kayfiyat",
    ]
    for _mood, info in (report.get("mood_share") or {}).items():
        lines.append(f"- {info['label_uz']}: {info['percent']}% (~{info['approx_seconds']} s)")

    for person in report.get("people") or []:
        lines += [
            "",
            f"## Shaxs: {person.get('display_name') or person.get('person_id')}",
            f"- Sessiyada ko'rinish: ~{person.get('present_percent_of_session')}% ({person.get('approx_present_sec')} s)",
            f"- Asosiy kayfiyat: {person.get('dominant_mood_uz')}",
            f"- Ichki holat: {person.get('inner_state')}",
            f"- Kadrdan chiqish: {person.get('left_count')}",
            "",
            "### Kayfiyat ulushi",
        ]
        for _m, info in (person.get("mood_share") or {}).items():
            lines.append(f"- {info['label_uz']}: {info['percent']}%")
        lines += ["", "### Tana tili / yuz belgilari"]
        for c in person.get("body_language_top") or []:
            lines.append(f"- {c['label_uz']} × {c['count']}")
        lines += ["", "### Xulosa", person.get("summary") or "", "", "### Tavsiya", person.get("advice") or ""]

    lines += ["", "## Nutq / mavzu"]
    speech = report.get("speech") or {}
    lines.append(f"- Utterance: {speech.get('utterance_count', 0)}")
    for t in speech.get("topics") or []:
        lines.append(f"- Mavzu: {t['label']} × {t['count']}")
    for u in speech.get("utterances") or []:
        lines.append(f"- [{u.get('started_at')}] {u.get('text')}")
        topic = u.get("topic") or {}
        if topic.get("summary"):
            lines.append(f"  - Tahlil: {topic['summary']}")
    lines += ["", "## Umumiy xulosa", report.get("summary") or "", "", "## Eslatma", report.get("advice") or "", ""]
    return "\n".join(lines)


def save_report(report: dict[str, Any], reports_dir: str | Path) -> dict[str, str]:
    reports_dir = Path(reports_dir)
    reports_dir.mkdir(parents=True, exist_ok=True)
    sid = report.get("session_id") or "session"
    json_path = reports_dir / f"{sid}.json"
    md_path = reports_dir / f"{sid}.md"
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    return {"json": str(json_path), "markdown": str(md_path)}
