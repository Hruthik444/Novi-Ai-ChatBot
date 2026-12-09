"""Sprite sheet loader and frame slicer using PySide6."""

from pathlib import Path
from typing import Dict, List, Optional
from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QPixmap

from animation.animation_config import ANIMATION_DEFINITIONS, DEFAULT_GRID, AnimationDefinition


class SpriteManager:
    """Manages sprite sheet loading, frame extraction, and animation definitions."""

    def __init__(self, sheet_path: Optional[Path | str] = None, grid_config: Optional[dict] = None) -> None:
        self.grid = grid_config or DEFAULT_GRID
        self.rows = self.grid.get("rows", 4)
        self.cols = self.grid.get("cols", 4)
        self.total_frames = self.grid.get("total_frames", self.rows * self.cols)
        self.animations: Dict[str, AnimationDefinition] = ANIMATION_DEFINITIONS.copy()
        
        self.frames: List[QPixmap] = []
        self._cell_width = 0
        self._cell_height = 0

        self.sheet_path = self._resolve_sheet_path(sheet_path)
        self.load_sheet()

    def _resolve_sheet_path(self, path: Optional[Path | str]) -> Path:
        """Find the sprite sheet on disk."""
        if path:
            p = Path(path)
            if p.exists():
                return p

        # Search standard locations
        search_paths: List[Path] = []
        import sys

        # If running as a frozen executable (PyInstaller)
        if getattr(sys, "frozen", False):
            meipass = getattr(sys, "_MEIPASS", None)
            if meipass:
                search_paths.append(Path(meipass) / "assets" / "pet_spritesheet.png")
                search_paths.append(Path(meipass) / "pet_spritesheet.png")
            exe_dir = Path(sys.executable).parent
            search_paths.append(exe_dir / "assets" / "pet_spritesheet.png")
            search_paths.append(exe_dir / "pet_spritesheet.png")

        search_paths.extend([
            Path("assets/pet_spritesheet.png"),
            Path("pet_spritesheet.png"),
            Path(__file__).resolve().parent.parent / "assets" / "pet_spritesheet.png",
            Path(__file__).resolve().parent.parent / "pet_spritesheet.png",
        ])
        for p in search_paths:
            if p.exists():
                return p

        raise FileNotFoundError("Could not find 'pet_spritesheet.png' in standard project locations.")

    def load_sheet(self) -> None:
        """Load and extract frames from sprite sheet."""
        pixmap = QPixmap(str(self.sheet_path))
        if pixmap.isNull():
            raise ValueError(f"Failed to load image as QPixmap from {self.sheet_path}")

        total_w = pixmap.width()
        total_h = pixmap.height()
        
        # Calculate cell width and height (supports float division rounded to integer rects)
        self.frames = []
        for r in range(self.rows):
            for c in range(self.cols):
                x1 = int(c * (total_w / self.cols))
                y1 = int(r * (total_h / self.rows))
                x2 = int((c + 1) * (total_w / self.cols))
                y2 = int((r + 1) * (total_h / self.rows))
                w = x2 - x1
                h = y2 - y1

                frame = pixmap.copy(QRect(x1, y1, w, h))
                self.frames.append(frame)

        if self.frames:
            self._cell_width = self.frames[0].width()
            self._cell_height = self.frames[0].height()

    def get_frame(self, index: int) -> QPixmap:
        """Get a specific frame by index (0-based)."""
        if not self.frames:
            raise RuntimeError("No frames loaded.")
        clamped_idx = max(0, min(index, len(self.frames) - 1))
        return self.frames[clamped_idx]

    def get_animation(self, name: str) -> Optional[AnimationDefinition]:
        """Get animation sequence definition by state name."""
        return self.animations.get(name.lower())

    @property
    def cell_size(self) -> QSize:
        return QSize(self._cell_width, self._cell_height)
