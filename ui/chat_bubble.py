"""Chat bubble widgets for user, assistant (Novi), and error messages."""

from PySide6.QtWebEngineWidgets import QWebEngineView
from datetime import datetime
import html
from typing import List, Optional
from PySide6.QtCore import QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ui.markdown_renderer import parse_message_segments, render_markdown_html

UI_FONT_FAMILIES = ["Segoe UI Variable", "Segoe UI"]


def chat_font(point_size: int, weight: QFont.Weight = QFont.Normal) -> QFont:
    """Return the preferred Windows system font with a stable fallback."""
    font = QFont()
    font.setFamilies(UI_FONT_FAMILIES)
    font.setPointSize(point_size)
    font.setWeight(weight)
    return font


class CodeBlockWidget(QFrame):
    """Sleek dark code box with language header and one-click copy button."""

    def __init__(self, code: str, language: str = "code", parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.code = code
        self.language = language or "code"
        self._init_ui()

    def _init_ui(self) -> None:
        self.setObjectName("code_block")
        self.setStyleSheet("""
            QFrame#code_block {
                background-color: #0a0a10;
                border: 1px solid #1e1e2c;
                border-radius: 6px;
            }
        """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header bar
        header = QFrame()
        header.setFixedHeight(22)
        header.setStyleSheet("""
            background-color: #12121c;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            border-bottom: 1px solid #1e1e2c;
        """)
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(6, 2, 6, 2)
        h_layout.setSpacing(4)

        self.lang_label = QLabel(self.language.upper())
        self.lang_label.setFont(chat_font(8, QFont.Bold))
        self.lang_label.setStyleSheet("color: #7dd3fc;")
        h_layout.addWidget(self.lang_label)

        h_layout.addStretch()

        self.copy_btn = QPushButton("Copy")
        self.copy_btn.setFont(chat_font(8, QFont.Bold))
        self.copy_btn.setCursor(Qt.PointingHandCursor)
        self.copy_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #94a3b8;
                border: 1px solid #27273a;
                border-radius: 3px;
                padding: 0px 5px;
                font-size: 7.5pt;
            }
            QPushButton:hover {
                background-color: #1f1f30;
                color: #38bdf8;
                border-color: #38bdf8;
            }
        """)
        self.copy_btn.clicked.connect(self._copy_code)
        h_layout.addWidget(self.copy_btn)

        layout.addWidget(header)

        # Code content edit (read-only, auto-height)
        self.text_edit = QPlainTextEdit(self.code)
        self.text_edit.setReadOnly(True)
        self.text_edit.setFont(QFont("Consolas", 8))
        self.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.text_edit.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.text_edit.setStyleSheet("""
            QPlainTextEdit {
                background-color: #0a0a10;
                color: #e2e8f0;
                border: none;
                border-bottom-left-radius: 6px;
                border-bottom-right-radius: 6px;
                padding: 4px 6px;
            }
        """)

        # Calculate appropriate height for code block lines
        line_count = len(self.code.splitlines()) or 1
        font_metrics = self.text_edit.fontMetrics()
        line_height = font_metrics.lineSpacing()
        total_height = min(180, max(32, line_count * line_height + 12))
        self.text_edit.setFixedHeight(total_height)
        if line_count * line_height + 12 > 180:
            self.text_edit.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)

        layout.addWidget(self.text_edit)

    def _copy_code(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(self.code)
            self.copy_btn.setText("✓ Copied!")
            QTimer.singleShot(1500, lambda: self.copy_btn.setText("Copy"))


class ChatBubble(QWidget):
    """Message bubble supporting formatted markdown, code blocks, and streaming."""

    def __init__(
        self,
        text: str,
        is_user: bool = False,
        is_error: bool = False,
        timestamp: str | None = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.is_user = is_user
        self.is_error = is_error
        self.raw_text = text
        self.time_str = timestamp or datetime.now().strftime("%H:%M")

        self.bubble_frame: Optional[QFrame] = None
        self.content_layout: Optional[QVBoxLayout] = None
        self.text_label: Optional[QLabel] = None
        self.code_blocks: List[CodeBlockWidget] = []

        self._init_ui()
        self._render_content()

    def _init_ui(self) -> None:
        root_layout = QHBoxLayout(self)
        root_layout.setContentsMargins(1, 1, 1, 1)
        root_layout.setSpacing(2)

        self.bubble_frame = QFrame()
        self.bubble_frame.setObjectName("bubble_frame")
        self.content_layout = QVBoxLayout(self.bubble_frame)
        self.content_layout.setContentsMargins(8, 5, 8, 5)
        self.content_layout.setSpacing(3)

        # Header with Sender, Time, and Copy
        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 1)
        header_layout.setSpacing(4)

        sender_title = "You" if self.is_user else ("Alert" if self.is_error else "Novi")
        sender_label = QLabel(sender_title)
        sender_label.setFont(chat_font(8, QFont.Bold))

        time_label = QLabel(self.time_str)
        time_label.setFont(chat_font(7))

        if self.is_user:
            sender_label.setStyleSheet("color: #dbeafe;")
            time_label.setStyleSheet("color: rgba(255, 255, 255, 0.50);")
        elif self.is_error:
            sender_label.setStyleSheet("color: #f87171;")
            time_label.setStyleSheet("color: #fca5a5;")
        else:
            sender_label.setStyleSheet("color: #38bdf8;")
            time_label.setStyleSheet("color: #64748b;")

        header_layout.addWidget(sender_label)
        header_layout.addWidget(time_label)
        header_layout.addStretch()

        copy_btn = QPushButton("Copy")
        copy_btn.setFont(chat_font(7))
        copy_btn.setCursor(Qt.PointingHandCursor)
        copy_btn.setToolTip("Copy full message")
        copy_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #64748b;
                border: none;
                padding: 0px 2px;
            }
            QPushButton:hover { color: #38bdf8; }
        """)
        copy_btn.clicked.connect(self._copy_to_clipboard)
        header_layout.addWidget(copy_btn)

        self.content_layout.addLayout(header_layout)

        # Frame Styling
        if self.is_user:
            self.bubble_frame.setStyleSheet("""
                QFrame#bubble_frame {
                    background-color: #2563eb;
                    border-radius: 11px;
                    border-top-right-radius: 2px;
                }
                QLabel { color: #ffffff; }
            """)
            root_layout.addStretch()
            root_layout.addWidget(self.bubble_frame, 0, Qt.AlignRight)
        elif self.is_error:
            self.bubble_frame.setStyleSheet("""
                QFrame#bubble_frame {
                    background-color: #221215;
                    border-radius: 11px;
                    border-top-left-radius: 2px;
                    border: 1px solid #7f1d1d;
                }
                QLabel { color: #fca5a5; }
            """)
            root_layout.addWidget(self.bubble_frame, 0, Qt.AlignLeft)
            root_layout.addStretch()
        else:
            self.bubble_frame.setStyleSheet("""
                QFrame#bubble_frame {
                    background-color: #141420;
                    border-radius: 11px;
                    border-top-left-radius: 2px;
                    border: 1px solid #222234;
                }
                QLabel { color: #e2e8f0; }
            """)
            root_layout.addWidget(self.bubble_frame, 0, Qt.AlignLeft)
            root_layout.addStretch()

        self.bubble_frame.setMaximumWidth(360)

    def _render_content(self) -> None:
        """Render text segments and code blocks."""
        if not self.content_layout:
            return

        # Clear existing content rows (leave header at index 0)
        self.code_blocks = []
        while self.content_layout.count() > 1:
            item = self.content_layout.takeAt(1)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        if self.is_user or self.is_error:
            # User and Error bubbles use plain formatted label
            label = QLabel(self.raw_text)
            label.setFont(chat_font(10))
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.content_layout.addWidget(label)
            self.text_label = label
            return

        # Assistant bubble (Novi): rich markdown rendering and code blocks
        segments = parse_message_segments(self.raw_text)
        if not segments:
            label = QLabel("")
            self.content_layout.addWidget(label)
            self.text_label = label
            return

        for kind, content, lang in segments:
            if kind == "code":
                code_box = CodeBlockWidget(code=content.strip(), language=lang)
                self.code_blocks.append(code_box)
                self.content_layout.addWidget(code_box)
            else:
                label = QLabel()
                label.setFont(chat_font(10))
                label.setWordWrap(True)
                label.setTextFormat(Qt.RichText)
                label.setTextInteractionFlags(Qt.TextSelectableByMouse)
                label.setText(render_markdown_html(content))
                self.content_layout.addWidget(label)
                self.text_label = label

    def update_text(self, text: str) -> None:
        """Update full text of bubble and re-render."""
        self.raw_text = text
        self._render_content()

    def append_text(self, chunk: str) -> None:
        """Append streamed token chunk and update rendering."""
        self.raw_text += chunk
        self._render_content()

    def _copy_to_clipboard(self) -> None:
        clipboard = QApplication.clipboard()
        if clipboard:
            clipboard.setText(self.raw_text)


