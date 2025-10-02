"""
This module contains the TimerController, which manages the background
thread for the Pomodoro timer's real-time updates.
"""
import threading
from pomodoro_timer.service import PomodoroTimerService
from pomodoro_timer.protocols import TimeService, TimerEventHandler

class TimerController:
    """
    Manages the background thread that drives the timer's state changes.

    This class orchestrates the PomodoroTimerService, TimeService, and
    TimerEventHandler to create a running timer loop.
    """

    def __init__(
        self,
        timer_service: PomodoroTimerService,
        time_service: TimeService,
        event_handler: TimerEventHandler,
    ):
        """
        Initializes the controller.

        Args:
            timer_service: The core service managing the timer's state.
            time_service: The service for handling time-related operations (e.g., sleep).
            event_handler: The service for dispatching events to the outside world.
        """
        self._timer_service = timer_service
        self._time_service = time_service
        self._event_handler = event_handler
        self._thread = None
        self._stop_event = threading.Event()

    def _run_timer_loop(self):
        """
        The main loop that runs on a background thread.
        It decrements the timer every second and handles session completion.
        """
        while not self._stop_event.is_set():
            if self._timer_service.state.is_running:
                self._run_timer_loop_logic()

            # Wait for 1 second, but check for the stop event intermittently
            # to allow for a more responsive shutdown.
            self._time_service.sleep(1)

    def _run_timer_loop_logic(self):
        """
        Executes a single iteration of the timer loop.
        This method contains the core logic and is designed to be testable.
        """
        state = self._timer_service.state

        if not state.is_running or state.is_paused:
            return

        state.remaining_seconds -= 1

        if state.session_type == "work":
            state.total_focus_seconds += 1

        # Always send an update event
        self._event_handler.handle_event(
            "timer_updated", self._timer_service.state.to_dict()
        )

        if state.remaining_seconds <= 0:
            self._handle_session_completion()
            # After completion, the state is updated, so send another event
            self._event_handler.handle_event(
                "session_completed", self._timer_service.state.to_dict()
            )

    def _handle_session_completion(self):
        """
        Handles the logic for transitioning from one session to the next.
        """
        state = self._timer_service.state
        config = self._timer_service.config

        if state.session_type == "work":
            state.completed_sessions += 1
            if state.completed_sessions % config.long_break_interval == 0:
                next_session = "long_break"
            else:
                next_session = "short_break"
        else:  # It was a break
            next_session = "work"

        # Switch to the next session type and pause the timer
        self._timer_service.set_session_type(next_session)
        self._timer_service.pause()

    def start_background_timer(self):
        """Starts the timer loop in a separate, non-blocking thread."""
        if self._thread is None or not self._thread.is_alive():
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_timer_loop, daemon=True)
            self._thread.start()

    def stop_background_timer(self):
        """Stops the background timer thread gracefully."""
        if self._thread and self._thread.is_alive():
            self._stop_event.set()
            self._thread.join()  # Wait for the thread to finish
            self._thread = None
