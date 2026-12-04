"""
Yuz emotsiyasi klasterlari — foydalanuvchi o'zbekcha ta'riflari + Pease.
Proxy: YuNet landmarks + ROI (to'liq mesh emas).
"""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np


# Kod → UI/hisobotda ko'rinadigan o'zbekcha ichki holat
MOOD_INNER = {
    "happy": "xursand / mamnun — qiziqish yoki ijobiy reaksiya",
    "sad": "qayg'u / xafa — lab past, ichki qosh, nigoh past",
    "neutral": "neytral / xotirjam — oddiy tinglash",
    "angry": "jahldor / norozi — qiyinchilik yoki asabiylik",
    "surprise": "hayron / hayrat — kutilmagan ma'lumot",
    "fear": "qo'rquv / xavotir — ko'z tarang, qosh ko'tarilib yaqin",
    "disgust": "jirkanish — burun burishadi, yuqori lab ko'tariladi",
    "focused": "diqqatli / ishchi — nigoh barqaror",
    "fatigued": "charchagan / loqayd — qovoq og'ir, nigoh tarqoq",
    "positive": "ijobiy / faol — tabassum, jonli mimika",
    "stressed": "stress / qiynalgan — qosh chimirilishi, yuz tarang",
    "withdrawn": "yopiq / ichki zo'riqish — lab siqilgan",
    "absent": "kadrda yo'q",
}

