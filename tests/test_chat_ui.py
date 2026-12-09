"""Unit and integration tests for Compact Chat UI and Markdown Renderer."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QHBoxLayout

from ui.chat_bubble import ChatBubble, CodeBlockWidget, LoadingBubble
from ui.chat_window import ChatInputEdit, ChatWindow
from ui.markdown_renderer import parse_message_segments, render_markdown_html


def test_markdown_renderer():
    # Test bold, italic, code, headings, lists
    sample = (
        "# Heading 1\n"
        "Here is **bold** text and *italic* text.\n"
        "Here is inline `x = 42` code.\n"
        "- Bullet item 1\n"
        "- Bullet item 2\n"
        "1. Numbered item 1\n"
        "2. Numbered item 2"
    )
    html = render_markdown_html(sample)
    assert "<b>bold</b>" in html
    assert "<i>italic</i>" in html
    assert "font-family: Consolas" in html
    assert "Bullet item 1" in html
    assert "Numbered item 1" in html

    # Test code block splitting
    code_sample = (
        "Here is some python code:\n"
        "```python\n"
        "def hello():\n"
        "    print('world')\n"
        "```\n"
        "And that is it!"
    )
    segments = parse_message_segments(code_sample)
    assert len(segments) == 3
    assert segments[0][0] == "text"
    assert "Here is some python code:" in segments[0][1]
    assert segments[1][0] == "code"
    assert "def hello():" in segments[1][1]
    assert segments[1][2] == "python"
    assert segments[2][0] == "text"
    assert "And that is it!" in segments[2][1]


def test_code_block_widget():
    app = QApplication.instance() or QApplication(sys.argv)
    widget = CodeBlockWidget(code="print('test code')", language="python")
    assert widget.code == "print('test code')"
    assert "PYTHON" in widget.lang_label.text()

    # Test copy button click
    widget.copy_btn.click()
    assert widget.copy_btn.text() == "✓ Copied!"
    copied = QApplication.clipboard().text()
    if copied:
        assert copied == "print('test code')"

    widget.deleteLater()
    app.processEvents()


def test_chat_bubble():
    app = QApplication.instance() or QApplication(sys.argv)

    user_bubble = ChatBubble("Hello from user", is_user=True)
    assert user_bubble.is_user is True
    assert user_bubble.raw_text == "Hello from user"

    code_md = "Check this:\n```python\nval = 100\n```"
    assistant_bubble = ChatBubble(code_md, is_user=False)
    assert assistant_bubble.is_user is False
    assert len(assistant_bubble.code_blocks) == 1
    assert assistant_bubble.code_blocks[0].code == "val = 100"

    user_bubble.deleteLater()
    assistant_bubble.deleteLater()
    app.processEvents()


def test_loading_bubble():
    app = QApplication.instance() or QApplication(sys.argv)
    loading = LoadingBubble()
    assert "Thinking" in loading.label.text()

    # Check dot update
    initial_text = loading.label.text()
    loading.update_dots()
    assert loading.label.text() != initial_text

    loading.deleteLater()
    app.processEvents()


def test_chat_input_edit_keys():
    app = QApplication.instance() or QApplication(sys.argv)
    input_edit = ChatInputEdit()

    enter_fired = []
    input_edit.return_pressed.connect(lambda: enter_fired.append(True))

    # Test plain Enter key press
    enter_event = QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Return, Qt.NoModifier)
    input_edit.keyPressEvent(enter_event)
    assert len(enter_fired) == 1, "Enter key did not emit return_pressed"

    # Test Shift+Enter key press (should insert newline, not fire return_pressed)
    shift_enter_event = QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Return, Qt.ShiftModifier, "\n")
    input_edit.keyPressEvent(shift_enter_event)
    assert len(enter_fired) == 1, "Shift+Enter should not emit return_pressed"

    input_edit.deleteLater()
    app.processEvents()


def test_chat_window_messages_and_lifecycle():
    app = QApplication.instance() or QApplication(sys.argv)
    chat = ChatWindow()
    chat.show()
    assert chat.width() == 450
    assert chat.height() == 590

    # Empty state visible initially
    assert not chat.empty_state_label.isHidden()

    # Add user message
    sent_messages = []
    chat.message_sent.connect(lambda msg: sent_messages.append(msg))

    chat.add_user_message("Test message 1")
    assert not chat.empty_state_label.isVisible()

    # Mic control is beside Send and exposes an explicit listening state.
    mic_clicks = []
    chat.mic_clicked.connect(lambda: mic_clicks.append(True))
    chat.mic_btn.click()
    assert mic_clicks == [True]
    chat.set_microphone_listening(True)
    assert chat.mic_btn._is_listening is True
    chat.set_microphone_listening(False)
    assert chat.mic_btn._is_listening is False

    # Add loading bubble
    chat.set_loading(True)
    assert chat._loading_bubble is not None
    chat.set_loading(False)
    assert chat._loading_bubble is None

    # Add assistant response
    chat.add_assistant_message("Assistant reply 1 with `code`")

    # Test streaming response
    bubble = chat.start_assistant_stream()
    chat.append_assistant_stream("Stream chunk 1 ")
    chat.append_assistant_stream("Stream chunk 2")
    assert "Stream chunk 1 Stream chunk 2" in bubble.raw_text
    chat.finish_assistant_stream()
    assert chat._current_stream_bubble is None

    # A sequential response gets an independent bubble and no stale text.
    next_bubble = chat.start_assistant_stream()
    chat.append_assistant_stream("Only the second response")
    assert next_bubble is not bubble
    assert next_bubble.raw_text == "Only the second response"
    assert "Stream chunk" not in next_bubble.raw_text
    chat.finish_assistant_stream()

    # Sending renders a new user bubble immediately, before external handlers
    # receive the message.  It remains right-aligned and does not reuse the
    # previous bubble.
    chat.input_edit.setPlainText("Test typed message")
    chat.send_btn.click()
    assert len(sent_messages) == 1
    assert sent_messages[0] == "Test typed message"
    assert chat.input_edit.toPlainText() == ""
    user_bubbles = [
        bubble for bubble in chat.findChildren(ChatBubble)
        if bubble.is_user and bubble.raw_text == "Test typed message"
    ]
    assert len(user_bubbles) == 1
    user_layout = user_bubbles[0].layout()
    assert isinstance(user_layout, QHBoxLayout)
    assert user_layout.itemAt(0).spacerItem() is not None

    chat.input_edit.setPlainText("This is a longer user message that should wrap inside a new right-aligned bubble.")
    chat.send_btn.click()
    assert len(sent_messages) == 2
    assert len([bubble for bubble in chat.findChildren(ChatBubble) if bubble.is_user]) >= 3

    # Test positioning near pet
    pet_rect = QRect(1400, 700, 140, 140)
    chat.position_near_pet(pet_rect)
    assert chat.x() < pet_rect.left() or chat.x() > pet_rect.right()

    # Test Esc key closes chat
    assert chat.isVisible()
    esc_event = QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier)
    chat.keyPressEvent(esc_event)
    assert not chat.isVisible(), "Esc key did not hide chat window"

    # Test clear
    chat.clear_messages()
    assert not chat.empty_state_label.isHidden()

    chat.close()
    chat.deleteLater()
    app.processEvents()


def test_loading_bubble_immediately_scrolled_into_view():
    app = QApplication.instance() or QApplication(sys.argv)
    chat = ChatWindow()
    chat.show()

    for i in range(6):
        chat.add_user_message(f"Question {i}")
        chat.add_assistant_message(f"Answer {i} with enough text to overflow the viewport.")

    chat.add_user_message("Latest question")
    chat.set_loading(True)
    app.processEvents()

    v_bar = chat.scroll_area.verticalScrollBar()
    assert v_bar.maximum() > 0
    assert v_bar.value() == v_bar.maximum()

    chat.set_loading(False)
    chat.close()
    chat.deleteLater()
    app.processEvents()


if __name__ == "__main__":
    test_markdown_renderer()
    test_code_block_widget()
    test_chat_bubble()
    test_loading_bubble()
    test_chat_input_edit_keys()
    test_chat_window_messages_and_lifecycle()
    test_loading_bubble_immediately_scrolled_into_view()
    print("test_chat_ui: ALL PASSED")
