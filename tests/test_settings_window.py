"""Unit tests for SettingsWindow."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication
from animation.sprite_manager import SpriteManager
from app.config import AppConfig
from ui.pet_window import PetWindow
from ui.settings_window import SettingsWindow


def test_settings_window_load_and_save():
    app = QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_cfg = Path(tmpdir) / "config.json"
        config = AppConfig(tmp_cfg)

        win = SettingsWindow(config)
        win.show()

        # Modify values
        win.url_edit.setText("http://localhost:11435")
        win.model_combo.setCurrentText("gpt-oss:20b")
        win.temp_spin.setValue(0.9)
        win.scale_slider.setValue(80)
        win.always_on_top_check.setChecked(False)

        saved_signals = []
        win.settings_saved.connect(saved_signals.append)

        win._save_settings()

        assert len(saved_signals) == 1
        assert config.ollama_url == "http://localhost:11435"
        assert config.ollama_model == "gpt-oss:20b"
        assert abs(config.get("temperature") - 0.9) < 1e-4
        assert abs(config.pet_scale - 0.8) < 1e-4
        assert config.always_on_top is False

        win.close()
        win.deleteLater()
    app.processEvents()


def test_closing_settings_does_not_quit_application():
    """Verify bugfix: closing settings window does not trigger app termination."""
    app = QApplication.instance() or QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_cfg = Path(tmpdir) / "config.json"
        config = AppConfig(tmp_cfg)
        sprite_manager = SpriteManager()

        pet = PetWindow(sprite_manager=sprite_manager, config=config)
        pet.show()

        settings_win = SettingsWindow(config)
        settings_win.show()
        assert settings_win.isVisible()

        quit_signals = []
        app.aboutToQuit.connect(lambda: quit_signals.append(True))

        # Close settings
        settings_win.close()
        app.processEvents()

        # Verify settings is closed, but pet is still visible and application did not quit
        assert not settings_win.isVisible()
        assert pet.isVisible()
        assert len(quit_signals) == 0, "Application aboutToQuit was unexpectedly triggered by closing Settings!"

        pet._anim_timer.stop()
        pet.close()
        settings_win.deleteLater()
        pet.deleteLater()
    app.processEvents()


if __name__ == "__main__":
    test_settings_window_load_and_save()
    test_closing_settings_does_not_quit_application()
    print("test_settings_window: ALL PASSED")