MOOD_UZ_SHORT = {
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


def score_emotions(
    *,
    face_gray: np.ndarray,
    face_bgr: np.ndarray,
    fw: int,
    fh: int,
    landmarks: dict | None,
    det_score: float,
    offset_x: float,
    offset_y: float,
    cues: list[str],
) -> tuple[dict[str, float], list[str], dict[str, Any]]:
    flags: dict[str, Any] = {
        "eye_open": True,
        "eyes_wide": False,
        "mouth_active": False,
        "mouth_open": False,
        "mouth_corners_up": False,
        "mouth_corners_down": False,
        "brows_drawn": False,
        "brows_raised": False,
        "brows_inner_up": False,
        "upper_lip_raised": False,
        "nose_wrinkle": False,
        "nostril_flare": False,
        "lids_tense": False,
        "lids_heavy": False,
        "compressed_lips": False,
        "head_tilt": False,
        "teeth_show": False,
        "crow_feet": False,
    }
    extra: list[str] = []

    mouth = face_gray[int(fh * 0.62) : int(fh * 0.92), int(fw * 0.25) : int(fw * 0.75)]
    brow = face_gray[int(fh * 0.08) : int(fh * 0.32), int(fw * 0.15) : int(fw * 0.85)]
    glabella = face_gray[int(fh * 0.12) : int(fh * 0.30), int(fw * 0.35) : int(fw * 0.65)]
    nose_bridge = face_gray[int(fh * 0.28) : int(fh * 0.48), int(fw * 0.35) : int(fw * 0.65)]
    upper_lip = face_gray[int(fh * 0.55) : int(fh * 0.70), int(fw * 0.30) : int(fw * 0.70)]
    lower_lid_band = face_gray[int(fh * 0.38) : int(fh * 0.48), int(fw * 0.20) : int(fw * 0.80)]
    eye_corner_l = face_gray[int(fh * 0.28) : int(fh * 0.42), int(fw * 0.05) : int(fw * 0.22)]
    eye_corner_r = face_gray[int(fh * 0.28) : int(fh * 0.42), int(fw * 0.78) : int(fw * 0.95)]
    cheek_l = face_gray[int(fh * 0.40) : int(fh * 0.65), int(fw * 0.05) : int(fw * 0.28)]
    cheek_r = face_gray[int(fh * 0.40) : int(fh * 0.65), int(fw * 0.72) : int(fw * 0.95)]

    mouth_std = float(np.std(mouth)) if mouth.size else 0.0
    brow_mean = float(np.mean(brow)) if brow.size else 128.0
    brow_std = float(np.std(brow)) if brow.size else 0.0
    face_mean = float(np.mean(face_gray)) if face_gray.size else 128.0
    glabella_std = float(np.std(glabella)) if glabella.size else 0.0
    nose_std = float(np.std(nose_bridge)) if nose_bridge.size else 0.0
    upper_lip_mean = float(np.mean(upper_lip)) if upper_lip.size else 128.0
    lid_std = float(np.std(lower_lid_band)) if lower_lid_band.size else 0.0
    lid_mean = float(np.mean(lower_lid_band)) if lower_lid_band.size else 128.0
    crow_std = 0.0
    if eye_corner_l.size and eye_corner_r.size:
        crow_std = (float(np.std(eye_corner_l)) + float(np.std(eye_corner_r))) / 2

    redness = 0.0
    if face_bgr.size:
        _b, g, r = cv2.split(face_bgr)
        redness = float(np.mean(r) - np.mean(g))

    cheek_asym = 0.0
    if cheek_l.size and cheek_r.size:
        cheek_asym = abs(float(np.mean(cheek_l)) - float(np.mean(cheek_r)))
        if cheek_asym > 18:
            extra.append("face_asymmetry")

    if landmarks:
        re = landmarks["right_eye"]
        le = landmarks["left_eye"]
        nose = landmarks["nose"]
        rm = landmarks["right_mouth"]
        lm = landmarks["left_mouth"]
        eye_mid_y = (re[1] + le[1]) / 2
        mouth_mid_y = (rm[1] + lm[1]) / 2
        mouth_width = abs(rm[0] - lm[0]) / max(fw, 1)
        eye_dist = abs(le[0] - re[0]) / max(fw, 1)
        # ko'z vertikal tarqalishi — keng ochiq / og'ir qovoq proxy
        eye_height_proxy = abs((re[1] + le[1]) / 2 - nose[1]) / max(fh, 1)

        if nose[1] - eye_mid_y > fh * 0.45:
            extra.append("head_tilted_forward")
            flags["head_tilt"] = True
        if abs(re[1] - le[1]) / max(fh, 1) > 0.06:
            extra.append("head_tilt_side")
            flags["head_tilt"] = True

        if mouth_width > 0.30:
            flags["mouth_active"] = True
            flags["mouth_open"] = True
            extra.append("mouth_open")
        elif mouth_width > 0.26:
            flags["mouth_active"] = True
            extra.append("mouth_active")
        elif mouth_width < 0.18:
            flags["compressed_lips"] = True
            extra.append("lips_compressed")

        # --- Lab burchaklari (yuqori vs past) ---
        # Og'iz markazining burn/ko'zga nisbati + og'iz kengligi
        mouth_drop = (mouth_mid_y - eye_mid_y) / max(fh, 1)
        corner_asym = abs(rm[1] - lm[1]) / max(fh, 1)

        # Xursand: lab burchaklari yuqoriga — faqat aniq tabassum
        if (
            mouth_width > 0.26
            and mouth_drop < 0.34
            and mouth_std > 22
            and not flags["compressed_lips"]
        ):
            flags["mouth_corners_up"] = True
            extra.append("mouth_corners_up")

        # Xafa/qayg'u: lab burchaklari pastga (yumshoqroq chegara)
        if mouth_drop > 0.32 and mouth_width < 0.30 and corner_asym < 0.06:
            flags["mouth_corners_down"] = True
            extra.append("mouth_corners_down")
        # Tor og'iz + past nigoh ham xafa proxy
        if mouth_width < 0.22 and mouth_drop > 0.30 and mouth_std < 20:
            flags["mouth_corners_down"] = True
            if "mouth_corners_down" not in extra:
                extra.append("mouth_corners_down")

        # Pastki lab biroz oldinga / ko'tarilgan (qayg'u rasmida)
        lower_lip_band = face_gray[int(fh * 0.72) : int(fh * 0.88), int(fw * 0.30) : int(fw * 0.70)]
        if lower_lip_band.size:
            ll_mean = float(np.mean(lower_lip_band))
            if ll_mean > face_mean + 6 and flags["mouth_corners_down"]:
                extra.append("lower_lip_raised_pout")

        if eye_dist < 0.18:
            flags["eye_open"] = False
            extra.append("eyes_not_visible")
        else:
            extra.append("eyes_open")

        # Hayron: ko'zlar keng + qosh yuqori proxy
        if eye_dist > 0.30 and eye_height_proxy > 0.22:
            flags["eyes_wide"] = True
            extra.append("eyes_wide")
        if brow_mean > face_mean + 6 and eye_dist > 0.26:
            flags["brows_raised"] = True
            extra.append("brows_raised")

        # Charchoq: qovoq og'ir
        if eye_height_proxy < 0.16 and lid_mean < face_mean - 5:
            flags["lids_heavy"] = True
            extra.append("lids_heavy")

        # Jahl: qoshlar yaqin + glabella
        if eye_dist < 0.20 and flags["eye_open"] and glabella_std > 30:
            flags["brows_drawn"] = True
            extra.append("brows_drawn")

        # Qayg'u: ichki qosh ko'tarilishi / yaqinlashishi
        # (glabella o'zgarishi + qosh zonasi ochiqroq yoki lab past)
        if glabella_std > 26 and (flags["mouth_corners_down"] or brow_mean > face_mean - 4):
            flags["brows_inner_up"] = True
            extra.append("inner_brow_raise_proxy")
        if glabella_std > 28 and eye_dist < 0.26 and not flags["brows_drawn"]:
            flags["brows_inner_up"] = True
            if "inner_brow_raise_proxy" not in extra:
                extra.append("inner_brow_raise_proxy")

        # Qo'rquv: qosh ko'tarilgan + yaqinlashgan + ko'z tarang ochiq
        if flags["brows_raised"] and eye_dist < 0.28 and flags["eyes_wide"]:
            extra.append("fear_brow_proxy")
        if flags["eyes_wide"] and glabella_std > 24 and not flags["mouth_corners_up"]:
            extra.append("fear_brow_proxy")
        # Yuz tarangligi (stress/qo'rquv)
        if redness > 12 and flags["compressed_lips"]:
            extra.append("face_tension_stress")

        lip_to_nose = (mouth_mid_y - nose[1]) / max(fh, 1)
        if lip_to_nose < 0.18 and mouth_std > 22 and not flags["mouth_corners_down"]:
            flags["upper_lip_raised"] = True
            extra.append("upper_lip_raised")
        if mouth_std > 32 and mouth_width > 0.22:
            flags["teeth_show"] = True
            extra.append("teeth_visible_proxy")
    else:
        extra.append("eyes_open")

    if crow_std > 28 and flags.get("mouth_corners_up"):
        flags["crow_feet"] = True
        extra.append("crow_feet")  # ko'z atrofida ajin — xursand

    if glabella_std > 38:
        extra.append("glabella_wrinkle")
        if brow_std > 30:
            flags["brows_drawn"] = True
            if "brows_drawn" not in extra:
                extra.append("brows_drawn")
    if nose_std > 36:
        flags["nose_wrinkle"] = True
        extra.append("nose_wrinkle")
    if lid_std > 34:
        flags["lids_tense"] = True
        extra.append("lower_lids_tense")
    if redness > 20:
        flags["nostril_flare"] = True
        extra.append("face_tension_proxy")
    if brow_mean < face_mean - 16 or brow_std > 40:
        extra.append("brow_darker")
    if upper_lip_mean > face_mean + 12 and mouth_std > 26:
        flags["upper_lip_raised"] = True
        if "upper_lip_raised" not in extra:
            extra.append("upper_lip_raised")

    scores = {
        "neutral": 0.18,
        "focused": 0.14 + 0.07 * det_score,
        "fatigued": 0.06,
        "positive": 0.05,
        "happy": 0.05,
        "stressed": 0.06,
        "sad": 0.05,
        "angry": 0.05,
        "surprise": 0.04,
        "fear": 0.04,
        "disgust": 0.04,
        "withdrawn": 0.04,
    }

    # Diqqatli
    if abs(offset_x) < 0.2 and flags["eye_open"] and "head_neutral" in cues and not flags["mouth_corners_down"]:
        scores["focused"] += 0.28
    # Charchagan
    if offset_y > 0.22 or flags["head_tilt"] or flags["lids_heavy"] or not flags["eye_open"]:
        scores["fatigued"] += 0.28
        scores["sad"] += 0.08
    if abs(offset_x) > 0.28:
        scores["fatigued"] += 0.08
        scores["withdrawn"] += 0.10

    # Xursand / Ijobiy — faqat aniq tabassum (yolg'iz mouth_active yetarli emas)
    happy_hits = 0
    if flags["mouth_corners_up"]:
        happy_hits += 1
        scores["happy"] += 0.26
        scores["positive"] += 0.16
    if flags["crow_feet"]:
        happy_hits += 1
        scores["happy"] += 0.16
    if flags["mouth_corners_up"] and flags["mouth_active"] and mouth_std > 24:
        happy_hits += 1
        scores["happy"] += 0.10
        scores["positive"] += 0.10
    if happy_hits >= 2:
        scores["happy"] += 0.14
        extra.append("happy_cluster")
    elif happy_hits == 1:
        scores["happy"] *= 0.75

    # ========== Jahldor / Norozi ==========
    anger_hits = 0
    if flags["brows_drawn"]:
        anger_hits += 1
        scores["angry"] += 0.20
    if "glabella_wrinkle" in extra or "brow_darker" in extra:
        anger_hits += 1
        scores["angry"] += 0.14
    if flags["lids_tense"]:
        anger_hits += 1
        scores["angry"] += 0.10
    if flags["compressed_lips"] and redness > 12:
        anger_hits += 1
        scores["angry"] += 0.12
    if flags["nostril_flare"] or redness > 18:
        anger_hits += 1
        scores["angry"] += 0.12
        scores["stressed"] += 0.08
    if anger_hits >= 2:
        scores["angry"] += 0.18
        extra.append("anger_cluster")
    if anger_hits >= 3:
        scores["angry"] += 0.16
        extra.append("jahl_strong")
    elif anger_hits == 1:
        scores["angry"] *= 0.65

    # ========== Qayg'u / Xafa ==========
    sad_hits = 0
    if flags["mouth_corners_down"]:
        sad_hits += 2
        scores["sad"] += 0.36
        scores["happy"] -= 0.25
        scores["positive"] -= 0.20
        scores["focused"] -= 0.10
    if flags["brows_inner_up"] or "inner_brow_raise_proxy" in extra:
        sad_hits += 1
        scores["sad"] += 0.22
    if offset_y > 0.12:
        sad_hits += 1
        scores["sad"] += 0.14
        extra.append("gaze_down_sad")
    if flags["lids_heavy"] or flags["lids_tense"]:
        sad_hits += 1
        scores["sad"] += 0.12
    if "lower_lip_raised_pout" in extra:
        sad_hits += 1
        scores["sad"] += 0.14
    if flags["compressed_lips"] and offset_y > 0.10:
        sad_hits += 1
        scores["sad"] += 0.10
    if sad_hits >= 2:
        scores["sad"] += 0.22
        scores["happy"] = max(0.0, scores["happy"] - 0.2)
        extra.append("sadness_cluster")
    if sad_hits >= 3:
        scores["sad"] += 0.18
        extra.append("qaygu_strong")
    elif flags["mouth_corners_down"]:
        scores["sad"] += 0.12
        extra.append("xafa_proxy")

    # ========== Hayron / Hayrat ==========
    surprise_hits = 0
    if flags["brows_raised"]:
        surprise_hits += 1
        scores["surprise"] += 0.20
    if flags["eyes_wide"]:
        surprise_hits += 1
        scores["surprise"] += 0.20
    if flags["mouth_open"] and not flags["mouth_corners_down"] and not flags["mouth_corners_up"]:
        surprise_hits += 1
        scores["surprise"] += 0.16
    if brow_mean > face_mean + 4 and flags["eye_open"]:
        surprise_hits += 1
        scores["surprise"] += 0.08
    if surprise_hits >= 2:
        scores["surprise"] += 0.24
        extra.append("surprise_cluster")
    if surprise_hits >= 3:
        scores["surprise"] += 0.14
        extra.append("hayron_strong")
    elif surprise_hits == 1:
        scores["surprise"] *= 0.55

    # ========== Qo'rquv / Xavotir ==========
    # qosh ko'tarilib yaqin + ko'z tarang + yuz tarangligi (xursand emas)
    fear_hits = 0
    if "fear_brow_proxy" in extra:
        fear_hits += 2
        scores["fear"] += 0.28
    if flags["eyes_wide"]:
        fear_hits += 1
        scores["fear"] += 0.16
    if flags["brows_raised"] and not flags["mouth_corners_up"]:
        fear_hits += 1
        scores["fear"] += 0.14
    if flags["compressed_lips"] and flags["eyes_wide"]:
        fear_hits += 1
        scores["fear"] += 0.14
    if redness > 12 and flags["eyes_wide"]:
        fear_hits += 1
        scores["fear"] += 0.12
    if "face_tension_stress" in extra:
        fear_hits += 1
        scores["fear"] += 0.10
        scores["stressed"] += 0.12
    # qo'rquv != hayron: agar lab ochiq tabassum bo'lsa fear pasayadi
    if flags["mouth_corners_up"]:
        scores["fear"] *= 0.4
        fear_hits = max(0, fear_hits - 1)
    if fear_hits >= 2:
        scores["fear"] += 0.22
        scores["focused"] -= 0.08
        extra.append("fear_cluster")
    if fear_hits >= 3:
        scores["fear"] += 0.16
        extra.append("qorquv_strong")
    elif fear_hits == 1:
        scores["fear"] *= 0.7

    # ========== Jirkanish ==========
    disgust_hits = 0
    if flags["nose_wrinkle"]:
        disgust_hits += 2
        scores["disgust"] += 0.30
    if flags["upper_lip_raised"]:
        disgust_hits += 1
        scores["disgust"] += 0.24
    if flags["brows_drawn"] and flags["nose_wrinkle"]:
        disgust_hits += 1
        scores["disgust"] += 0.14
    if flags["teeth_show"] and flags["upper_lip_raised"]:
        disgust_hits += 1
        scores["disgust"] += 0.12
    if flags["lids_tense"] and flags["nose_wrinkle"]:
        disgust_hits += 1
        scores["disgust"] += 0.10
    if disgust_hits >= 2:
        scores["disgust"] += 0.20
        extra.append("disgust_cluster")
    if disgust_hits >= 3:
        scores["disgust"] += 0.14
        extra.append("jirkanish_strong")
    elif disgust_hits == 1:
        scores["disgust"] *= 0.7

    # ========== Stress / Qiynalgan ==========
    # qosh chimirilishi, lab siqilgan, yuz tarang, uyg'un emas signallar
    stress_hits = 0
    if "glabella_wrinkle" in extra and not flags["mouth_corners_up"]:
        stress_hits += 1
        scores["stressed"] += 0.22
    if flags["compressed_lips"]:
        stress_hits += 1
        scores["stressed"] += 0.16
        scores["withdrawn"] += 0.10
    if "face_tension_proxy" in extra or "face_tension_stress" in extra or redness > 14:
        stress_hits += 1
        scores["stressed"] += 0.16
    if "brow_darker" in extra and not flags["mouth_corners_up"]:
        stress_hits += 1
        scores["stressed"] += 0.12
    if flags["brows_drawn"] and not flags["nostril_flare"]:
        stress_hits += 1
        scores["stressed"] += 0.10
    if abs(offset_x) > 0.22 and flags["eye_open"]:
        stress_hits += 1
        scores["stressed"] += 0.08
        scores["withdrawn"] += 0.08
    if "head_tilt_side" in extra and flags["compressed_lips"]:
        stress_hits += 1
        scores["stressed"] += 0.10
        scores["withdrawn"] += 0.12
        extra.append("self_holding")
    if cheek_asym > 18 and not flags["mouth_corners_up"]:
        stress_hits += 1
        scores["stressed"] += 0.08
    if stress_hits >= 2:
        scores["stressed"] += 0.20
        scores["focused"] -= 0.10
        extra.append("stress_cluster")
    if stress_hits >= 3:
        scores["stressed"] += 0.16
        extra.append("stress_strong")
    elif stress_hits == 1:
        scores["stressed"] *= 0.75

    # ========== Charchagan (qo'shimcha) ==========
    fatigue_hits = 0
    if flags["lids_heavy"]:
        fatigue_hits += 1
        scores["fatigued"] += 0.16
    if offset_y > 0.18:
        fatigue_hits += 1
        scores["fatigued"] += 0.12
    if flags["head_tilt"] and not flags["eyes_wide"]:
        fatigue_hits += 1
        scores["fatigued"] += 0.10
    if fatigue_hits >= 2:
        scores["fatigued"] += 0.14
        extra.append("fatigue_cluster")

    if cheek_asym > 18 and flags["mouth_corners_down"]:
        scores["sad"] += 0.08

    # Pease uyg'unlik
    if flags["mouth_corners_up"] and (offset_y > 0.22 or flags["mouth_corners_down"]):
        scores["happy"] -= 0.20
        scores["positive"] -= 0.15
        scores["stressed"] += 0.18
        stress_hits += 1
        extra.append("incongruent_signals")

    return scores, extra, flags
