"""
config_manager.py
Carga y guarda la configuración desde config.json.
"""
import json
from pathlib import Path
from typing import Any

DEFAULT_CONFIG = {
    "work_interval_minutes": 45,
    "camera_index": 0,
    "exercises": ["arms_up", "stretch_left", "stretch_right", "neck_left", "neck_right"],
    "hold_seconds": {
        "arms_up": 3,
        "stretch_left": 2,
        "stretch_right": 2,
        "neck_left": 2,
        "neck_right": 2,
    },
    "detection_confidence": 0.6,
    "show_skeleton": True,
}


class ConfigManager:
    def __init__(self, config_path: Path = None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config.json"
        self.config_path = config_path
        self._data = self._load()
        self._callbacks: list = []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load(self) -> dict:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                merged = DEFAULT_CONFIG.copy()
                merged.update(loaded)
                return merged
            except Exception:
                pass
        return DEFAULT_CONFIG.copy()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self.save()
        for cb in self._callbacks:
            try:
                cb(key, value)
            except Exception:
                pass

    def save(self) -> None:
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)

    def on_change(self, callback) -> None:
        """Register a callback(key, value) that fires on every set()."""
        self._callbacks.append(callback)
