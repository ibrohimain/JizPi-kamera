from __future__ import annotations

import logging
import tkinter as tk
from tkinter import messagebox, scrolledtext
from typing import Any

import cv2
from PIL import Image, ImageTk

from app.config_loader import load_config
from app.engine import SessionEngine

logger = logging.getLogger(__name__)

MOOD_UZ = {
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


class HybridMVPApp:
    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or load_config()
        self.engine = SessionEngine(self.config)
        self.root = tk.Tk()
        ui = self.config.get("ui", {})
        self.root.title(ui.get("window_title", "EduVision Hybrid MVP"))
        self.root.geometry("1040x740")
        self.root.configure(bg="#101c2b")
        self._photo = None
        self._running = False
        self._build()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._tick)

    def _build(self) -> None:
        top = tk.Frame(self.root, bg="#101c2b")
        top.pack(fill="x", padx=12, pady=10)
        tk.Label(
            top,
            text="EduVision Hybrid MVP",
            fg="#c6a36a",
            bg="#101c2b",
            font=("Segoe UI", 16, "bold"),
        ).pack(side="left")

        self.btn_start = tk.Button(top, text="Start", command=self.start_session, width=10)
        self.btn_start.pack(side="right", padx=4)
        self.btn_stop = tk.Button(top, text="Stop", command=self.stop_session, width=10, state="disabled")
        self.btn_stop.pack(side="right", padx=4)

        body = tk.Frame(self.root, bg="#101c2b")
        body.pack(fill="both", expand=True, padx=12, pady=4)

        self.preview = tk.Label(body, bg="#000000")
        self.preview.pack(side="left", fill="both", expand=True)

        side = tk.Frame(body, bg="#173044", width=340)
        side.pack(side="right", fill="y", padx=(10, 0))
        side.pack_propagate(False)

        self.lbl_status = tk.Label(side, text="Holat: idle", fg="white", bg="#173044", anchor="w", justify="left")
        self.lbl_status.pack(fill="x", padx=10, pady=(12, 4))
        self.lbl_people = tk.Label(
            side,
            text="Shaxslar: —",
            fg="#f4efe6",
            bg="#173044",
            anchor="w",
            justify="left",
            wraplength=300,
        )
        self.lbl_people.pack(fill="x", padx=10, pady=4)
        self.lbl_mood = tk.Label(side, text="Kayfiyat: —", fg="#f4efe6", bg="#173044", anchor="w", wraplength=300, justify="left")
        self.lbl_mood.pack(fill="x", padx=10, pady=4)
        self.lbl_body = tk.Label(side, text="Tutish: —", fg="#f4efe6", bg="#173044", anchor="w", wraplength=300, justify="left")
        self.lbl_body.pack(fill="x", padx=10, pady=4)
        self.lbl_audio = tk.Label(side, text="Audio: —", fg="#f4efe6", bg="#173044", anchor="w")
        self.lbl_audio.pack(fill="x", padx=10, pady=4)

        tk.Label(side, text="So'nggi nutq / mavzu", fg="#c6a36a", bg="#173044", anchor="w").pack(fill="x", padx=10, pady=(16, 4))
        self.txt = scrolledtext.ScrolledText(side, height=16, wrap="word", bg="#0d1620", fg="#f4efe6")
        self.txt.pack(fill="both", expand=True, padx=10, pady=(0, 12))

        self.lbl_paths = tk.Label(self.root, text="", fg="#9aa8b5", bg="#101c2b", anchor="w")
        self.lbl_paths.pack(fill="x", padx=12, pady=6)

    def start_session(self) -> None:
        try:
            sid = self.engine.start()
        except Exception as e:
            messagebox.showerror("Kamera", str(e))
            return
        self._running = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")
        self.txt.delete("1.0", "end")
        ids = list(self.engine.analyzer.identity.gallery.keys())
        self.txt.insert(
            "end",
            f"Sessiya: {sid}\n"
            f"Identifikatsiya: {', '.join(ids) if ids else 'yoʻq'}\n"
            f"Nazorat: butun kadr (full frame).\n\n",
        )
        self.lbl_paths.config(text="")

    def stop_session(self) -> None:
        if not self._running:
            return
        self._running = False
        self.btn_start.config(state="normal")
        self.btn_stop.config(state="disabled")
        try:
            result = self.engine.stop()
        except Exception as e:
            messagebox.showerror("Stop", str(e))
            return
        report = result["report"]
        paths = result["paths"]
        self.txt.insert("end", "\n=== HISOBOT ===\n")
        self.txt.insert("end", report.get("summary", "") + "\n")
        for person in report.get("people") or []:
            name = person.get("display_name") or person.get("person_id")
            self.txt.insert(
                "end",
                f"\n— {name}: {person.get('dominant_mood_uz')} | {person.get('inner_state')}\n"
                f"  {person.get('summary')}\n",
            )
        self.txt.insert("end", "\n" + (report.get("advice") or "") + "\n")
        self.lbl_paths.config(text=f"Saqlandi: {paths['markdown']}")
        messagebox.showinfo("Tayyor", f"Hisobot saqlandi:\n{paths['markdown']}")

    def _tick(self) -> None:
        live = self.engine.live
        status = live.get("status", "idle")
        self.lbl_status.config(
            text=f"Holat: {status} | markazda: {live.get('center_count', 0)} | audio: {live.get('audio_status', '—')}"
        )
        people = live.get("people") or []
        if people:
            names = ", ".join(p.get("display_name") or p.get("person_id") for p in people)
            self.lbl_people.config(text=f"Shaxslar: {names}")
            lines = []
            for p in people:
                mood = p.get("mood", "neutral")
                lines.append(
                    f"{p.get('display_name')}: {MOOD_UZ.get(mood, mood)} "
                    f"({p.get('mood_confidence', 0):.2f}) — {p.get('inner_state', '')}"
                )
            self.lbl_mood.config(text="\n".join(lines))
            cues = people[0].get("body_cues") or []
            self.lbl_body.config(text="Tutish: " + (", ".join(cues[:4]) if cues else "—"))
        else:
            self.lbl_people.config(text="Shaxslar: markazda yo'q")
            self.lbl_mood.config(text="Kayfiyat: —")
            self.lbl_body.config(text="Tutish: —")

        mic = live.get("mic_name") or ""
        rms = live.get("audio_rms", 0)
        level = min(10, int(float(rms or 0) * 400))
        bar = "█" * level + "·" * (10 - level)
        short_mic = (mic[:28] + "…") if len(mic) > 28 else mic
        self.lbl_audio.config(
            text=f"Mic: {live.get('audio_status', '—')} [{bar}]\n{short_mic or '—'}"
        )

        if live.get("last_utterance"):
            last_line = live["last_utterance"]
            content = self.txt.get("1.0", "end")
            marker = f"🗣 {last_line}\n"
            if marker not in content:
                topic = live.get("last_topic") or ""
                self.txt.insert("end", f"🗣 {last_line}\n   mavzu: {topic}\n\n")
                self.txt.see("end")

        frame = self.engine.get_preview_bgr()
        if frame is not None:
            ui = self.config.get("ui", {})
            w = int(ui.get("preview_width", 640))
            h = int(ui.get("preview_height", 360))
            preview = cv2.resize(frame, (w, h))
            rgb = cv2.cvtColor(preview, cv2.COLOR_BGR2RGB)
            img = Image.fromarray(rgb)
            self._photo = ImageTk.PhotoImage(image=img)
            self.preview.configure(image=self._photo)

        self.root.after(100, self._tick)

    def _on_close(self) -> None:
        if self._running:
            try:
                self.engine.stop()
            except Exception:
                pass
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    app = HybridMVPApp()
    app.run()
