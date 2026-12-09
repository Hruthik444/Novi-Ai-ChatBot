"""Compact floating intimation bubble shown near the pet when a reply is ready."""

from typing import Optional
from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QFont, QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)

from ui.chat_bubble import chat_font


class NotificationBubble(QWidget):
    """Floating toast pill near the pet that opens chat when clicked."""

    clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._init_window()
        self._init_ui()

    def _init_window(self) -> None:
        flags = Qt.FramelessWindowHint | Qt.SubWindow | Qt.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.setCursor(Qt.PointingHandCursor)

    def _init_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame()
        self.card.setObjectName("notification_card")
        self.card.setStyleSheet("""
            QFrame#notification_card {
                background-color: #111629;
                border: 1px solid #38bdf8;
                border-radius: 14px;
            }
        """)

        layout = QHBoxLayout(self.card)
        layout.setContentsMargins(12, 7, 8, 7)
        layout.setSpacing(8)

        self.dot_label = QLabel("●")
        self.dot_label.setFont(chat_font(8, QFont.Bold))
        self.dot_label.setStyleSheet("color: #38bdf8; background: transparent;")
        layout.addWidget(self.dot_label)

        self.message_label = QLabel("Your message is ready!")
        self.message_label.setFont(chat_font(9, QFont.DemiBold))
        self.message_label.setStyleSheet("color: #f8fafc; background: transparent;")
        layout.addWidget(self.message_label)

        self.close_btn = QPushButton("×")
        self.close_btn.setFixedSize(18, 18)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setToolTip("Dismiss")
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #94a3b8;
                border: none;
                border-radius: 9px;
                font-size: 12px;
                font-weight: bold;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: #1e293b;
                color: #f8fafc;
            }
        """)
        self.close_btn.clicked.connect(self.hide)
        layout.addWidget(self.close_btn)

        outer.addWidget(self.card)
        self.adjustSize()

    def show_near_pet(self, pet_geometry: QRect, text: str = "Your message is ready!") -> None:
        """Display the intimation bubble anchored near the pet."""
        self.message_label.setText(text)
        self.adjustSize()
        self.position_near_pet(pet_geometry)
        self.show()
        self.raise_()

    def position_near_pet(self, pet_geometry: QRect) -> None:
        """Position the bubble centered above the pet, clamped to screen bounds."""
        screen = self.screen()
        screen_geom = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)

        w = self.width()
        h = self.height()
        gap = 8

        target_x = pet_geometry.center().x() - w // 2
        target_x = max(screen_geom.left() + 6, min(target_x, screen_geom.right() - w - 6))

        target_y = pet_geometry.top() - h - gap
        if target_y < screen_geom.top() + 6:
            target_y = min(pet_geometry.bottom() + gap, screen_geom.bottom() - h - 6)

        self.move(target_x, target_y)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self.hide()
            self.clicked.emit()
            event.accept()
            return
        super().mouseReleaseEvent(event)
