"""Tests for AppConfig."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import AppConfig, DEFAULT_CONFIG


def test_default_config():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_config_file = Path(tmpdir) / "config.json"
        config = AppConfig(tmp_config_file)
        assert config.pet_scale == DEFAULT_CONFIG["pet_scale"]
        assert config.always_on_top == DEFAULT_CONFIG["always_on_top"]
        assert config.animation_speed_ms == DEFAULT_CONFIG["animation_speed_ms"]
        assert config.default_state == "idle"


def test_modify_and_save_config():
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_config_file = Path(tmpdir) / "config.json"
        config = AppConfig(tmp_config_file)
        
        config.pet_scale = 0.8
        config.always_on_top = False
        config.animation_speed_ms = 150
        
        # Reload from same file
        reloaded = AppConfig(tmp_config_file)
        assert abs(reloaded.pet_scale - 0.8) < 1e-4
        assert reloaded.always_on_top is False
        assert reloaded.animation_speed_ms == 150


if __name__ == "__main__":
    test_default_config()
    test_modify_and_save_config()
    print("test_config: ALL PASSED")
