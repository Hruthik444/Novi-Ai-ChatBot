"""Test IDLE animation frame progression and looping."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication
from animation.sprite_manager import SpriteManager
from app.config import AppConfig
from ui.pet_window import PetWindow


def test_idle_animation_sequence():
    app = QApplication.instance() or QApplication(sys.argv)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_config_file = Path(tmpdir) / "config.json"
        config = AppConfig(tmp_config_file)
        sprite_manager = SpriteManager()
        
        pet = PetWindow(sprite_manager=sprite_manager, config=config)
        pet.set_state("idle")
        
        expected_sequence = [0, 1, 2, 3, 2, 1]
        observed_frames = []
        
        # Step through animation frames
        for _ in range(len(expected_sequence) * 2):  # Two full loops
            current_step = pet._anim_frame_step
            frame_idx = pet._current_anim_def.frames[current_step]
            observed_frames.append(frame_idx)
            pet._on_animation_tick()

        # Check that the first loop matches expected sequence
        assert observed_frames[:len(expected_sequence)] == expected_sequence, (
            f"Expected {expected_sequence}, got {observed_frames[:len(expected_sequence)]}"
        )
        
        # Check that the second loop repeats identically
        assert observed_frames[len(expected_sequence):] == expected_sequence, (
            f"Expected loop repetition {expected_sequence}, got {observed_frames[len(expected_sequence):]}"
        )
        
        pet.close()


if __name__ == "__main__":
    test_idle_animation_sequence()
    print("test_idle_animation: ALL PASSED")
