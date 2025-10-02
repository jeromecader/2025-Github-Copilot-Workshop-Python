"""
Refactored Pomodoro application with improved testability.

This version addresses the testing challenges by:
1. Separating business logic from framework code
2. Using dependency injection for time and events
3. Making threading optional and controllable
4. Providing clear interfaces for mocking
"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List, Protocol
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import time
import threading

from pomodoro_app import PomodoroSession, PomodoroConfig


class TimerRepository(Protocol):
    """Repository interface for persisting timer data."""
    
    def save_session(self, session: PomodoroSession) -> None:
        """Save a completed session."""
        ...
    
    def get_today_sessions(self) -> List[PomodoroSession]:
        """Get all sessions for today."""
        ...
    
    def clear_sessions(self) -> None:
        """Clear all sessions (for testing)."""
        ...


class InMemoryTimerRepository:
    """In-memory implementation of timer repository."""
    
    def __init__(self):
        self.sessions: List[PomodoroSession] = []
    
    def save_session(self, session: PomodoroSession) -> None:
        """Save a completed session."""
        self.sessions.append(session)
    
    def get_today_sessions(self) -> List[PomodoroSession]:
        """Get all sessions for today."""
        today = datetime.now().date()
        return [s for s in self.sessions if s.start_time.date() == today]
    
    def clear_sessions(self) -> None:
        """Clear all sessions."""
        self.sessions.clear()


class TimerEventHandler(Protocol):
    """Protocol for handling timer events."""
    
    def on_session_started(self, session: PomodoroSession) -> None:
        """Handle session start event."""
        ...
    
    def on_session_paused(self, session: PomodoroSession, remaining_time: int) -> None:
        """Handle session pause event."""
        ...
    
    def on_session_resumed(self, session: PomodoroSession, remaining_time: int) -> None:
        """Handle session resume event."""
        ...
    
    def on_session_completed(self, session: PomodoroSession, stats: Dict[str, Any]) -> None:
        """Handle session completion event."""
        ...
    
    def on_session_reset(self, session: PomodoroSession, remaining_time: int) -> None:
        """Handle session reset event."""
        ...
    
    def on_timer_tick(self, remaining_time: int, session: Optional[PomodoroSession]) -> None:
        """Handle timer tick event."""
        ...


class NullEventHandler:
    """Null object pattern for event handler."""
    
    def on_session_started(self, session: PomodoroSession) -> None:
        pass
    
    def on_session_paused(self, session: PomodoroSession, remaining_time: int) -> None:
        pass
    
    def on_session_resumed(self, session: PomodoroSession, remaining_time: int) -> None:
        pass
    
    def on_session_completed(self, session: PomodoroSession, stats: Dict[str, Any]) -> None:
        pass
    
    def on_session_reset(self, session: PomodoroSession, remaining_time: int) -> None:
        pass
    
    def on_timer_tick(self, remaining_time: int, session: Optional[PomodoroSession]) -> None:
        pass


class TimeService(Protocol):
    """Service for time-related operations."""
    
    def now(self) -> datetime:
        """Get current datetime."""
        ...
    
    def sleep(self, seconds: float) -> None:
        """Sleep for given seconds."""
        ...


class SystemTimeService:
    """Real time service using system time."""
    
    def now(self) -> datetime:
        return datetime.now()
    
    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


class MockTimeService:
    """Mock time service for testing."""
    
    def __init__(self, start_time: datetime = None):
        self.current_time = start_time or datetime(2022, 1, 1, 9, 0, 0)
    
    def now(self) -> datetime:
        return self.current_time
    
    def sleep(self, seconds: float) -> None:
        self.current_time += timedelta(seconds=seconds)
    
    def advance(self, seconds: float) -> None:
        """Advance time by given seconds."""
        self.current_time += timedelta(seconds=seconds)


@dataclass
class TimerState:
    """Immutable state object for timer."""
    is_running: bool = False
    is_paused: bool = False
    remaining_time: int = 0
    current_session: Optional[PomodoroSession] = None
    session_count: int = 0


class PomodoroTimerService:
    """Core Pomodoro timer business logic with dependency injection."""
    
    def __init__(self, 
                 config: PomodoroConfig,
                 time_service: TimeService,
                 repository: TimerRepository,
                 event_handler: TimerEventHandler = None):
        self.config = config
        self.time_service = time_service
        self.repository = repository
        self.event_handler = event_handler or NullEventHandler()
        
        # Initialize state
        self._state = TimerState()
    
    @property
    def state(self) -> TimerState:
        """Get current timer state (immutable)."""
        return self._state
    
    def start_session(self, session_type: str = 'work') -> PomodoroSession:
        """Start a new Pomodoro session."""
        if self._state.is_running:
            raise ValueError("Session already running")
        
        duration_map = {
            'work': self.config.work_duration,
            'short_break': self.config.short_break_duration,
            'long_break': self.config.long_break_duration
        }
        
        duration = duration_map.get(session_type, self.config.work_duration)
        session_id = f"{self.time_service.now().isoformat()}_{session_type}"
        
        session = PomodoroSession(
            id=session_id,
            start_time=self.time_service.now(),
            duration=duration,
            session_type=session_type
        )
        
        # Update state
        self._state = TimerState(
            is_running=True,
            is_paused=False,
            remaining_time=duration,
            current_session=session,
            session_count=self._state.session_count
        )
        
        # Notify event handler
        self.event_handler.on_session_started(session)
        
        return session
    
    def pause_session(self) -> bool:
        """Pause the current session."""
        if not self._state.is_running or self._state.is_paused:
            return False
        
        # Update state
        self._state = TimerState(
            is_running=True,
            is_paused=True,
            remaining_time=self._state.remaining_time,
            current_session=self._state.current_session,
            session_count=self._state.session_count
        )
        
        # Notify event handler
        if self._state.current_session:
            self.event_handler.on_session_paused(
                self._state.current_session, 
                self._state.remaining_time
            )
        
        return True
    
    def resume_session(self) -> bool:
        """Resume a paused session."""
        if not self._state.is_paused:
            return False
        
        # Update state
        self._state = TimerState(
            is_running=True,
            is_paused=False,
            remaining_time=self._state.remaining_time,
            current_session=self._state.current_session,
            session_count=self._state.session_count
        )
        
        # Notify event handler
        if self._state.current_session:
            self.event_handler.on_session_resumed(
                self._state.current_session,
                self._state.remaining_time
            )
        
        return True
    
    def stop_session(self) -> Optional[PomodoroSession]:
        """Stop and complete the current session."""
        if not self._state.current_session:
            return None
        
        # Complete the session
        session = self._state.current_session
        session.completed = True
        session.end_time = self.time_service.now()
        
        # Save to repository
        self.repository.save_session(session)
        
        # Update session count
        new_session_count = self._state.session_count
        if session.session_type == 'work':
            new_session_count += 1
        
        # Update state
        self._state = TimerState(
            is_running=False,
            is_paused=False,
            remaining_time=0,
            current_session=None,
            session_count=new_session_count
        )
        
        # Get current stats and notify
        stats = self.get_today_stats()
        self.event_handler.on_session_completed(session, stats)
        
        return session
    
    def reset_session(self) -> bool:
        """Reset the current session."""
        if not self._state.current_session:
            return False
        
        # Update state
        self._state = TimerState(
            is_running=True,
            is_paused=False,
            remaining_time=self._state.current_session.duration,
            current_session=self._state.current_session,
            session_count=self._state.session_count
        )
        
        # Notify event handler
        self.event_handler.on_session_reset(
            self._state.current_session,
            self._state.remaining_time
        )
        
        return True
    
    def tick(self) -> Dict[str, Any]:
        """Process one second of timer."""
        if self._state.is_running and not self._state.is_paused and self._state.remaining_time > 0:
            # Update remaining time
            new_remaining_time = self._state.remaining_time - 1
            
            # Update state
            self._state = TimerState(
                is_running=self._state.is_running,
                is_paused=self._state.is_paused,
                remaining_time=new_remaining_time,
                current_session=self._state.current_session,
                session_count=self._state.session_count
            )
            
            # Notify event handler
            self.event_handler.on_timer_tick(
                self._state.remaining_time,
                self._state.current_session
            )
            
            # Check for completion
            if self._state.remaining_time <= 0:
                completed_session = self.stop_session()
                return {
                    'status': 'completed',
                    'session': completed_session.to_dict() if completed_session else None,
                    'remaining_time': 0,
                    'next_session_type': self._get_next_session_type()
                }
        
        # Return current state
        status = 'running' if self._state.is_running and not self._state.is_paused else \
                'paused' if self._state.is_paused else 'stopped'
        
        return {
            'status': status,
            'remaining_time': self._state.remaining_time,
            'session': self._state.current_session.to_dict() if self._state.current_session else None,
            'is_running': self._state.is_running,
            'is_paused': self._state.is_paused
        }
    
    def get_today_stats(self) -> Dict[str, Any]:
        """Get statistics for today."""
        today_sessions = self.repository.get_today_sessions()
        completed_work_sessions = [s for s in today_sessions 
                                  if s.session_type == 'work' and s.completed]
        total_focus_time = sum(s.duration for s in completed_work_sessions)
        
        return {
            'completed_sessions': len(completed_work_sessions),
            'total_focus_time': total_focus_time,
            'total_focus_time_formatted': self._format_duration(total_focus_time),
            'sessions_today': [s.to_dict() for s in today_sessions]
        }
    
    def _get_next_session_type(self) -> str:
        """Determine the next session type."""
        today_sessions = self.repository.get_today_sessions()
        work_sessions_today = sum(1 for s in today_sessions 
                                 if s.session_type == 'work' and s.completed)
        
        if work_sessions_today > 0 and work_sessions_today % self.config.sessions_until_long_break == 0:
            return 'long_break'
        elif any(s.session_type == 'work' for s in today_sessions[-1:]):
            return 'short_break'
        else:
            return 'work'
    
    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format duration in seconds to human-readable format."""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        
        if hours > 0:
            return f"{hours}時間{minutes}分"
        else:
            return f"{minutes}分"


