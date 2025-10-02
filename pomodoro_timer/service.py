"""
This module contains the core business logic for the Pomodoro Timer.
"""
from pomodoro_timer.models import TimerConfig, TimerState

class PomodoroTimerService:
    """
    Manages the state and logic of the Pomodoro timer.

    This class is designed to be independent of any framework or external
    dependencies like time.sleep, making it highly testable.
    """

    def __init__(self, config: TimerConfig, state: TimerState):
        """
        Initializes the timer service with a given configuration and state.

        Args:
            config: The timer configuration object.
            state: The timer state object.
        """
        self._config = config
        self._state = state

    def start(self):
        """
        Starts a new session based on the current session_type.
        It resets the timer to the full duration for that session.
        """
        if self._state.is_running:
            return

        self._set_timer_for_session(self._state.session_type)
        self._state.is_running = True
        self._state.is_paused = False

    def pause(self):
        """Pauses the currently running timer."""
        if not self._state.is_running:
            return
        self._state.is_running = False
        self._state.is_paused = True

    def resume(self):
        """Resumes a paused timer."""
        if not self._state.is_paused:
            return
        self._state.is_running = True
        self._state.is_paused = False

    def reset(self):
        """Resets the timer to the initial state for the current session type."""
        self._state.is_running = False
        self._state.is_paused = False
        self._set_timer_for_session(self._state.session_type)

    def set_session_type(self, session_type: str):
        """

        Switches the timer to a new session type and resets the clock.

        Args:
            session_type: The new session type ('work', 'short_break', 'long_break').
        """
        if session_type not in ["work", "short_break", "long_break"]:
            raise ValueError("Invalid session type")

        self._state.session_type = session_type
        self.reset()

    def _set_timer_for_session(self, session_type: str):
        """A private helper to set the remaining time based on session type."""
        if session_type == "work":
            self._state.remaining_seconds = self._config.work_minutes * 60
        elif session_type == "short_break":
            self._state.remaining_seconds = self._config.short_break_minutes * 60
        elif session_type == "long_break":
            self._state.remaining_seconds = self._config.long_break_minutes * 60

    @property
    def state(self) -> TimerState:
        """Provides read-only access to the current timer state."""
        return self._state

    @property
    def config(self) -> TimerConfig:
        """Provides read-only access to the timer configuration."""
        return self._config
