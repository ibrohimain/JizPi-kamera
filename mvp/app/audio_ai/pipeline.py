from __future__ import annotations

import json
import logging
import threading
import time
import uuid
import wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

import numpy as np

from .topic import analyze_topic

logger = logging.getLogger(__name__)


@dataclass
class UtteranceResult:
    text: str
    topic: dict[str, Any]
    started_at: str
    ended_at: str
    wav_path: str | None = None


class AudioAI:
    """
    Mikrofon: gapirishni eshitadi, yozadi, STT qiladi, mavzuni tahlil qiladi.
    Interfeys 2-bosqich (ustoz mik / RTSP audio) uchun ham mos.
    """

    def __init__(self, cfg: dict[str, Any], session_dir: Path):
        self.cfg = cfg
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.enabled = bool(cfg.get("enabled", True))
        self.device_index = cfg.get("device_index", None)
        self.sample_rate = int(cfg.get("sample_rate", 16000))
        self.channels = int(cfg.get("channels", 1))
        self.rms_threshold = float(cfg.get("speech_rms_threshold", 0.006))
        self.min_speech = float(cfg.get("min_speech_seconds", 0.8))
        self.max_utt = float(cfg.get("max_utterance_seconds", 45))
        self.silence_end = float(cfg.get("silence_end_seconds", 0.9))
        self.stt_engine = str(cfg.get("stt_engine", "vosk")).lower()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._on_utterance: Callable[[UtteranceResult], None] | None = None
        self._status = "idle"
        self._last_text = ""
        self._last_rms = 0.0
        self._model = None
        self._sd = None
        self._device_name = ""

    @property
    def status(self) -> str:
        return self._status

    @property
    def last_text(self) -> str:
        return self._last_text

    @property
    def last_rms(self) -> float:
        return self._last_rms

    @property
    def device_name(self) -> str:
        return self._device_name

    def start(self, on_utterance: Callable[[UtteranceResult], None] | None = None) -> None:
        if not self.enabled:
            self._status = "disabled"
            return
        self._on_utterance = on_utterance
        self._stop.clear()
        self._load_stt()
        try:
            import sounddevice as sd

            self._sd = sd
            self._resolve_device()
        except Exception as e:
            self._status = f"audio_error: {e}"
            logger.error("sounddevice yuklanmadi: %s", e)
            return
        self._thread = threading.Thread(target=self._loop, name="audio-ai", daemon=True)
        self._thread.start()
        self._status = "listening"

    def _resolve_device(self) -> None:
        assert self._sd is not None
        sd = self._sd
        if self.device_index is None:
            # Realtek / Микрофон ni afzal ko'rish
            try:
                devices = sd.query_devices()
                for i, d in enumerate(devices):
                    name = str(d.get("name", ""))
                    if d.get("max_input_channels", 0) < 1:
                        continue
                    low = name.lower()
                    if "микрофон" in low or "microphone" in low or "realtek" in low and "mic" in low:
                        if "mapper" in low or "primary" in low:
                            continue
                        self.device_index = i
                        break
            except Exception:
                pass
        try:
            info = sd.query_devices(self.device_index if self.device_index is not None else None, "input")
            self._device_name = str(info.get("name", "default"))
            logger.info("Mikrofon: [%s] %s", self.device_index, self._device_name)
        except Exception as e:
            self._device_name = f"device_error: {e}"
            logger.warning("Mikrofon qurilmasi: %s", e)

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)
        self._status = "stopped"

    def _load_stt(self) -> None:
        if self.stt_engine != "vosk":
            self._model = None
            return
        try:
            from vosk import Model

            for key in ("vosk_model_path", "vosk_fallback_path"):
                path = self.cfg.get(key)
                if path and Path(path).exists():
                    self._model = Model(path)
                    logger.info("Vosk model: %s", path)
                    return
            self._status = "vosk_model_missing"
            logger.warning("Vosk modeli topilmadi. STT matnsiz yozuv rejimida ishlaydi.")
            self._model = None
        except Exception as e:
            logger.warning("Vosk yuklanmadi: %s", e)
            self._model = None

    def _loop(self) -> None:
        assert self._sd is not None
        sd = self._sd
        block = int(self.sample_rate * 0.05)  # 50ms
        speaking = False
        speech_buf: list[np.ndarray] = []
        silence_sec = 0.0
        speech_sec = 0.0
        started_at = ""

        try:
            kwargs = {
                "samplerate": self.sample_rate,
                "channels": self.channels,
                "dtype": "float32",
                "blocksize": block,
            }
            if self.device_index is not None:
                kwargs["device"] = int(self.device_index)
            with sd.RawInputStream(**kwargs) as stream:
                logger.info("Mikrofon tinglash boshlandi (device=%s)", self.device_index)
                while not self._stop.is_set():
                    data, overflowed = stream.read(block)
                    if overflowed:
                        logger.debug("audio overflow")
                    audio = np.frombuffer(data, dtype=np.float32)
                    rms = float(np.sqrt(np.mean(np.square(audio))) if audio.size else 0.0)
                    self._last_rms = rms
                    is_speech = rms >= self.rms_threshold
                    dt = block / self.sample_rate

                    if is_speech:
                        if not speaking:
                            speaking = True
                            speech_buf = []
                            speech_sec = 0.0
                            silence_sec = 0.0
                            started_at = datetime.now().astimezone().isoformat(timespec="seconds")
                            self._status = "recording"
                        speech_buf.append(audio.copy())
                        speech_sec += dt
                        silence_sec = 0.0
                        if speech_sec >= self.max_utt:
                            self._finalize(speech_buf, started_at)
                            speaking = False
                            speech_buf = []
                            self._status = "listening"
                    else:
                        if speaking:
                            silence_sec += dt
                            speech_buf.append(audio.copy())
                            if silence_sec >= self.silence_end and speech_sec >= self.min_speech:
                                self._finalize(speech_buf, started_at)
                                speaking = False
                                speech_buf = []
                                self._status = "listening"
                            elif silence_sec >= self.silence_end:
                                speaking = False
                                speech_buf = []
                                self._status = "listening"
                        elif self._status not in ("recording",):
                            self._status = "listening"
        except Exception as e:
            self._status = f"audio_error: {e}"
            logger.exception("Audio loop xato")

    def _finalize(self, chunks: list[np.ndarray], started_at: str) -> None:
        if not chunks:
            return
        audio = np.concatenate(chunks)
        ended_at = datetime.now().astimezone().isoformat(timespec="seconds")
        wav_path = self.session_dir / f"utt_{int(time.time())}_{uuid.uuid4().hex[:4]}.wav"
        self._write_wav(wav_path, audio)
        text = self._transcribe(audio)
        topic = analyze_topic(text)
        self._last_text = text
        result = UtteranceResult(
            text=text or "(matn aniqlanmadi)",
            topic=topic,
            started_at=started_at,
            ended_at=ended_at,
            wav_path=str(wav_path),
        )
        if self._on_utterance:
            try:
                self._on_utterance(result)
            except Exception:
                logger.exception("utterance callback xato")

    def _write_wav(self, path: Path, audio: np.ndarray) -> None:
        pcm = np.clip(audio, -1.0, 1.0)
        pcm16 = (pcm * 32767.0).astype(np.int16)
        with wave.open(str(path), "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(2)
            wf.setframerate(self.sample_rate)
            wf.writeframes(pcm16.tobytes())

    def _transcribe(self, audio: np.ndarray) -> str:
        if self._model is None:
            return ""
        try:
            from vosk import KaldiRecognizer

            rec = KaldiRecognizer(self._model, self.sample_rate)
            rec.SetWords(True)
            pcm16 = (np.clip(audio, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes()
            # feed in chunks
            step = self.sample_rate  # 1 sec
            raw = pcm16
            for i in range(0, len(raw), step * 2):
                rec.AcceptWaveform(raw[i : i + step * 2])
            final = json.loads(rec.FinalResult() or "{}")
            return (final.get("text") or "").strip()
        except Exception as e:
            logger.warning("STT xato: %s", e)
            return ""
