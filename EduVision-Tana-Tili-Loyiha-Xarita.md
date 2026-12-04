# EduVision AI × Allan Piz «Tana tili» — to‘liq o‘zlashtirish xaritasi

Manba: Allan Piz, *Tana tili*, Toshkent: G‘afur G‘ulom, 2015 (200 bet).  
Mashina o‘qiladigan katalog: `EduVision-Tana-Tili-Katalog.json` (95 signal, 8 asosiy qoida).

---

## 1. Kitobning loyiha uchun oltin qoidalari

| # | Qoida | EduVision da qanday ishlatiladi |
|---|---|---|
| R1 | Bitta belgi ≠ hukm. Majmu kerak | Alert faqat multi-signal + vaqt oynasi bilan |
| R2 | So‘z va tana zid bo‘lsa, tana ustun | Audio sillabus + video diqqat ziddiyati alohida flag |
| R3 | Kontekstsiz talqin xato | Xona, dars turi, gavjumlik feature |
| R4 | Madaniyat farq qiladi | JizPI da lokal kalibrlash |
| R5 | Maqom ↑ → imo ↓ | O‘qituvchi/talaba baseline alohida |
| R6 | Yosh bilan belgi noziklashadi | Talaba mikro-harakatlari (qo‘l-yuz) |
| R7 | ~90% taassurot birinchi ~90 soniyada | Dars start window |
| R8 | Noverbal ~55–65% | Faqat yuz emotsiyasi yetarli emas |

**Muhim raqam (kitob):** qo‘l chalishib tinglagan guruh materialni **38% kam** o‘zlashtirgan.

---

## 2. TZ dagi 6 emotsiya ← kitob signallari

### `focused` (diqqat)
- Bosh yonboshga egilgan (qiziqish — Darwin)
- Baholash: barmoq yuzga, lekin bosh qo‘lda emas
- Gavda o‘qituvchi/doskaga burilgan (faqat bosh yetarli emas)
- Nigoh yo‘nalishi doska/o‘qituvchiga
- Iyakni silash (o‘ylash/qaror)

### `neutral`
- Bosh odatdagidek, xolis
- **False positive guard:** lift/transport uslubidagi ifodasiz yuz ≠ depressiya

### `fatigued` (charchoq/zerikish)
- Boshni qo‘l bilan tirash (qo‘l ushlab turadi)
- Iyagi past + qo‘l ko‘krakda
- Qovoq uzoq yumilishi / ishqalash
- Auditoriyada «ma’lumot o‘tmayapti» majmui

### `stressed` / xavotir
- Og‘izni qo‘l bilan yopish
- Burunga tegish (niqoblangan og‘iz yopish)
- Bo‘yinni qashlash (shubha)
- Yoqani tortish
- Og‘izdagi barmoqlar (xavfsizlik ehtiyoji — yuqori prioritet)
- Barmoqlar chirmashishi
- Ko‘krakda mahkam ushlash
- Displacement: tugma/uzuk/tirnoq/ensani qashlash

### `depressed` (chuqur tushkunlik — ehtiyot!)
- Uzoq davom etgan bosh pastga
- Ichkariga tortilgan poza (masalan ankle-lock tipidagi yopilish)
- Uzoq zerikish/propping
- **Kitob bo‘yicha bu tibbiy tashxis emas** — faqat psixolog uchun «qarab ko‘ring»

### `angry`
- Musht bilan qo‘l chalish
- Agressiv tayyorlik (qo‘l yonbosh, iyagi oldinga)
- Ko‘rsatkich barmoq bilan ko‘rsatish (o‘qituvchi)
- Toraygan «ilon» nigoh (yaqin kamerada)

---

## 3. Attention score (kitobga asoslangan)

```
attention =
  + face_to_teacher_or_board
  + torso_to_teacher_or_board      # Pease: gavda yo'nalishi = haqiqiy qiziqish
  + head_not_down
  + eyes_open
  - hand_propping_head            # zerikish
  - arms_crossed_AND_chin_down     # auditoriya rad etishi
  - torso_toward_exit              # ketish niyati
```

---

## 4. Stress score (kitobga asoslangan)

```
stress =
  hand_to_face_rate
  + mouth_cover + nose_touch + eye_rub + ear_rub + neck_scratch
  + fingers_in_mouth
  + interlocked_fingers
  + self_hug / tight_arm_cross
  + fidget_displacement
```

