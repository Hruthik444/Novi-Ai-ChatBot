"""Configuration management for Novi."""

import json
from pathlib import Path
from typing import Any, Dict


DEFAULT_CONFIG: Dict[str, Any] = {
    "ollama_url": "http://localhost:11434",
    "ollama_model": "qwen2.5-coder:7b",
    "temperature": 0.7,
    "stream": True,
    "pet_scale": 0.38,
    "always_on_top": True,
    "animation_speed_ms": 200,
    "default_state": "idle",
}


class AppConfig:
    """Manages application configuration stored in config.json."""

    def __init__(self, config_path: Path | str | None = None) -> None:
        if config_path is None:
            import sys
            if getattr(sys, "frozen", False):
                base_dir = Path(sys.executable).parent
            else:
                base_dir = Path(__file__).resolve().parent.parent
            self.config_path = base_dir / "config.json"
        else:
            self.config_path = Path(config_path)

        self._data: Dict[str, Any] = {}
        self.load()

    def load(self) -> None:
        """Load configuration from disk with defaults fallback."""
        self._data = DEFAULT_CONFIG.copy()
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    user_data = json.load(f)
                    if isinstance(user_data, dict):
                        self._data.update(user_data)
            except Exception as e:
                print(f"[Config] Error loading config from {self.config_path}: {e}. Using defaults.")
        else:
            self.save()

    def save(self) -> None:
        """Persist current configuration to disk."""
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
        except Exception as e:
            print(f"[Config] Error saving config to {self.config_path}: {e}")

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any, auto_save: bool = True) -> None:
        self._data[key] = value
        if auto_save:
            self.save()

    @property
    def pet_scale(self) -> float:
        return float(self.get("pet_scale", 0.65))

    @pet_scale.setter
    def pet_scale(self, value: float) -> None:
        self.set("pet_scale", max(0.2, min(2.5, float(value))))

    @property
    def always_on_top(self) -> bool:
        return bool(self.get("always_on_top", True))

    @always_on_top.setter
    def always_on_top(self, value: bool) -> None:
        self.set("always_on_top", bool(value))

    @property
    def animation_speed_ms(self) -> int:
        return int(self.get("animation_speed_ms", 200))

    @animation_speed_ms.setter
    def animation_speed_ms(self, value: int) -> None:
        self.set("animation_speed_ms", max(50, int(value)))

    @property
    def default_state(self) -> str:
        return str(self.get("default_state", "idle"))

    @property
    def ollama_url(self) -> str:
        return str(self.get("ollama_url", "http://localhost:11434"))

    @property
    def ollama_model(self) -> str:
        return str(self.get("ollama_model", "llama3.2"))
