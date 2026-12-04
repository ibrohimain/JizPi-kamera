from __future__ import annotations

import re
from collections import Counter
from typing import Any

# Oddiy mavzu lug'ati (o'zbek/ingliz/rus kalit so'zlar) — LLM siz MVP
TOPIC_LEXICON: dict[str, list[str]] = {
    "ta'lim_dars": [
        "dars", "mavzu", "sillabus", "talaba", "o'qituvchi", "lecture", "lesson",
        "homework", "vazifa", "imtihon", "test", "konspekt", "fan",
    ],
    "texnologiya_ai": [
        "ai", "sun'iy", "intellekt", "kamera", "model", "python", "algoritm",
        "machine", "learning", "neural", "vision", "dataset", "gpu", "server",
    ],
    "loyiha_biznes": [
        "loyiha", "mvp", "byudjet", "startup", "mijoz", "bozor", "product",
        "pilot", "roadmap", "investor", "sotuv", "shartnoma",
    ],
    "psixologiya_kayfiyat": [
        "kayfiyat", "stress", "diqqat", "charchoq", "emotsiya", "mood",
        "focus", "anxiety", "psixolog", "holat",
    ],
    "tashkiliy": [
        "uchrashuv", "jadval", "deadline", "meeting", "rejа", "reja", "vaqt",
        "task", "sprint", "jira",
    ],
}


def analyze_topic(text: str) -> dict[str, Any]:
    raw = (text or "").strip()
    if not raw:
        return {
            "label": "empty",
            "confidence": 0.0,
            "keywords": [],
            "summary": "Matn yo'q",
        }
    tokens = re.findall(r"[A-Za-zА-Яа-яЁёЎўҚқҒғҲҳʼ''ʻ`\-]{3,}", raw.lower())
    # o'zbek apostrof variants
    norm = []
    for t in tokens:
        t2 = t.replace("ʻ", "'").replace("'", "'").replace("`", "'")
        norm.append(t2)
    counts = Counter(norm)
    scores: dict[str, float] = {}
    hit_words: dict[str, list[str]] = {}
    for topic, words in TOPIC_LEXICON.items():
        hits = []
        score = 0.0
        for w in words:
            w = w.lower()
            c = sum(v for k, v in counts.items() if w in k or k in w)
            if c:
                hits.append(w)
                score += c
        scores[topic] = score
        hit_words[topic] = hits

    best = max(scores, key=scores.get) if scores else "general"
    best_score = scores.get(best, 0.0)
    if best_score <= 0:
        best = "general"
        conf = 0.3
        summary = f"Umumiy suhbat. Qisqa matn: «{raw[:160]}»"
        keywords = [w for w, _ in counts.most_common(5)]
    else:
        total = sum(scores.values()) or 1.0
        conf = min(0.95, best_score / total)
        keywords = hit_words.get(best, [])[:6]
        summary = (
            f"Mavzu: {best.replace('_', ' ')}. "
            f"Kalit so'zlar: {', '.join(keywords) or '—'}. "
            f"Asosiy gap: «{raw[:180]}»"
        )

    return {
        "label": best,
        "confidence": round(float(conf), 3),
        "keywords": keywords,
        "summary": summary,
        "scores": {k: round(v, 2) for k, v in scores.items()},
    }
