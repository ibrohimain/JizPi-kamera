"""Vosk STT + YuNet face modelini yuklab olish (internet kerak)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"
MODELS.mkdir(parents=True, exist_ok=True)

YUNET_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_detection_yunet/face_detection_yunet_2023mar.onnx"
)
SFACE_URL = (
    "https://github.com/opencv/opencv_zoo/raw/main/models/"
    "face_recognition_sface/face_recognition_sface_2021dec.onnx"
)

# Avval o'zbek, bo'lmasa ingliz small
CANDIDATES = [
    (
        "vosk-model-small-uz-0.22",
        "https://alphacephei.com/vosk/models/vosk-model-small-uz-0.22.zip",
    ),
    (
        "vosk-model-small-en-us-0.15",
        "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
    ),
]


def download(name: str, url: str) -> Path:
    target = MODELS / name
    if target.exists():
        print(f"Allaqachon bor: {target}")
        return target
    print(f"Yuklanmoqda: {url}")
    with urlopen(url, timeout=120) as resp:
        data = resp.read()
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        zf.extractall(MODELS)
    print(f"Tayyor: {target}")
    return target


def download_yunet() -> None:
    out = MODELS / "face_detection_yunet_2023mar.onnx"
    if out.exists():
        print(f"Allaqachon bor: {out}")
        return
    print(f"Yuklanmoqda: {YUNET_URL}")
    out.write_bytes(urlopen(YUNET_URL, timeout=120).read())
    print(f"Tayyor: {out}")


def download_sface() -> None:
    out = MODELS / "face_recognition_sface_2021dec.onnx"
    if out.exists():
        print(f"Allaqachon bor: {out}")
        return
    print(f"Yuklanmoqda: {SFACE_URL}")
    out.write_bytes(urlopen(SFACE_URL, timeout=180).read())
    print(f"Tayyor: {out}")


def main() -> None:
    try:
        download_yunet()
    except Exception as e:
        print("YuNet xato:", e)
    try:
        download_sface()
    except Exception as e:
        print("SFace xato:", e)
    errors = []
    for name, url in CANDIDATES:
        try:
            download(name, url)
            # faqat birinchi muvaffaqiyatli o'zbek yoki keyin en
            if name.startswith("vosk-model-small-uz"):
                return
        except Exception as e:
            errors.append(f"{name}: {e}")
            print("Xato:", e)
    if errors:
        print("Ba'zi modellar yuklanmadi:")
        for e in errors:
            print(" -", e)
        print("STT siz ham kamera+mood ishlayveradi.")


if __name__ == "__main__":
    main()
