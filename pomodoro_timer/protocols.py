"""
This module defines the protocols (interfaces) for external dependencies,
allowing the core service to be decoupled from concrete implementations.
"""
from typing import Protocol, Dict
from pomodoro_timer.models import TimerState

class TimeService(Protocol):
    """
    An interface for time-related operations, primarily for abstracting
    time.sleep() to allow for easy testing.
    """
    def sleep(self, seconds: float):
        """Pauses execution for a given number of seconds."""
        ...

class TimerRepository(Protocol):
    """
    An interface for saving and loading the timer's state, allowing for
    persistence logic to be swapped out (e.g., in-memory vs. file vs. database).
    """
    def save_state(self, state: TimerState):
        """Saves the current state of the timer."""
        ...

    def load_state(self) -> TimerState:
        """Loads the last saved state of the timer."""
        ...

class TimerEventHandler(Protocol):
    """
    An interface for handling events triggered by the timer service.
    This allows the core logic to signal events without being coupled to the
    specific mechanism that handles them (e.g., WebSockets, logging).
    """
    def handle_event(self, event_name: str, data: Dict):
        """
        Handles a timer event.

        Args:
            event_name: The name of the event (e.g., 'timer_updated').
            data: A dictionary containing the event payload.
        """
        ...
