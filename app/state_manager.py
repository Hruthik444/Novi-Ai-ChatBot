"""Formal pet state machine and lifecycle manager."""

from enum import Enum
from typing import Callable, Dict, Optional, Set
from PySide6.QtCore import QObject, QTimer, Signal


class PetState(str, Enum):
    IDLE = "idle"
    GREETING = "greeting"
    LISTENING = "listening"
    THINKING = "thinking"
    TALKING = "talking"
    HAPPY = "happy"
    CONFUSED = "confused"
    ERROR = "error"
    SLEEPING = "sleeping"


# Valid state transitions
VALID_TRANSITIONS: Dict[PetState, Set[PetState]] = {
    PetState.IDLE: {
        PetState.GREETING,
        PetState.LISTENING,
        PetState.THINKING,
        PetState.HAPPY,
        PetState.CONFUSED,
        PetState.ERROR,
        PetState.SLEEPING,
    },
    PetState.GREETING: {PetState.IDLE, PetState.LISTENING, PetState.THINKING},
    PetState.LISTENING: {PetState.THINKING, PetState.IDLE, PetState.CONFUSED},
    PetState.THINKING: {PetState.TALKING, PetState.CONFUSED, PetState.ERROR, PetState.IDLE},
    PetState.TALKING: {PetState.HAPPY, PetState.IDLE, PetState.ERROR},
    PetState.HAPPY: {PetState.IDLE, PetState.LISTENING},
    PetState.CONFUSED: {PetState.IDLE, PetState.LISTENING},
    PetState.ERROR: {PetState.IDLE, PetState.LISTENING},
    PetState.SLEEPING: {PetState.GREETING, PetState.IDLE, PetState.LISTENING},
}


class PetStateManager(QObject):
    """Manages the pet's behavioral state, auto-reversions, and inactivity sleeping."""

    state_changed = Signal(str, str)  # (new_state, previous_state)

    def __init__(
        self,
        initial_state: PetState = PetState.IDLE,
        sleep_inactivity_sec: int = 300,  # 5 minutes to sleep
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self._current_state = initial_state
        self._previous_state = initial_state
        self._sleep_inactivity_sec = sleep_inactivity_sec

        # Single-shot timer for auto-reversions (e.g. greeting, happy, error -> idle)
        self._revert_timer = QTimer(self)
        self._revert_timer.setSingleShot(True)
        self._revert_timer.timeout.connect(self._on_revert_timeout)

        # Inactivity timer for sleeping
        self._inactivity_timer = QTimer(self)
        self._inactivity_timer.timeout.connect(self._on_inactivity_timeout)
        self.reset_inactivity()

    @property
    def current_state(self) -> PetState:
        return self._current_state

    @property
    def current_state_name(self) -> str:
        return self._current_state.value

    def reset_inactivity(self) -> None:
        """Reset the inactivity timer whenever user interacts with pet or chat."""
        if self._sleep_inactivity_sec > 0:
            self._inactivity_timer.stop()
            self._inactivity_timer.start(self._sleep_inactivity_sec * 1000)

    def transition_to(self, new_state: PetState | str, auto_revert_ms: int = 0) -> bool:
        """Attempt to transition to new_state."""
        if isinstance(new_state, str):
            try:
                new_state = PetState(new_state.lower())
            except ValueError:
                print(f"[StateManager] Unknown state '{new_state}', ignoring.")
                return False

        if new_state == self._current_state:
            # Re-trigger timer if specified
            if auto_revert_ms > 0:
                self._revert_timer.stop()
                self._revert_timer.start(auto_revert_ms)
            return True

        # Check transition validity (fallback allows returning to IDLE or ERROR anytime)
        allowed = VALID_TRANSITIONS.get(self._current_state, set())
        if new_state not in allowed and new_state not in (PetState.IDLE, PetState.ERROR):
            print(f"[StateManager] Invalid transition: {self._current_state} -> {new_state}, falling back to IDLE")
            new_state = PetState.IDLE

        self._previous_state = self._current_state
        self._current_state = new_state

        # Stop existing revert timer
        self._revert_timer.stop()

        # Handle automatic reversion for transient states
        if auto_revert_ms > 0:
            self._revert_timer.start(auto_revert_ms)
        elif new_state == PetState.GREETING:
            self._revert_timer.start(2000)
        elif new_state == PetState.HAPPY:
            self._revert_timer.start(1800)
        elif new_state == PetState.CONFUSED:
            self._revert_timer.start(2500)
        elif new_state == PetState.ERROR:
            self._revert_timer.start(3000)

        # Notify listeners
        self.state_changed.emit(self._current_state.value, self._previous_state.value)

        # Activity resets sleep timer unless transitioning to SLEEPING
        if new_state != PetState.SLEEPING:
            self.reset_inactivity()

        return True

    def _on_revert_timeout(self) -> None:
        """Revert transient state back to IDLE."""
        if self._current_state in (
            PetState.GREETING,
            PetState.HAPPY,
            PetState.CONFUSED,
            PetState.ERROR,
        ):
            self.transition_to(PetState.IDLE)

    def _on_inactivity_timeout(self) -> None:
        """Transition to SLEEPING on prolonged inactivity if idle."""
        if self._current_state == PetState.IDLE:
            print("[StateManager] Inactivity timeout reached. Pet is going to SLEEP.")
            self.transition_to(PetState.SLEEPING)

    def wake_up(self) -> None:
        """Wake up the pet if sleeping."""
        if self._current_state == PetState.SLEEPING:
            self.transition_to(PetState.GREETING)
        else:
            self.reset_inactivity()
