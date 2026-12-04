# EduVision / Smart Classroom — ikki TZ birlashtirilgan xarita

O‘rganilgan hujjatlar:
1. **Qisqa TZ** — Smart Classroom & Presence/Mood AI System (MVP-First)
2. **PDF taqdimot TZ** — EduVision AI himoyasi (21 slayd, 28.11.2026)

---

## 1. Bir qarashda farq

| | Qisqa TZ (hozir quriladi) | PDF / Enterprise TZ (katta maqsad) |
|---|---|---|
| Nom | Smart Classroom & Presence/Mood AI | EduVision AI |
| Boshlash | **USB mini-kamera**, 1 foydalanuvchi | 100 kishilik zal, 2×4K, Edge GPU |
| Forma | Lokal Python desktop | Multi-tenant SaaS + Next.js + HEMIS |
| Maqsad | Presence + mood log + hisobot | Davomat + emotsiya + STT/LLM + psixolog |
| Audio | `audio_ai` interfeys (bo‘sh) | Petlichka + Whisper + sillabus RAG |
| Baza | Lokal JSON/MD | PostgreSQL + pgvector + TimescaleDB |
| Byudjet | Kompyuter + USB kamera | 85 mln so‘m pilot |
| Muddat mantiqi | MVP → Scale | 6 oy JizPI → viloyat → respublika |

**Bog‘lanish:** Qisqa TZ — PDF dagi 1-yilning «1–2 oy MVP» qismini **haqiqiy dasturiy birinchi qadam** qilib beradi. Katta zalni bir kunda qurmasdan, avval bitta odam + USB kamera bilan arxitektura chiniqtiriladi.

---

## 2. Qisqa TZ — to‘liq o‘zlashtirish

### 2.1 Mahsulot maqsadi
- Dars/sessiyada **ishtirok (presence)**
- Yuzdan **kayfiyat/holat dinamikasi (mood)**
- Keyin: ustoz nutqi + talaba holatini bog‘lab tahlil
- Yakunda: tushunarli **hisobot + tavsiya**

### 2.2 Ikki bosqich

**1-bosqich — Personal Mini-Camera MVP**
- USB webcam
- Bitta foydalanuvchi
- Lokal ilova (web emas)
- Start/Stop sessiya
- Presence + mood smoothing + report

**2-bosqich — Full Auditorium & Teacher AI**
- RTSP IP kameralar (masalan Hikvision 6MP kirishda)
- Yuz embedding bazasi + yo‘qlama
- Ustoz mikrofoni → STT → LLM
- PostgreSQL + dashboard

### 2.3 Majburiy modullar (kod struktura)

```
camera/           # USB endi; keyin RTSP
presence_mood/    # borlik + yuz + kayfiyat
session_logger/   # vaqt bo'yicha eventlar
reporter/         # JSON + Markdown + UI
audio_ai/         # 2-bosqich interfeys (hozir stub)
```

**Shart:** bitta katta fayl emas. UI va AI alohida thread/worker.

### 2.4 MVP funksional talablar

| # | Talab | Qabul mezon |
|---|---|---|
| 3.1 | Start/Stop, session_id, start/end, duration | Sessiya ochiladi/yopiladi |
| 3.2 | Presence; N soniya yo‘q → «Kadrdan chiqdi»; qaytish logi | Vaqt belgilari to‘g‘ri |
| 3.3 | Mood + smoothing window; log: session_id, ts, is_present, mood, confidence | Kayfiyat vaqt bo‘yicha |
| 3.4 | Avto hisobot: davomiylik, presence %, chiqishlar, mood %, dinamika, xulosa/tavsiya | JSON + MD fayl |

### 2.5 Mood yorliqlari (qisqa TZ)
- neytral/xotirjam
- diqqatli/faol
- charchagan/loqayd
- ijobiy/mamnun
- stress/norozi

*(PDF da: focused, neutral, fatigued, stressed, depressed, angry — keyinroq moslashtiriladi.)*

### 2.6 Nofunksional
- Kamera uzilsa — qulamasin, log + qayta ulanish
- Testda video/hisobot **lokal**
- Keyin: yuz/ovoz xavfsiz saqlash

### 2.7 Deliverables
- README + config
- Ishlaydigan MVP
- 15–30 daq real test log + hisobot
- Scale uchun modul interfeyslari tayyor

---

## 3. PDF TZ — to‘liq o‘zlashtirish (qisqa)

### 3.1 Muammo
- Yo‘qlama 7–10 daq/dars
- Soxta davomat
- Stress psixologga yetmaydi
- Sillabus obyektiv o‘lchanmaydi

