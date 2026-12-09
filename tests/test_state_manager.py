"""Unit tests for PetStateManager."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QCoreApplication
from app.state_manager import PetState, PetStateManager


def test_state_manager_initial_and_transitions():
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    sm = PetStateManager(initial_state=PetState.IDLE, sleep_inactivity_sec=0)

    assert sm.current_state == PetState.IDLE
    assert sm.current_state_name == "idle"

    # Listen to signal
    changes = []
    sm.state_changed.connect(lambda new_s, old_s: changes.append((new_s, old_s)))

    # Valid transition to THINKING
    assert sm.transition_to(PetState.THINKING)
    assert sm.current_state == PetState.THINKING
    assert len(changes) == 1
    assert changes[-1] == ("thinking", "idle")

    # Valid transition to TALKING
    assert sm.transition_to(PetState.TALKING)
    assert sm.current_state == PetState.TALKING

    # Valid transition to HAPPY
    assert sm.transition_to(PetState.HAPPY)
    assert sm.current_state == PetState.HAPPY

    # Manually back to IDLE
    assert sm.transition_to(PetState.IDLE)
    assert sm.current_state == PetState.IDLE


def test_state_manager_sleeping_and_wakeup():
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    sm = PetStateManager(initial_state=PetState.IDLE, sleep_inactivity_sec=0)

    sm.transition_to(PetState.SLEEPING)
    assert sm.current_state == PetState.SLEEPING

    sm.wake_up()
    assert sm.current_state == PetState.GREETING


def test_auto_revert():
    app = QCoreApplication.instance() or QCoreApplication(sys.argv)
    sm = PetStateManager(initial_state=PetState.IDLE, sleep_inactivity_sec=0)

    sm.transition_to(PetState.GREETING, auto_revert_ms=50)
    assert sm.current_state == PetState.GREETING

    # Process events to let 50ms timer trigger
    import time
    time.sleep(0.08)
    app.processEvents()

    assert sm.current_state == PetState.IDLE


if __name__ == "__main__":
    test_state_manager_initial_and_transitions()
    test_state_manager_sleeping_and_wakeup()
    test_auto_revert()
    print("test_state_manager: ALL PASSED")
