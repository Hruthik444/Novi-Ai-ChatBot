"""Tests for PetWindow functionality."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import Qt, QPoint
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from animation.sprite_manager import SpriteManager
from app.config import AppConfig
from ui.pet_window import PetWindow


def test_pet_window_creation_and_attributes():
    app = QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_config_file = Path(tmpdir) / "config.json"
        config = AppConfig(tmp_config_file)
        sprite_manager = SpriteManager()
        
        pet = PetWindow(sprite_manager=sprite_manager, config=config)
        
        # Verify transparent background and frameless hints
        assert pet.testAttribute(Qt.WA_TranslucentBackground)
        flags = pet.windowFlags()
        assert bool(flags & Qt.FramelessWindowHint)
        assert bool(flags & Qt.WindowStaysOnTopHint) == config.always_on_top
        
        # Test always on top toggle
        pet.set_always_on_top(False)
        assert not bool(pet.windowFlags() & Qt.WindowStaysOnTopHint)
        pet.set_always_on_top(True)
        assert bool(pet.windowFlags() & Qt.WindowStaysOnTopHint)

        # Test scale adjustment
        pet.set_scale(0.5)
        small_w = pet.width()
        pet.set_scale(1.0)
        large_w = pet.width()
        assert large_w > small_w, f"Expected {large_w} > {small_w}"
        
        # Test state changes
        pet.set_state("thinking")
        assert pet._current_state == "thinking"
        pet.set_state("talking")
        assert pet._current_state == "talking"
        pet.set_state("idle")
        assert pet._current_state == "idle"

        # Test clicking signal
        clicked_fired = []
        pet.pet_clicked.connect(lambda: clicked_fired.append(True))
        
        # Simulate left click (press & release without moving)
        press_event = QMouseEvent(QMouseEvent.MouseButtonPress, QPoint(10, 10), QPoint(10, 10), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
        release_event = QMouseEvent(QMouseEvent.MouseButtonRelease, QPoint(10, 10), QPoint(10, 10), Qt.LeftButton, Qt.NoButton, Qt.NoModifier)
        
        pet.mousePressEvent(press_event)
        pet.mouseReleaseEvent(release_event)
        
        assert len(clicked_fired) == 1, "pet_clicked signal did not fire on simulated click"
        
        pet.close()


if __name__ == "__main__":
    test_pet_window_creation_and_attributes()
    print("test_pet_window: ALL PASSED")
