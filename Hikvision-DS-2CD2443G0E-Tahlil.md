# Hikvision DS-2CD2443G0E-I(C) 2.8mm — EduVision AI uchun tahlil

Manba: [uzhikvision.uz mahsulot sahifasi](https://uzhikvision.uz/video-kuzatuv-tizimlari/335-hikvision-ds-2cd2443g0e-ic-28mm.html) + Hikvision datasheet (DS-2CD2443G0 seriya).

**Narx (sayt):** 578 500 so‘m · zaxirada  
**Tur:** Indoor Cube IP-kamera (uy/ofis kub)

---

## 1. Texnik passport (to‘g‘rilangan)

| Parametr | Saytda | Rasmiy/datasheet | Izoh |
|---|---|---|---|
| Aniqlik | 4 MP (2560×1440) | max **2688×1520** | 4 MP to‘g‘ri |
| Obyektiv | 2.8 mm | 2.8 mm, F1.6 | |
| FOV | — | **H 98° / V 55° / D 114°** | Auditoriya uchun muhim |
| FPS | — | 25 fps (50 Hz) / 30 fps (60 Hz) | CV uchun yetarli |
| IR | 30 m deb yozilgan | **~10 m** | Sayt xato |
| WDR | — | **120 dB** true WDR | Deraza yorug‘ida yaxshi |
| Ulanish | PoE + Wi-Fi + Ethernet | PoE / 12V / Wi-Fi (-W) | |
| Siqish | H.265+/H.265/H.264+ | Ha | Tarmoq tejaydi |
| RTSP | — | **Ha** (RTP/RTSP/RTCP) | Edge AI uchun shart |
| ONVIF | — | Profile S/G | Integratsiya oson |
| Audio | Ikki tomonlama (mik+dinamik) | Built-in mic + speaker | |
| Smart | Harakat + yuz aniqlash | Face detect, line crossing, intrusion, PIR | |
| SD | — | MicroSD (128–256 GB gacha) | |
| Muhit | −30…60°C (sayt) | Indoor cube | Ma’ruza xonasi OK |
| O‘lcham | 113×88×88 mm | Cube | |

---

## 2. Har bir vazifa — bizga asqotadimi?

### A) Video oqim (RTSP → Edge)

| Vazifa | Holat | Xulosa |
|---|---|---|
| RTSP orqali Edge GPU ga oqim | ✅ | **Asqotadi.** DeepStream/OpenCV bilan ulanadi |
| H.265+ bandwidth tejash | ✅ | Lokal tarmoqda foydali |
| PoE bitta kabel | ✅ | TZ dagi PoE switch rejasiga mos |
| Wi-Fi | ⚠️ | Labda qulay; auditoriyada Ethernet/PoE ishonchliroq |
| 25–30 fps | ✅ | Har 10 soniyada 1 kadr (TZ) uchun ortiqcha ham yetadi |

### B) Davomat / yuz (Computer Vision)

| Vazifa | Holat | Xulosa |
|---|---|---|
| Kameraning o‘zidagi «Yuzni aniqlash» | ⚠️ | **Faqat event.** ArcFace embedding / 100 kishi identifikatsiya emas |
| 4 MP dan InsightFace | ⚠️ | Yaqin qator OK; **orqa qator 100 kishilik zalda zaif** |
| TZ talabi: 4K/8MP × 2 burchak | ❌ | Bu kamera **4 MP cube** — TZ asosiy uskunasi o‘rniga yo‘q |
| Anti-spoofing | ❌ | Kamerada yo‘q; Edge da yoziladi |
| WDR 120 dB | ✅ | Deraza yorug‘ida yuz/tana sifatini saqlaydi |

**Xulosa:** o‘zidagi Face Detection ni EduVision yadro sifatida ishlatmang. Bizning AI Edge da ishlaydi; kamera faqat **toza RTSP manba**.

### C) Tana tili / diqqat / stress (Piz katalogi)

| Vazifa | Holat | Xulosa |
|---|---|---|
| Bosh egilishi, qo‘l chalish (yaqin) | ✅ | 4 MP + 98° bilan kichik xona/pilot uchun |
| Orqa parta mikro-harakat (burniga tegish, og‘izdagi barmoq) | ❌/⚠️ | Masofa + 4 MP yetmaydi |
| Gavda yo‘nalishi (torso) | ⚠️ | Old qator yaxshi; chuqur zalda 2-kamera 8MP kerak |
| PIR «inson» | ⚠️ | Harorat sensori — emotsiya/diqqat emas; false trigger kamaytirish uchun yordamchi |

### D) Audio / Speech / LLM

| Vazifa | Holat | Xulosa |
|---|---|---|
| Built-in mikrofon | ⚠️ | Xona shovqini; **o‘qituvchi petlichka o‘rnini bosmaydi** |
| Dinamik (two-way) | ⚠️ | Loyihada kerak emas (talabaga ovoz chiqarish reja yo‘q) |
| Audio RTSP/stream | ✅ | Test uchun ambient audio olish mumkin |

### E) Xavfsizlik / arxitektura

| Vazifa | Holat | Xulosa |
|---|---|---|
| Video kampusda qolishi | ✅ | RTSP lokal; bulutni **o‘chirish** kerak |
| Hik-Connect bulut | ❌ loyiha siyosatiga | Maxfiylik uchun disable |
| Privacy mask | ✅ | Doska/eshik zonalarini yashirish mumkin |
| Line crossing / intrusion | ⚠️ | Kirish nazorati uchun; dars AI asosi emas |

---

## 3. Umumiy verdikt

### Qisqa javob
**Qisman asqotadi — lekin 100 kishilik asosiy auditoriya kameralari o‘rniga yo‘q.**

Bu **lab / 1-oy R&D / kichik xona / pipeline sinovi** uchun yaxshi va arzon.  
TZ dagi **pilot 100 kishilik zal (2×4K burchak)** uchun yetarli emas.

### Qayerda HA

1. RTSP → Edge pipeline ni ishga tushirish  
2. PoE + H.265 + WDR ni real sharoitda sinash  
3. Kichik seminar xonasi (20–30 kishi) yaqin masofada  
4. Dasturchilar stoli / inkubator xonasida demolar  
5. Narx: ~0.58 mln — 10 ta 4K o‘rniga birinchi qadam

### Qayerda YO‘Q / zaif

1. 100 kishilik ma’ruza zali, orqa qator yuz/tana tili  
2. TZ smetasidagi «8MP/4K × 2» o‘rnini bosish  
3. Kameradagi Face Detection ni ArcFace o‘rniga ishlatish  
4. Built-in mikni Whisper/ASR asosiy manbasi qilish  
5. Bulut orqali ishlash (maxfiylikka zid)

---

## 4. Loyiha uchun tavsiya

| Bosqich | Nima qilish |
|---|---|
| **Hozir (R&D)** | 1–2 dona DS-2CD2443G0E olish mumkin — RTSP/Edge/kod uchun |
| **Pilot zal** | Boshqa model: **8MP (4K) dome/bullet, 2.8–4 mm, PoE, WDR, RTSP**, burchakka 2 ta |
| **Audio** | Alohida petlichka (TZ: Hollyland/DJI Mic sinfi) |
| **Agar shu model qolsa** | Faqat kichik xona; 2 ta kamera old/yon; orqa qatorni va’da qilmang |

### Piloting uchun kerakli sozlamalar (shu kamera bo‘lsa)

- Hik-Connect / cloud: **OFF**  
- Asosiy oqim: 2560×1440 yoki 2688×1520, H.265, 15–25 fps  
- Sub-stream: preview uchun  
- Built-in Face Detection: ixtiyoriy event; **asosiylik bermang**  
- IR: kunduzi Color; tungi darsda IR yuz sifatini buzishi mumkin — tekshiring  
- Ulanish: **PoE kabel**, Wi-Fi emas

---

## 5. Feature checklist (loyiha tilida)

| Feature | EduVision moduli | Asqotadimi? |
|---|---|---|
| 4 MP sensor | CV davomat/emotsiya | Lab: ha · 100 zal: yo‘q |
| 2.8 mm / 98° | Zal qamrovi | Kichik xona: ha · chuqur zal: 2 kamera ham qiyin |
| RTSP/ONVIF | Edge pipeline | **Ha — muhim** |
| PoE | Infra | **Ha** |
| H.265+ | Tarmoq | **Ha** |
| 120 dB WDR | Yorug‘lik | **Ha** |
| Face Detection (onboard) | Davomat | **Yo‘q (o‘rinbosar emas)** |
| Motion / line / intrusion | Xavfsizlik | Ixtiyoriy |
| PIR | Inson borligi | Ixtiyoriy yordamchi |
| Mic + speaker | STT / LLM | **Asosiy emas**; petlichka kerak |
| Wi-Fi | Ulanish | Lab ha · prod Ethernet |
| Cloud | — | **O‘chirilsin** |
| MicroSD | Lokal yozuv | Backup; asosiy arxiv Edge/MinIO |

**Xulosa jumla:** vazifalarining hammasi bizga kerak emas; **RTSP + PoE + WDR + 4MP** qismi asqotadi, **onboard Face/Audio/Cloud** qismi esa EduVision yadrosini almashtirmaydi va 100 kishilik zal uchun bu model yetarli emas.
