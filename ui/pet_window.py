"""Transparent, frameless, draggable desktop pet window."""

from typing import Optional
from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QContextMenuEvent, QCursor, QMouseEvent, QPainter, QPaintEvent, QPixmap
from PySide6.QtWidgets import QMenu, QWidget, QApplication

from animation.animation_config import AnimationDefinition
from animation.sprite_manager import SpriteManager
from app.config import AppConfig


class PetWindow(QWidget):
    """Frameless transparent window displaying the animated pet."""

    # Signals
    pet_clicked = Signal()
    pet_moved = Signal(QRect)
    pet_resized = Signal(QRect, float)
    settings_requested = Signal()

    def __init__(self, sprite_manager: SpriteManager, config: AppConfig) -> None:
        super().__init__()
        self.sprite_manager = sprite_manager
        self.config = config

        # Window state
        self._padding: int = 12  # Forgiving transparent click/drag margin around pet
        self._scale: float = self.config.pet_scale
        self._is_always_on_top: bool = self.config.always_on_top
        self._current_state: str = self.config.default_state
        self._current_anim_def: Optional[AnimationDefinition] = None
        self._anim_frame_step: int = 0
        self._current_pixmap: Optional[QPixmap] = None

        # Dragging state
        self._is_dragging: bool = False
        self._drag_start_pos: QPoint = QPoint()
        self._drag_threshold_crossed: bool = False

        # Configure window flags and transparency
        self._init_window()

        # Animation timer
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_animation_tick)

        # Start default animation
        self.set_state(self._current_state)

        # Place initially at bottom-right of primary screen
        self._position_on_screen()

    def _init_window(self) -> None:
        """Set up frameless, transparent, stays-on-top window flags."""
        flags = Qt.FramelessWindowHint | Qt.SubWindow
        if self._is_always_on_top:
            flags |= Qt.WindowStaysOnTopHint

        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_NoSystemBackground, True)

        # Allow mouse tracking
        self.setMouseTracking(True)
        self.setCursor(QCursor(Qt.PointingHandCursor))

    def _position_on_screen(self) -> None:
        """Position pet near bottom right corner of the primary screen."""
        screen = QApplication.primaryScreen()
        if screen:
            screen_geom = screen.availableGeometry()
            target_x = screen_geom.right() - int(self.width() * 1.2) - 40
            target_y = screen_geom.bottom() - int(self.height() * 1.2) - 40
            self.move(max(screen_geom.left(), target_x), max(screen_geom.top(), target_y))

    def set_scale(self, scale: float) -> None:
        """Change pet scale and resize window."""
        self._scale = max(0.2, min(2.5, scale))
        self.config.pet_scale = self._scale
        self._update_current_pixmap()
        self.update()
        self.pet_resized.emit(self.geometry(), self._scale)

    def set_always_on_top(self, enable: bool) -> None:
        """Toggle always on top flag."""
        self._is_always_on_top = enable
        self.config.always_on_top = enable

        pos = self.pos()
        self.setWindowFlag(Qt.WindowStaysOnTopHint, enable)
        self.show()
        self.move(pos)

    def set_state(self, state_name: str) -> None:
        """Change pet animation state (e.g. idle, thinking, talking, happy)."""
        anim_def = self.sprite_manager.get_animation(state_name)
        if not anim_def:
            print(f"[PetWindow] Animation '{state_name}' not found, falling back to 'idle'")
            state_name = "idle"
            anim_def = self.sprite_manager.get_animation("idle")

        self._current_state = state_name
        self._current_anim_def = anim_def
        self._anim_frame_step = 0

        # Update speed and restart timer
        interval = anim_def.speed_ms if anim_def and anim_def.speed_ms else self.config.animation_speed_ms
        self._anim_timer.stop()
        self._anim_timer.start(interval)

        self._update_current_pixmap()
        self.update()

    def _on_animation_tick(self) -> None:
        """Advance animation frame."""
        if not self._current_anim_def or not self._current_anim_def.frames:
            return

        self._anim_frame_step += 1
        num_frames = len(self._current_anim_def.frames)

        if self._anim_frame_step >= num_frames:
            if self._current_anim_def.loop:
                self._anim_frame_step = 0
            else:
                # Transition to next state if defined, else stop at last frame
                next_st = self._current_anim_def.next_state or "idle"
                self.set_state(next_st)
                return

        self._update_current_pixmap()
        self.update()

    def _update_current_pixmap(self) -> None:
        """Retrieve current frame and scale it."""
        if not self._current_anim_def or not self._current_anim_def.frames:
            raw_frame = self.sprite_manager.get_frame(0)
        else:
            frame_idx = self._current_anim_def.frames[self._anim_frame_step]
            raw_frame = self.sprite_manager.get_frame(frame_idx)

        # Scale frame
        scaled_w = max(1, int(raw_frame.width() * self._scale))
        scaled_h = max(1, int(raw_frame.height() * self._scale))

        self._current_pixmap = raw_frame.scaled(
            scaled_w,
            scaled_h,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

        # Adjust window size to match pixmap + forgiving padding
        target_size = QSize(
            self._current_pixmap.width() + self._padding * 2,
            self._current_pixmap.height() + self._padding * 2,
        )
        if self.size() != target_size:
            self.setFixedSize(target_size)

    # --- Paint Event ---

    def paintEvent(self, event: QPaintEvent) -> None:
        """Draw transparent pet pixmap centered with forgiving click margin."""
        if not self._current_pixmap:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.drawPixmap(self._padding, self._padding, self._current_pixmap)

    # --- Mouse Events for Dragging & Interaction ---

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._is_dragging = True
            self._drag_threshold_crossed = False
            self._drag_start_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._is_dragging and (event.buttons() & Qt.LeftButton):
            new_pos = event.globalPosition().toPoint() - self._drag_start_pos
            if (new_pos - self.pos()).manhattanLength() > 3:
                self._drag_threshold_crossed = True
            self.move(new_pos)
            self.pet_moved.emit(self.geometry())
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._is_dragging = False
            if not self._drag_threshold_crossed:
                # Registered as a click
                self.pet_clicked.emit()
                self._on_pet_clicked()
            event.accept()

    def _on_pet_clicked(self) -> None:
        """Handle pet click interaction."""
        print(f"[PetWindow] Pet clicked! Current state: {self._current_state}")
        # If currently idle, briefly play greeting / happy expression
        if self._current_state == "idle":
            self.set_state("greeting")

    # --- Context Menu ---

    def contextMenuEvent(self, event: QContextMenuEvent) -> None:
        """Show right-click context menu."""
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1e1e24;
                color: #ffffff;
                border: 1px solid #333340;
                border-radius: 8px;
                padding: 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 13px;
            }
            QMenu::item {
                padding: 6px 24px 6px 12px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #3b82f6;
            }
            QMenu::separator {
                height: 1px;
                background-color: #333340;
                margin: 4px 6px;
            }
        """)

        # Open/Toggle Chat action
        chat_action = QAction("Chat with Novi", self)
        chat_action.triggered.connect(self.pet_clicked.emit)
        menu.addAction(chat_action)

        # Settings action
        settings_action = QAction("Settings...", self)
        settings_action.triggered.connect(self.settings_requested.emit)
        menu.addAction(settings_action)

        menu.addSeparator()

        # Always on top action
        top_action = QAction("Always on Top", self)
        top_action.setCheckable(True)
        top_action.setChecked(self._is_always_on_top)
        top_action.triggered.connect(lambda checked: self.set_always_on_top(checked))
        menu.addAction(top_action)

        # Scale submenu
        scale_menu = menu.addMenu("Size")
        scale_options = [
            ("Mini (28%)", 0.28),
            ("Small (38%)", 0.38),
            ("Normal (50%)", 0.50),
            ("Large (65%)", 0.65),
        ]
        for label, val in scale_options:
            action = QAction(label, self)
            action.setCheckable(True)
            action.setChecked(abs(self._scale - val) < 0.04)
            action.triggered.connect(lambda _, s=val: self.set_scale(s))
            scale_menu.addAction(action)

        # Reset position
        reset_action = QAction("Reset Position", self)
        reset_action.triggered.connect(self._position_on_screen)
        menu.addAction(reset_action)

        menu.addSeparator()

        # Exit action
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(QApplication.instance().quit)
        menu.addAction(exit_action)

        menu.exec(event.globalPos())