### 3.2 Yechim (3 modul)
1. **Ko‘rish:** 2×4K, YOLOv8-Face + InsightFace, anti-spoof, o‘qituvchi kirib-chiqish, emotsiya
2. **Eshitish:** petlichka → Whisper → sillabus RAG → konspekt/test
3. **Uzatish:** HEMIS + Telegram

### 3.3 Arxitektura
- Edge: video ichkarida
- Cloud/core: ~10 KB JSON
- Multi-tenant SaaS
- Psix alert: 3 kun ketma-ket yoki 5+ darsda stress≥70% — faqat psixolog/tyutor

### 3.4 Pilot iqtisod
- 85 mln so‘m (5 zal + 1 Edge)
- JizPI 9 000 → viloyat → respublika

### 3.5 1-yil (PDF) ichida MVP o‘rni
- Oy 1–2: 1 zal + MVP
- **Qisqa TZ aynan shu «MVP» ni USB bilan oldindan isbotlaydi**

---

## 4. Ikki TZ qanday birlashadi (roadmap)

```
[Qisqa TZ MVP]
  USB kamera
  presence_mood
  session_logger
  reporter
  audio_ai (stub)
        │
        ▼ interfeys o'zgarmaydi
[Scale A]
  camera: USB → RTSP Hikvision
  presence_mood: 1 yuz → N yuz + embedding DB
        │
        ▼
[Scale B = PDF Modul 1+2]
  kirish kamera yo'qlama
  zal kameralari
  teacher mic → audio_ai real
  PostgreSQL + dashboard
        │
        ▼
[EduVision Enterprise = PDF to'liq]
  Edge GPU, HEMIS, multi-tenant, psixolog kabineti
```

**Muhim dasturiy qoida (qisqa TZ dan):**  
`camera` moduli abstraksiya bo‘lsin: `get_frame()` USB yoki RTSP dan — UI/reporter qayta yozilmasin.

---

## 5. Mood mapping (MVP → PDF → Tana tili)

| Qisqa TZ mood | PDF emotion | Tana tili signallar (katalog) |
|---|---|---|
| diqqatli/faol | focused | head_tilt, torso_to_board, evaluation |
| neytral/xotirjam | neutral | head_neutral |
| charchagan/loqayd | fatigued | hand_propping, chin_down, eye_closure |
| ijobiy/mamnun | (positive) | open cluster (MVP da yuz asosida) |
| stress/norozi | stressed / angry | mouth_cover, neck_scratch, arm_cross… |
| — | depressed | persistent head_down + withdrawn (faqat 2-bosqich + etika) |

MVP da hali tana pozasi yo‘q — faqat yuz. Lekin `presence_mood` API si keyin posture feature qo‘shishga ochiq bo‘lishi kerak.

---

## 6. Hikvision o‘rni (ikkala TZ ga)

| Model / vazifa | Qisqa TZ | PDF |
|---|---|---|
| USB mini-kamera | **MVP asosiy** | — |
| DS-2CD2443G0E 4MP cube | Lab/RTSP sinov | Asosiy zal uchun zaif |
| DS-2CD2463G2-I 6MP (qisqa TZ misol) | Scale kirish yo‘qlama | Yaxshi kandidat |
| 2×4K/8MP burchak | Keyinroq | PDF Modul 1 asosiy |

---

## 7. Acceptance — dasturchi checklist (MVP)

- [ ] Start → kadr oqadi → Stop
- [ ] Kadrdan chiqish/qaytish vaqt bilan log
- [ ] Mood smoothing ishlaydi (bir kadr shovqini yo‘q)
- [ ] Hisobot ekranda + `report.json` + `report.md`
- [ ] Modullar alohida; `audio_ai` stub bor
- [ ] Config: camera_id, frame_interval, absence_N_sec, mood_window
- [ ] 15–30 daq real test namunasi papkada
- [ ] Kamera uzilganda crash yo‘q

---

## 8. Xulosa (o‘zlashtirilgan pozitsiya)

1. **PDF** — nima uchun kerak, kimga sotiladi, 100 kishi, Edge, etika, 5 yil.  
2. **Qisqa TZ** — ertaga nima kodlanadi: USB + presence + mood + report.  
3. Ikkalasi zid emas: qisqa TZ = PDF ning amaliy 0-bosqichi.  
4. Kod shartlari: modulli, thread ajratilgan, RTSP/audio ga tayyor interfeys.  
5. Keyingi ish: shu qisqa TZ bo‘yicha loyiha skeleti (`camera`, `presence_mood`, `session_logger`, `reporter`, `audio_ai`) yaratish.
