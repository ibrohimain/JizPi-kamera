from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config.yaml"


def load_config(path: str | Path | None = None) -> dict[str, Any]:
    cfg_path = Path(path) if path else DEFAULT_CONFIG
    with cfg_path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    # Absolute paths relative to project root
    paths = data.setdefault("paths", {})
    for key in ("data_dir", "sessions_dir", "reports_dir", "identities_dir"):
        default = {
            "data_dir": "data",
            "sessions_dir": "data/sessions",
            "reports_dir": "data/reports",
            "identities_dir": "data/identities",
        }[key]
        p = Path(paths.get(key, default))
        if not p.is_absolute():
            p = ROOT / p
        paths[key] = str(p)
        p.mkdir(parents=True, exist_ok=True)
    ident = data.setdefault("identity", {})
    if ident.get("dir"):
        idp = Path(ident["dir"])
        if not idp.is_absolute():
            idp = ROOT / idp
        ident["dir"] = str(idp)
    else:
        ident["dir"] = paths["identities_dir"]
    audio = data.setdefault("audio", {})
    for key in ("vosk_model_path", "vosk_fallback_path"):
        if key in audio and audio[key]:
            mp = Path(audio[key])
            if not mp.is_absolute():
                audio[key] = str(ROOT / mp)
    return data
