"""
Unit tests for the Pomodoro Timer core logic.
"""
import pytest
import threading
from unittest.mock import MagicMock, call
from pomodoro_timer.models import TimerConfig, TimerState
from pomodoro_timer.service import PomodoroTimerService
from pomodoro_timer.controller import TimerController
from pomodoro_timer.protocols import TimeService, TimerEventHandler

@pytest.fixture
def config():
    """Provides a default TimerConfig for tests."""
    return TimerConfig(work_minutes=25, short_break_minutes=5, long_break_minutes=15)

@pytest.fixture
def state():
    """Provides a default TimerState for tests."""
    return TimerState()

@pytest.fixture
def timer_service(config, state):
    """Provides a PomodoroTimerService instance."""
    return PomodoroTimerService(config, state)

def test_start_timer(timer_service):
    """Test that the timer starts correctly."""
    assert not timer_service.state.is_running
    timer_service.start()
    assert timer_service.state.is_running
    assert not timer_service.state.is_paused
    assert timer_service.state.remaining_seconds == 25 * 60

def test_pause_timer(timer_service):
    """Test that the timer pauses correctly."""
    timer_service.start()
    timer_service.pause()
    assert not timer_service.state.is_running
    assert timer_service.state.is_paused

def test_resume_timer(timer_service):
    """Test that the timer resumes correctly after being paused."""
    timer_service.start()
    timer_service.pause()
    timer_service.resume()
    assert timer_service.state.is_running
    assert not timer_service.state.is_paused

def test_reset_timer(timer_service):
    """Test that the timer resets correctly."""
    timer_service.start()
    timer_service.state.remaining_seconds = 1000
    timer_service.reset()
    assert not timer_service.state.is_running
    assert not timer_service.state.is_paused
    assert timer_service.state.remaining_seconds == 25 * 60

def test_set_session_type(timer_service):
    """Test switching between session types."""
    timer_service.set_session_type("short_break")
    assert timer_service.state.session_type == "short_break"
    assert timer_service.state.remaining_seconds == 5 * 60

    timer_service.set_session_type("long_break")
    assert timer_service.state.session_type == "long_break"
    assert timer_service.state.remaining_seconds == 15 * 60

# --- Controller Tests ---

@pytest.fixture
def mock_time_service():
    """A mock TimeService that doesn't actually sleep."""
    return MagicMock(spec=TimeService)

@pytest.fixture
def mock_event_handler():
    """A mock TimerEventHandler to capture events."""
    return MagicMock(spec=TimerEventHandler)

@pytest.fixture
def timer_controller(timer_service, mock_time_service, mock_event_handler):
    """Provides a TimerController instance with mock dependencies."""
    controller = TimerController(timer_service, mock_time_service, mock_event_handler)
    # Ensure the thread is cleaned up even if a test fails
    yield controller
    controller.stop_background_timer()


def test_timer_tick_and_session_completion(timer_controller, timer_service, mock_time_service, mock_event_handler):
    """
    Test that the timer ticks down and correctly transitions to the next session.
    This test directly invokes the loop logic once to avoid threading complexities.
    """
    # 1. Setup: Start a work session with 1 second remaining
    timer_service.start()
    timer_service.state.remaining_seconds = 1
    
    # 2. Action: Manually run the core logic of the timer loop
    timer_controller._run_timer_loop_logic()

    # 3. Assertions
    # Check the 'timer_updated' event payload, which should be the last tick to 0
    update_call = mock_event_handler.handle_event.call_args_list[0]
    assert update_call.args[0] == "timer_updated"
    assert update_call.args[1]['remaining_seconds'] == 0

    # Check the 'session_completed' event payload, which reflects the new state
    completion_call = mock_event_handler.handle_event.call_args_list[1]
    assert completion_call.args[0] == "session_completed"
    assert completion_call.args[1]['session_type'] == "short_break"
    assert completion_call.args[1]['remaining_seconds'] == timer_service.config.short_break_minutes * 60

    # Verify the final state of the service
    assert timer_service.state.session_type == "short_break"
    assert timer_service.state.completed_sessions == 1
    assert not timer_service.state.is_running # Should be paused until user starts it
