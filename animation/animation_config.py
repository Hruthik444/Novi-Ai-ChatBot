"""Configurable animation definitions and grid parameters."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class AnimationDefinition:
    """Represents a single animation sequence."""
    frames: List[int]
    speed_ms: Optional[int] = None  # Override default speed if specified
    loop: bool = True
    next_state: Optional[str] = None  # If not loop, transition to this state when done


# 4x4 grid configuration for the 16-frame pet sprite sheet:
# Row 0 (0-3):   Idle frames
# Row 1 (4-7):   Thinking frames
# Row 2 (8-11):  Talking frames
# Row 3 (12-15): Expressions (Happy, Confused, Error, Greeting)
DEFAULT_GRID = {
    "rows": 4,
    "cols": 4,
    "total_frames": 16,
}

ANIMATION_DEFINITIONS: Dict[str, AnimationDefinition] = {
    "idle": AnimationDefinition(
        frames=[0, 1, 2, 3, 2, 1],
        speed_ms=220,
        loop=True,
    ),
    "thinking": AnimationDefinition(
        frames=[4, 5, 6, 7, 6, 5],
        speed_ms=200,
        loop=True,
    ),
    "talking": AnimationDefinition(
        frames=[8, 9, 10, 11, 10, 9],
        speed_ms=160,
        loop=True,
    ),
    "happy": AnimationDefinition(
        frames=[12, 13, 12],
        speed_ms=240,
        loop=False,
        next_state="idle",
    ),
    "confused": AnimationDefinition(
        frames=[13, 14, 13],
        speed_ms=250,
        loop=False,
        next_state="idle",
    ),
    "error": AnimationDefinition(
        frames=[14, 15, 14],
        speed_ms=250,
        loop=False,
        next_state="idle",
    ),
    "greeting": AnimationDefinition(
        frames=[15, 12, 15],
        speed_ms=240,
        loop=False,
        next_state="idle",
    ),
    "listening": AnimationDefinition(
        frames=[0, 1, 0],
        speed_ms=250,
        loop=True,
    ),
    "sleeping": AnimationDefinition(
        frames=[0, 1],
        speed_ms=600,
        loop=True,
    ),
}
