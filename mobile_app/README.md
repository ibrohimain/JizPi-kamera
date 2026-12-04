# EduVision — Flutter mobil ilova

Serverdagi EduVision Hybrid API ga ulanadi: Start/Stop, jonli preview, shaxslar va hisobot.

## Server

Default: `http://173.249.47.202:8099`

Ilova ichida **Server** maydonidan URL ni o‘zgartirish mumkin.

## Ishga tushirish

```bash
cd mobile_app
flutter pub get
flutter run
```

Android emulator / qurilma:

```bash
flutter run -d android
```

APK:

```bash
flutter build apk --release
```

## Arxitektura

- `data/` — API service, models, repository
- `ui/features/session/` — ViewModel + ekran
- `provider` — DI / state

## API

- `GET /api/health`
- `GET /api/live`
- `POST /api/session/start`
- `POST /api/session/stop`
- `GET /api/snapshot.jpg` — mobil preview
