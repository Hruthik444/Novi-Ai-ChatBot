"""Tests for SpriteManager and animation slicing."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication
from animation.sprite_manager import SpriteManager


def test_sprite_manager():
    app = QApplication.instance() or QApplication(sys.argv)
    manager = SpriteManager()
    
    # Verify 16 frames were extracted
    assert len(manager.frames) == 16, f"Expected 16 frames, got {len(manager.frames)}"
    
    # Verify each frame is a valid non-null pixmap
    for i, frame in enumerate(manager.frames):
        assert not frame.isNull(), f"Frame {i} is null"
        assert frame.width() > 0, f"Frame {i} width is 0"
        assert frame.height() > 0, f"Frame {i} height is 0"

    # Verify animations
    for anim_name in ["idle", "thinking", "talking", "happy", "greeting"]:
        anim = manager.get_animation(anim_name)
        assert anim is not None, f"Animation '{anim_name}' definition missing"
        assert len(anim.frames) > 0, f"Animation '{anim_name}' has no frames"
        for idx in anim.frames:
            assert 0 <= idx < 16, f"Frame index {idx} out of bounds in animation '{anim_name}'"


if __name__ == "__main__":
    test_sprite_manager()
    print("test_sprite_manager: ALL PASSED")