class TimerController:
    """Controller that manages timer lifecycle and threading."""
    
    def __init__(self, timer_service: PomodoroTimerService, enable_threading: bool = True):
        self.timer_service = timer_service
        self.enable_threading = enable_threading
        
        # Threading control
        self._timer_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._running = False
    
    def start_background_timer(self) -> None:
        """Start background timer thread if threading is enabled."""
        if not self.enable_threading:
            return
        
        if self._timer_thread and self._timer_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._running = True
        self._timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        self._timer_thread.start()
    
    def stop_background_timer(self) -> None:
        """Stop background timer thread."""
        self._running = False
        self._stop_event.set()
        
        if self._timer_thread:
            self._timer_thread.join(timeout=1.0)
    
    def _timer_loop(self) -> None:
        """Background timer loop."""
        while self._running and not self._stop_event.is_set():
            if self.timer_service.state.is_running:
                self.timer_service.tick()
            
            self.timer_service.time_service.sleep(1.0)


# Factory functions for easy creation
def create_production_timer(config: PomodoroConfig = None) -> tuple[PomodoroTimerService, TimerController]:
    """Create a production timer with real dependencies."""
    if config is None:
        config = PomodoroConfig()
    
    time_service = SystemTimeService()
    repository = InMemoryTimerRepository()
    timer_service = PomodoroTimerService(config, time_service, repository)
    controller = TimerController(timer_service, enable_threading=True)
    
    return timer_service, controller


def create_test_timer(config: PomodoroConfig = None,
                     time_service: TimeService = None,
                     repository: TimerRepository = None,
                     event_handler: TimerEventHandler = None) -> tuple[PomodoroTimerService, TimerController]:
    """Create a test timer with injectable dependencies."""
    if config is None:
        config = PomodoroConfig(work_duration=3, short_break_duration=1, long_break_duration=2)
    
    if time_service is None:
        time_service = MockTimeService()
    
    if repository is None:
        repository = InMemoryTimerRepository()
    
    timer_service = PomodoroTimerService(config, time_service, repository, event_handler)
    controller = TimerController(timer_service, enable_threading=False)  # No threading in tests
    
    return timer_service, controller