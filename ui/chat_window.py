"""Compact, modern chat window for Novi with rich markdown, code blocks, and subtle controls."""

from typing import Optional
from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QKeyEvent, QMouseEvent, QPainter, QPen, QPolygon
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ui.chat_bubble import ChatBubble, LoadingBubble

UI_FONT_FAMILIES = ["Segoe UI Variable", "Segoe UI"]


def chat_font(point_size: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    """Return the preferred Windows system font with a stable fallback."""
    font = QFont()
    font.setFamilies(UI_FONT_FAMILIES)
    font.setPointSize(point_size)
    font.setWeight(weight)
    return font


class ChatInputEdit(QPlainTextEdit):
    """Compact input edit: Enter = send, Shift+Enter = newline."""

    return_pressed = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setTabChangesFocus(True)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if event.modifiers() & Qt.ShiftModifier:
                super().keyPressEvent(event)
            else:
                self.return_pressed.emit()
                event.accept()
                return
        else:
            super().keyPressEvent(event)


class SendButton(QPushButton):
    """Circular send button with a crisp, centered paper-plane icon."""

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#ffffff"), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(QColor("#ffffff"))
        painter.drawPolygon(QPolygon([QPoint(8, 8), QPoint(23, 15), QPoint(8, 22), QPoint(11, 16)]))
        painter.setPen(QPen(QColor("#2563eb"), 1.5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawLine(11, 16, 16, 16)


class MicButton(QPushButton):
    """Compact microphone control with an explicit listening state."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._is_listening = False

    def set_listening(self, is_listening: bool) -> None:
        self._is_listening = is_listening
        self.setToolTip("Stop listening" if is_listening else "Speak to Novi")
        self.setStyleSheet(self._style_sheet())
        self.update()

    def _style_sheet(self) -> str:
        background = "#0e7490" if self._is_listening else "#1d2438"
        hover = "#0891b2" if self._is_listening else "#27324a"
        return f"""
            QPushButton {{
                background-color: {background}; color: #ffffff; border: none;
                border-radius: 15px;
            }}
            QPushButton:hover {{ background-color: {hover}; }}
        """

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(QColor("#ffffff"), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(12, 6, 6, 11, 3, 3)
        painter.drawArc(8, 11, 14, 11, 0, -180 * 16)
        painter.drawLine(15, 22, 15, 25)
        painter.drawLine(11, 25, 19, 25)


class ChatWindow(QWidget):
    """Compact floating chat interface for Novi with isolated stream state."""

    message_sent = Signal(str)
    settings_clicked = Signal()
    mic_clicked = Signal()

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._drag_pos: Optional[QPoint] = None
        self._base_chat_size = (450, 590)
        self._loading_bubble: Optional[LoadingBubble] = None
        self._current_stream_bubble: Optional[ChatBubble] = None
        self._scroll_pending: bool = False
        self._applying_scroll: bool = False

        self._init_window()
        self._init_ui()

    def _init_window(self) -> None:
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.SubWindow
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        # Larger while remaining a compact companion window.
        self.resize(*self._base_chat_size)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(2, 2, 2, 2)

        # Sleek dark card container
        self.bg_frame = QFrame()
        self.bg_frame.setObjectName("chat_bg")
        self.bg_frame.setStyleSheet("""
            QFrame#chat_bg {
                background-color: #0d0d14;
                border: 1px solid #1e1e2c;
                border-radius: 16px;
            }
        """)
        bg_layout = QVBoxLayout(self.bg_frame)
        bg_layout.setContentsMargins(12, 10, 12, 10)
        bg_layout.setSpacing(8)

        # --- Header (Clean, minimal, no divider line below) ---
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(5, 3, 5, 2)
        header_layout.setSpacing(7)

        # Title: Online dot + Novi
        title_label = QLabel("<span style='color: #10b981; font-size: 8pt;'>●</span>  <b>Novi</b>")
        title_label.setFont(chat_font(10, QFont.Bold))
        title_label.setStyleSheet("color: #f1f5f9;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        # Settings button
        self.settings_btn = QPushButton("⚙")
        self.settings_btn.setFont(chat_font(9))
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.setToolTip("Settings")
        self.settings_btn.setFixedSize(20, 20)
        self.settings_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #64748b;
                border: none;
                border-radius: 4px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #181826;
                color: #38bdf8;
            }
        """)
        self.settings_btn.clicked.connect(self.settings_clicked.emit)
        header_layout.addWidget(self.settings_btn)

        # Clear conversation button
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setFont(chat_font(8, QFont.Bold))
        self.clear_btn.setCursor(Qt.PointingHandCursor)
        self.clear_btn.setToolTip("Clear conversation history")
        self.clear_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #64748b;
                border: none;
                border-radius: 4px;
                padding: 1px 5px;
                font-size: 7.5pt;
            }
            QPushButton:hover {
                background-color: #181826;
                color: #f87171;
            }
        """)
        self.clear_btn.clicked.connect(self.clear_messages)
        header_layout.addWidget(self.clear_btn)

        # Subtle close control (minimal, no large red rectangle)
        self.close_btn = QPushButton("✕")
        self.close_btn.setFont(chat_font(8, QFont.Bold))
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setToolTip("Close chat (Esc)")
        self.close_btn.setFixedSize(18, 18)
        self.close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #55556a;
                border: none;
                border-radius: 9px;
                font-size: 8pt;
            }
            QPushButton:hover {
                background-color: #ef4444;
                color: #ffffff;
            }
        """)
        self.close_btn.clicked.connect(self.hide_chat)
        header_layout.addWidget(self.close_btn)

        bg_layout.addLayout(header_layout)
        # Note: Long divider line below header is completely removed as requested!

        # --- Scrollable Messages Area ---
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        v_bar = self.scroll_area.verticalScrollBar()
        if v_bar:
            v_bar.rangeChanged.connect(self._on_scroll_range_changed)
            v_bar.valueChanged.connect(self._on_scroll_value_changed)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 3px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #252536;
                border-radius: 1px;
                min-height: 14px;
            }
            QScrollBar::handle:vertical:hover {
                background: #38bdf8;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
                background: transparent;
                border: none;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

        # Container for message bubbles
        self.messages_container = QWidget()
        self.messages_container.setStyleSheet("background: transparent;")
        self.messages_layout = QVBoxLayout(self.messages_container)
        self.messages_layout.setContentsMargins(1, 4, 1, 4)
        self.messages_layout.setSpacing(7)

        # --- Visually Appealing Empty State Greeting ---
        self.empty_state_frame = QFrame()
        self.empty_state_frame.setObjectName("empty_state")
        self.empty_state_label = self.empty_state_frame  # Backwards compatibility alias
        self.empty_state_frame.setStyleSheet("""
            QFrame#empty_state {
                background-color: #12121c;
                border: 1px solid #1c1c2a;
                border-radius: 12px;
                padding: 10px;
                margin: 16px 4px;
            }
        """)
        empty_layout = QVBoxLayout(self.empty_state_frame)
        empty_layout.setContentsMargins(8, 8, 8, 8)
        empty_layout.setSpacing(6)

        greet_title = QLabel("✨ <b>Hey, I'm Novi!</b>")
        greet_title.setFont(chat_font(10, QFont.Bold))
        greet_title.setStyleSheet("color: #f8fafc;")
        empty_layout.addWidget(greet_title)

        greet_desc = QLabel("Your desktop companion. Ask me a question, write code, or explore ideas.")
        greet_desc.setFont(chat_font(9))
        greet_desc.setWordWrap(True)
        greet_desc.setStyleSheet("color: #94a3b8; line-height: 1.3;")
        empty_layout.addWidget(greet_desc)

        # Quick clickable prompt pills
        chips_layout = QHBoxLayout()
        chips_layout.setContentsMargins(0, 4, 0, 0)
        chips_layout.setSpacing(4)

        for prompt_text in ["What time is it?", "Tell me a joke"]:
            chip = QPushButton(prompt_text)
            chip.setFont(chat_font(8))
            chip.setCursor(Qt.PointingHandCursor)
            chip.setStyleSheet("""
                QPushButton {
                    background-color: #1a1a28;
                    color: #7dd3fc;
                    border: 1px solid #28283c;
                    border-radius: 9px;
                    padding: 2px 7px;
                    font-size: 7.5pt;
                }
                QPushButton:hover {
                    background-color: #24243a;
                    border-color: #38bdf8;
                    color: #ffffff;
                }
            """)
            chip.clicked.connect(lambda checked=False, t=prompt_text: self._set_prompt(t))
            chips_layout.addWidget(chip)

        chips_layout.addStretch()
        empty_layout.addLayout(chips_layout)

        self.messages_layout.addWidget(self.empty_state_frame)
        self.messages_layout.addStretch()
        self.scroll_area.setWidget(self.messages_container)
        bg_layout.addWidget(self.scroll_area, 1)

        # --- Compact Input / Composer Area ---
        input_box = QFrame()
        input_box.setObjectName("input_box")
        input_box.setStyleSheet("""
            QFrame#input_box {
                background-color: #12121c;
                border: 1px solid #1e1e2c;
                border-radius: 12px;
                padding: 1px 3px;
            }
            QFrame#input_box:focus-within {
                border-color: #3b82f6;
            }
        """)
        input_layout = QHBoxLayout(input_box)
        input_layout.setContentsMargins(8, 4, 7, 4)
        input_layout.setSpacing(6)

        # Text input
        self.input_edit = ChatInputEdit()
        self.input_edit.setPlaceholderText("Ask Novi... (Enter to send)")
        self.input_edit.setFont(chat_font(10))
        self.input_edit.setMaximumHeight(54)
        self.input_edit.setStyleSheet("""
            QPlainTextEdit {
                background: transparent;
                color: #f1f5f9;
                border: none;
                padding: 2px;
            }
        """)
        self.input_edit.return_pressed.connect(self._on_send_clicked)
        input_layout.addWidget(self.input_edit, 1, Qt.AlignVCenter)

        self.mic_btn = MicButton()
        self.mic_btn.setCursor(Qt.PointingHandCursor)
        self.mic_btn.setFixedSize(30, 30)
        self.mic_btn.set_listening(False)
        self.mic_btn.clicked.connect(self.mic_clicked.emit)
        input_layout.addWidget(self.mic_btn, 0, Qt.AlignVCenter)

        # Compact Send button (24x24 px circular)
        self.send_btn = SendButton()
        self.send_btn.setFont(chat_font(9, QFont.Bold))
        self.send_btn.setCursor(Qt.PointingHandCursor)
        self.send_btn.setToolTip("Send message")
        self.send_btn.setFixedSize(30, 30)
        self.send_btn.setStyleSheet("""
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 15px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #3b82f6;
            }
            QPushButton:pressed {
                background-color: #1d4ed8;
            }
        """)
        self.send_btn.clicked.connect(self._on_send_clicked)
        input_layout.addWidget(self.send_btn, 0, Qt.AlignVCenter)

        bg_layout.addWidget(input_box)
        main_layout.addWidget(self.bg_frame)

    def _set_prompt(self, text: str) -> None:
        """Helper to fill input box from suggestion chips."""
        self.input_edit.setPlainText(text)
        self.input_edit.setFocus()

    def set_microphone_listening(self, is_listening: bool) -> None:
        """Reflect the voice manager's local listening state in the mic control."""
        self.mic_btn.set_listening(is_listening)

    # --- Escape Key to Close ---

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key_Escape:
            self.hide_chat()
            event.accept()
            return
        super().keyPressEvent(event)

    # --- Header Dragging ---

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() & Qt.LeftButton and self._drag_pos is not None:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None

    # --- Positioning Connected to Pet ---

    def set_pet_scale(self, pet_scale: float) -> None:
        """Scale the chat proportionally to the pet's Normal (50%) size."""
        factor = max(0.2, float(pet_scale)) / 0.50
        self.resize(
            round(self._base_chat_size[0] * factor),
            round(self._base_chat_size[1] * factor),
        )

    def position_near_pet(self, pet_geometry: QRect) -> None:
        """Position chat card tightly adjacent to the small pet companion."""
        screen = self.screen()
        screen_geom = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)

        chat_w = self.width()
        chat_h = self.height()
        gap = 6  # Tighter spacing for cohesive companion feel

        screen_mid_x = screen_geom.left() + screen_geom.width() // 2
        pet_mid_x = pet_geometry.center().x()

        if pet_mid_x >= screen_mid_x:
            # Place to the left of the pet
            target_x = pet_geometry.left() - chat_w - gap
            if target_x < screen_geom.left() + 6:
                target_x = screen_geom.left() + 6
        else:
            # Place to the right of the pet
            target_x = pet_geometry.right() + gap
            if target_x + chat_w > screen_geom.right() - 6:
                target_x = screen_geom.right() - chat_w - 6

        # Vertically align with the pet bottom
        target_y = pet_geometry.bottom() - chat_h + 4

        # Screen boundaries clamping
        target_x = max(screen_geom.left() + 6, min(target_x, screen_geom.right() - chat_w - 6))
        target_y = max(screen_geom.top() + 6, min(target_y, screen_geom.bottom() - chat_h - 6))

        self.move(target_x, target_y)

    # --- Message Management ---

    def add_user_message(self, text: str) -> None:
        """Add a user message bubble and scroll to bottom."""
        if not text.strip():
            return

        if not self.empty_state_frame.isHidden():
            self.empty_state_frame.hide()

        bubble = ChatBubble(text=text.strip(), is_user=True)
        self.messages_layout.insertWidget(self.messages_layout.count() - 1, bubble)
        self.scroll_to_bottom()

    def add_assistant_message(self, text: str, is_error: bool = False) -> ChatBubble:
        """Add an assistant (Novi) message bubble with formatted markdown/code."""
        if self._loading_bubble:
            self.set_loading(False)

        if not self.empty_state_frame.isHidden():
            self.empty_state_frame.hide()

        bubble = ChatBubble(text=text.strip(), is_user=False, is_error=is_error)
        self.messages_layout.insertWidget(self.messages_layout.count() - 1, bubble)
        self.scroll_to_bottom()
        return bubble

    def start_assistant_stream(self) -> ChatBubble:
        """Create a fresh bubble for one response, discarding stale stream state."""
        if self._loading_bubble:
            self.set_loading(False)

        if not self.empty_state_frame.isHidden():
            self.empty_state_frame.hide()

        # A response must never be appended to a completed response's bubble.
        self._current_stream_bubble = None
        bubble = ChatBubble(text="", is_user=False, is_error=False)
        self.messages_layout.insertWidget(self.messages_layout.count() - 1, bubble)
        self._current_stream_bubble = bubble
        self.scroll_to_bottom()
        return bubble

    def append_assistant_stream(self, chunk: str) -> None:
        """Append streamed token chunk to the active response bubble."""
        if self._current_stream_bubble:
            self._current_stream_bubble.append_text(chunk)
            self.scroll_to_bottom()

    def finish_assistant_stream(self) -> None:
        """Finalize the active stream and release its temporary UI reference."""
        self.set_loading(False)
        self._current_stream_bubble = None

    def set_loading(self, is_loading: bool) -> None:
        """Display or remove pulsating loading bubble."""
        if is_loading:
            if not self._loading_bubble:
                if not self.empty_state_frame.isHidden():
                    self.empty_state_frame.hide()
                self._loading_bubble = LoadingBubble()
                self.messages_layout.insertWidget(self.messages_layout.count() - 1, self._loading_bubble)
                self.scroll_to_bottom()
        else:
            if self._loading_bubble:
                self._loading_bubble.close()
                self._loading_bubble.deleteLater()
                self._loading_bubble = None

    def _on_scroll_range_changed(self, _min: int, max_val: int) -> None:
        """Keep viewport pinned to the bottom when deferred layouts expand content."""
        if self._scroll_pending:
            v_bar = self.scroll_area.verticalScrollBar()
            if v_bar:
                self._applying_scroll = True
                try:
                    v_bar.setValue(max_val)
                finally:
                    self._applying_scroll = False

    def _on_scroll_value_changed(self, value: int) -> None:
        """Stop auto-pinning if the user manually scrolls up away from the bottom."""
        if self._applying_scroll:
            return
        v_bar = self.scroll_area.verticalScrollBar()
        if v_bar and value < v_bar.maximum() - 4:
            self._scroll_pending = False

    def _apply_scroll_to_bottom(self) -> None:
        if not self._scroll_pending:
            return
        if self.messages_layout:
            self.messages_layout.activate()
        if self.messages_container:
            self.messages_container.adjustSize()
        v_bar = self.scroll_area.verticalScrollBar()
        if v_bar:
            self._applying_scroll = True
            try:
                v_bar.setValue(v_bar.maximum())
            finally:
                self._applying_scroll = False

    def scroll_to_bottom(self) -> None:
        """Ensure latest message is scrolled into view immediately and after deferred layout."""
        self._scroll_pending = True
        self._apply_scroll_to_bottom()
        QApplication.processEvents()
        self._apply_scroll_to_bottom()
        QTimer.singleShot(0, self._apply_scroll_to_bottom)

    def clear_messages(self) -> None:
        """Clear all messages from view and show greeting."""
        if self._loading_bubble:
            self.set_loading(False)

        while self.messages_layout.count() > 2:
            item = self.messages_layout.takeAt(1)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self._current_stream_bubble = None
        self._scroll_pending = False
        self.empty_state_frame.show()

    def hide_chat(self) -> None:
        """Hide the chat window cleanly."""
        self.hide()

    def _on_send_clicked(self) -> None:
        """Handle send action."""
        text = self.input_edit.toPlainText().strip()
        if text:
            self.input_edit.clear()
            # Render the user's message before handing it to the AI request
            # pipeline so the local conversation is immediately visible.
            self.add_user_message(text)
            self.message_sent.emit(text)
