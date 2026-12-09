"""Tests for NotificationBubble intimation widget."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from ui.notification_bubble import NotificationBubble


def test_notification_bubble_show_and_click():
    app = QApplication.instance() or QApplication(sys.argv)
    bubble = NotificationBubble()

    pet_geom = QRect(800, 600, 120, 120)
    bubble.show_near_pet(pet_geom, "Your message is ready!")
    app.processEvents()

    assert bubble.isVisible()
    assert bubble.message_label.text() == "Your message is ready!"
    assert bubble.y() < pet_geom.top()

    # Clicking the bubble should hide it and emit clicked
    clicked_count = []
    bubble.clicked.connect(lambda: clicked_count.append(1))
    event = QMouseEvent(
        QMouseEvent.Type.MouseButtonRelease,
        QPoint(10, 10),
        QPoint(10, 10),
        Qt.LeftButton,
        Qt.LeftButton,
        Qt.NoModifier,
    )
    bubble.mouseReleaseEvent(event)
    app.processEvents()

    assert not bubble.isVisible()
    assert len(clicked_count) == 1

    # Clicking dismiss button hides without emitting clicked
    top_pet_geom = QRect(400, 10, 120, 120)
    bubble.show_near_pet(top_pet_geom, "Your message is ready!")
    app.processEvents()
    assert bubble.isVisible()
    assert bubble.y() >= top_pet_geom.bottom()

    bubble.close_btn.click()
    app.processEvents()
    assert not bubble.isVisible()
    assert len(clicked_count) == 1

    bubble.close()


if __name__ == "__main__":
    test_notification_bubble_show_and_click()
    print("test_notification_bubble: ALL PASSED")