**Trigger (mavjud TZ bilan mos):** 3 kun ketma-ket YOKI 1 haftada 5+ darsda stress ≥ 0.70  
**Kim ko‘radi:** faqat psixolog/tyutor — o‘qituvchi/guruhdosh emas.

---

## 5. MVP da kameradan majburiy aniqlash (12 belgi)

| ID | Belgi | Nima uchun |
|---|---|---|
| S008 | Iyak past + qo‘l chalish | Auditoriya engagement drop |
| S035 | Boshni qo‘l bilan tirash | Zerikish |
| S036 | Baholash (zerikishdan farq) | False positive kamaytirish |
| S042 | Ko‘krakda qo‘l chalish | Himoya + 38% o‘zlashtirish bog‘liqligi |
| S052 | Qo‘l+oyoq yopiq | Kuchli rad etish |
| S056 | Bosh egilishi | Qiziqish |
| S057 | Bosh pastga | Salbiy/tushkun |
| S063 | Nigoh yo‘nalishi | Diqqat foizi |
| S068 | Qovoq yumilishi | Bloklash/charchoq |
| S084 | Gavda yo‘nalishi | Haqiqiy engagement |
| S028 | Og‘izni yopish | Stress/shubha |
| S034 | Og‘izdagi barmoqlar | Yuqori xavotir |

---

## 6. O‘qituvchi KPI (kitob + TZ)

- Kirish/chiqish vaqti (allaqachon TZ da)
- Ochiq kaft vs ko‘rsatkich barmoq (ta’sir uslubi)
- Qo‘llar orqada = ishonch/ustunlik yurishi
- Ko‘zoynak ustidan qarash = tanqidiy ohang
- Minbar/baland joy = maqom geometriyasi
- Auditoriyada S008 ko‘payishi = «gapingiz o‘tmayapti» — live hint

---

## 7. Etika filtri (kitob + qonun)

**Ishlatiladi:** diqqat, charchoq, stress majmui, auditoriya engagement.  
**Ishlatilmaydi auditoriya AI da:** flört/jalb signallari (X bob), juftlik hududiy da’volari.  
**Hech qachon:** bitta burniga tegishdan «yolg‘onchi» deb yozish; bitta qo‘l chalishdan «dushman».  
**Psix signal:** tibbiy tashxis emas — «e’tibor qaratish tavsiyasi».

---

## 8. HSEmotion ↔ Tana tili qatlami

```
Frame
  → Face emotion (HSEmotion)          # yuz
  → Head pose / gaze proxy             # IX, XV bob
  → Upper-body posture                 # VI, VII, VIII bob
  → Hand-to-face events                # V bob
  → Cluster + time-window              # R1 majmu qoidasi
  → emotion_metrics + psychologist_alerts
```

Yuz modeli yolg‘iz «Tana tili» ni qamrab olmaydi. Loyiha ustunligi: **yuz + tana majmui**.

---

## 9. Bobma-bob loyiha foydasi

| Bob | Loyihaga nima beradi |
|---|---|
| I | Talqin qoidalari, auditoriya sezgirligi |
| II | Masofa/proksimika, false positive (zichlik) |
| III–IV | O‘qituvchi uslubi, ishonch belgilari |
| V | Stress/yolg‘on/shubha mikro-signallari — eng muhim |
| VI–VII | Himoya to‘siqlari — engagement tushishi |
| VIII | Bosh holati, tayyorlik, agressiya |
| IX | Nigoh = attention_score asosi |
| X | Etikadan chiqariladi |
| XI | Fidget/stress rituallari |
| XII–XIV | Maqom, mirroring (guruh to‘lqini) |
| XV–XVII | Joylashuv, gavda yo‘nalishi, layout |
| XVIII | Majmu misollar — test ssenariylari |

---

## 10. Keyingi texnik qadamlar

1. `emotion_metrics` ENUM ni boyitish: `bored`, `interested`, `resistant`, `withdrawn` (asosiy 6 talik ustiga).
2. Edge da `hand_to_face`, `arm_cross`, `head_tilt`, `torso_yaw` eventlarini chiqarish.
3. Psixolog alert qoidasiga majmu shart qo‘shish (kamida 2–3 signal sinfi).
4. Pilot xonada Pease ssenariylari bo‘yicha QA cheklist (XVIII bob rasmlari).
