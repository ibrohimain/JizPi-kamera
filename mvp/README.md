# EduVision Hybrid MVP

Shaxsiy mini-kamera + mikrofon gibrid sessiya tahlili (ko‘p shaxs).

## Nima qiladi

1. **Kamera** — kadr **markazidagi** barcha odamlarni kuzatadi (presence, kayfiyat, tana tili).
2. **Identifikatsiya** — Davlat / Ibrohim (SFace); chalkashtirmaydi. Boshqalar `Noma'lum-N`.
3. **Mikrofon** — gapirish → STT (Vosk) → mavzu tahlili.
4. **Hisobot** — har bir shaxs uchun alohida bo‘lim (JSON + Markdown).

## Identities

```
data/identities/Davlat/ref.png
data/identities/Ibrohim/ref.png
```

Yangi odam: `data/identities/<Ism>/` ichiga 1+ ta yuz fotosini qo‘ying.

## Modullar

```
app/camera              USB video
app/presence_mood       ko'p yuz + ID + Pease proxy
app/audio_ai            VAD + STT + mavzu
app/session_logger      vaqtli log
app/reporter            shaxs-bo'yicha hisobot
```

## Ishga tushirish

### Desktop (Tkinter)

```powershell
cd mvp
python -m pip install -r requirements.txt
python scripts\download_vosk_model.py
python main.py
```

### Web ilova

```powershell
cd mvp
python -m pip install -r requirements.txt
python run_web.py
```

Brauzer: `http://127.0.0.1:8045`

`config.yaml` → `camera.source`:
- `demo` — server/demo rejimi
- `0` — USB kamera
- `rtsp://...` — IP kamera

1. **Start** — kamera + mikrofon  
2. Markaz zonasiga o‘tiring (previewdagi kulrang ramka)  
3. **Stop** — `data/reports/`

## Kayfiyat / ichki holat

| Kod | Ma’nosi |
|---|---|
| neutral | neytral |
| focused | diqqatli |
| fatigued | charchagan |
| positive | ijobiy |
| stressed | stress |
| sad | xafa |
| angry | g‘azab |
| withdrawn | yopiq / ichki zo‘riqish |

Allan Pease proxy: yakka belgi emas — **klaster** (yuz + bosh + nigoh). Tibbiy tashxis emas.

## Sozlamalar

`config.yaml` → `identity.center_margin`, `match_threshold`, `max_people`
