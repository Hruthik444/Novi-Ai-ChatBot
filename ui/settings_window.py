"""Settings window for customizing Ollama, pet appearance, and persona."""

from typing import Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ai.ollama_client import OllamaClient
from app.config import AppConfig


class SettingsWindow(QWidget):
    """Floating settings dialog."""

    settings_saved = Signal(dict)

    def __init__(self, config: AppConfig, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.config = config
        self._init_window()
        self._init_ui()
        self._load_values()

    def _init_window(self) -> None:
        self.setWindowTitle("Novi — Settings")
        self.setWindowFlags(Qt.Window | Qt.WindowStaysOnTopHint)
        self.resize(460, 560)
        self.setStyleSheet("""
            QWidget {
                background-color: #16161c;
                color: #e2e8f0;
                font-family: 'Segoe UI', sans-serif;
                font-size: 12px;
            }
            QLabel {
                color: #cbd5e1;
            }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QPlainTextEdit {
                background-color: #20202a;
                border: 1px solid #333342;
                border-radius: 6px;
                padding: 5px 8px;
                color: #f8fafc;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit:focus {
                border-color: #3b82f6;
            }
            QCheckBox {
                color: #e2e8f0;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border-radius: 4px;
                border: 1px solid #3b82f6;
                background-color: #20202a;
            }
            QCheckBox::indicator:checked {
                background-color: #3b82f6;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #2a2a36;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #3b82f6;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                width: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
            }
        """)

    def _init_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(14)

        # Header Title
        title_label = QLabel("⚙️ Pet & AI Settings")
        title_label.setFont(QFont("Segoe UI", 13, QFont.Bold))
        title_label.setStyleSheet("color: #ffffff; margin-bottom: 4px;")
        main_layout.addWidget(title_label)

        # Form layout
        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignLeft)

        # Ollama URL
        self.url_edit = QLineEdit()
        form.addRow("Ollama URL:", self.url_edit)

        # Ollama Model & Detect button
        model_layout = QHBoxLayout()
        self.model_combo = QComboBox()
        self.model_combo.setEditable(True)
        model_layout.addWidget(self.model_combo, 1)

        self.detect_models_btn = QPushButton("Refresh")
        self.detect_models_btn.setCursor(Qt.PointingHandCursor)
        self.detect_models_btn.setStyleSheet("""
            QPushButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 5px 10px;
            }
            QPushButton:hover { background-color: #1d4ed8; }
        """)
        self.detect_models_btn.clicked.connect(self._detect_models)
        model_layout.addWidget(self.detect_models_btn)
        form.addRow("Model Name:", model_layout)

        # Connection status label
        self.status_label = QLabel("Click Test or Refresh to check Ollama status")
        self.status_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        form.addRow("", self.status_label)

        # Temperature
        self.temp_spin = QDoubleSpinBox()
        self.temp_spin.setRange(0.0, 1.5)
        self.temp_spin.setSingleStep(0.1)
        form.addRow("Temperature:", self.temp_spin)

        # Streaming Toggle
        self.stream_check = QCheckBox("Stream responses token-by-token")
        form.addRow("Streaming:", self.stream_check)

        # Separator
        sep1 = QFrame()
        sep1.setFrameShape(QFrame.HLine)
        sep1.setStyleSheet("background-color: #262632; max-height: 1px;")
        form.addRow(sep1)

        # Pet Scale
        scale_layout = QHBoxLayout()
        self.scale_slider = QSlider(Qt.Horizontal)
        self.scale_slider.setRange(20, 100)
        self.scale_label = QLabel("38%")
        self.scale_label.setFixedWidth(40)
        self.scale_slider.valueChanged.connect(lambda v: self.scale_label.setText(f"{v}%"))
        scale_layout.addWidget(self.scale_slider, 1)
        scale_layout.addWidget(self.scale_label)
        form.addRow("Pet Scale:", scale_layout)

        # Always on top
        self.always_on_top_check = QCheckBox("Keep pet always on top")
        form.addRow("Window:", self.always_on_top_check)

        # Animation speed
        self.anim_speed_spin = QSpinBox()
        self.anim_speed_spin.setRange(50, 500)
        self.anim_speed_spin.setSingleStep(25)
        self.anim_speed_spin.setSuffix(" ms")
        form.addRow("Anim Speed:", self.anim_speed_spin)

        # Separator
        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet("background-color: #262632; max-height: 1px;")
        form.addRow(sep2)

        # History context limit
        self.history_limit_spin = QSpinBox()
        self.history_limit_spin.setRange(2, 50)
        self.history_limit_spin.setSuffix(" messages")
        form.addRow("History Limit:", self.history_limit_spin)

        main_layout.addLayout(form)
        main_layout.addStretch()

        # Bottom buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #262632;
                color: #cbd5e1;
                border: 1px solid #383848;
                border-radius: 6px;
                padding: 7px 16px;
            }
            QPushButton:hover { background-color: #323242; }
        """)
        self.cancel_btn.clicked.connect(self.close)
        btn_layout.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("Save & Apply")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #3b82f6;
                color: #ffffff;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 7px 18px;
            }
            QPushButton:hover { background-color: #2563eb; }
        """)
        self.save_btn.clicked.connect(self._save_settings)
        btn_layout.addWidget(self.save_btn)

        main_layout.addLayout(btn_layout)

    def _load_values(self) -> None:
        self.url_edit.setText(self.config.ollama_url)
        current_model = self.config.ollama_model
        if self.model_combo.findText(current_model) == -1 and current_model:
            self.model_combo.addItem(current_model)
        self.model_combo.setCurrentText(current_model)
        self.temp_spin.setValue(float(self.config.get("temperature", 0.7)))
        self.stream_check.setChecked(bool(self.config.get("stream", True)))

        scale_pct = int(self.config.pet_scale * 100)
        self.scale_slider.setValue(scale_pct)
        self.scale_label.setText(f"{scale_pct}%")

        self.always_on_top_check.setChecked(self.config.always_on_top)
        self.anim_speed_spin.setValue(self.config.animation_speed_ms)
        self.history_limit_spin.setValue(int(self.config.get("history_limit", 20)))

        # Automatically discover installed models on opening Settings
        self._detect_models()

    def _detect_models(self) -> None:
        url = self.url_edit.text().strip()
        client = OllamaClient(base_url=url)
        is_ok, msg, models = client.check_connection()
        if is_ok:
            self.status_label.setText(f"✓ Ollama connected ({len(models)} models available)")
            self.status_label.setStyleSheet("color: #4ade80; font-size: 11px;")
            self.model_combo.clear()
            for m in models:
                self.model_combo.addItem(m)
            if self.config.ollama_model in models:
                self.model_combo.setCurrentText(self.config.ollama_model)
        else:
            self.status_label.setText(f"✕ {msg}")
            self.status_label.setStyleSheet("color: #f87171; font-size: 11px;")

    def _save_settings(self) -> None:
        # Save to AppConfig
        self.config.set("ollama_url", self.url_edit.text().strip())
        self.config.set("ollama_model", self.model_combo.currentText().strip())
        self.config.set("temperature", self.temp_spin.value())
        self.config.set("stream", self.stream_check.isChecked())
        self.config.pet_scale = self.scale_slider.value() / 100.0
        self.config.always_on_top = self.always_on_top_check.isChecked()
        self.config.animation_speed_ms = self.anim_speed_spin.value()
        self.config.set("history_limit", self.history_limit_spin.value())
        self.config.save()

        self.settings_saved.emit(self.config._data)
        self.close()