class LoadingBubble(QWidget):
    """Pulsating dot indicator when Novi is thinking."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._dot_step = 0
        self._timer: Optional[QTimer] = None
        self._init_ui()

    def _init_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)

        frame = QFrame()
        frame.setStyleSheet("""
            background-color: #141420;
            border-radius: 10px;
            border-top-left-radius: 2px;
            border: 1px solid #222234;
            padding: 3px 8px;
        """)
        f_layout = QHBoxLayout(frame)
        f_layout.setContentsMargins(6, 3, 6, 3)
        f_layout.setSpacing(5)

        self.label = QLabel("Novi is Thinking ● · ·")
        self.label.setFont(chat_font(8, QFont.Bold))
        self.label.setStyleSheet("color: #38bdf8;")
        f_layout.addWidget(self.label)

        layout.addWidget(frame, 0, Qt.AlignLeft)
        layout.addStretch()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update_dots)
        self._timer.start(350)

    def update_dots(self) -> None:
        dots = ["● · ·", "· ● ·", "· · ●", "· ● ·"]
        self._dot_step = (self._dot_step + 1) % len(dots)
        self.label.setText(f"Novi is Thinking {dots[self._dot_step]}")

    def closeEvent(self, event) -> None:
        if self._timer and self._timer.isActive():
            self._timer.stop()
        super().closeEvent(event)