"""
Testable version of the Pomodoro application with dependency injection.
"""

from typing import Optional, Protocol, Dict, Any
import time
import threading
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict

from pomodoro_app import PomodoroSession, PomodoroConfig


class TimeProvider(Protocol):
    """Interface for time providers to enable testing."""
    
    def time(self) -> float:
        """Get current time."""
        ...
    
    def sleep(self, duration: float) -> None:
        """Sleep for given duration."""
        ...
    
    def now(self) -> datetime:
        """Get current datetime."""
        ...


class RealTimeProvider:
    """Real time provider for production use."""
    
    def time(self) -> float:
        return time.time()
    
    def sleep(self, duration: float) -> None:
        time.sleep(duration)
    
    def now(self) -> datetime:
        return datetime.now()


class MockTimeProvider:
    """Mock time provider for testing."""
    
    def __init__(self, start_time: float = 1640995200.0):
        self.current_time = start_time
    
    def time(self) -> float:
        return self.current_time
    
    def sleep(self, duration: float) -> None:
        self.current_time += duration
    
    def now(self) -> datetime:
        return datetime.fromtimestamp(self.current_time)
    
    def advance(self, seconds: float) -> None:
        """Advance time by given seconds."""
        self.current_time += seconds


class EventEmitter(Protocol):
    """Interface for event emission to enable testing."""
    
    def emit(self, event: str, data: Any = None) -> None:
        """Emit an event with data."""
        ...


class MockEventEmitter:
    """Mock event emitter for testing."""
    
    def __init__(self):
        self.emissions = []
    
    def emit(self, event: str, data: Any = None) -> None:
        """Record emission for testing."""
        self.emissions.append({'event': event, 'data': data})
    
    def get_emissions(self, event_name: str = None):
        """Get recorded emissions."""
        if event_name:
            return [e for e in self.emissions if e['event'] == event_name]
        return self.emissions.copy()
    
    def clear(self):
        """Clear recorded emissions."""
        self.emissions.clear()


class TestablePomodoroTimer:
    """Testable version of PomodoroTimer with dependency injection."""
    
    def __init__(self, config: PomodoroConfig, 
                 time_provider: TimeProvider = None,
                 event_emitter: EventEmitter = None):
        self.config = config
        self.time_provider = time_provider or RealTimeProvider()
        self.event_emitter = event_emitter or MockEventEmitter()
        
        # Timer state
        self.current_session: Optional[PomodoroSession] = None
        self.sessions_today: list[PomodoroSession] = []
        self.is_running = False
        self.is_paused = False
        self.remaining_time = 0
        self.session_count = 0
        
        # Threading
        self._timer_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
    
    def start_session(self, session_type: str = 'work') -> PomodoroSession:
        """Start a new Pomodoro session."""
        duration_map = {
            'work': self.config.work_duration,
            'short_break': self.config.short_break_duration,
            'long_break': self.config.long_break_duration
        }
        
        duration = duration_map.get(session_type, self.config.work_duration)
        session_id = f"{self.time_provider.now().isoformat()}_{session_type}"
        
        self.current_session = PomodoroSession(
            id=session_id,
            start_time=self.time_provider.now(),
            duration=duration,
            session_type=session_type
        )
        
        self.remaining_time = duration
        self.is_running = True
        self.is_paused = False
        
        # Emit start event
        self.event_emitter.emit('session_started', {
            'session': self.current_session.to_dict(),
            'remaining_time': self.remaining_time
        })
        
        return self.current_session
    
    def pause_session(self) -> bool:
        """Pause the current session."""
        if self.current_session and self.is_running:
            self.is_paused = True
            self.event_emitter.emit('session_paused', {
                'session_id': self.current_session.id,
                'remaining_time': self.remaining_time
            })
            return True
        return False
    
    def resume_session(self) -> bool:
        """Resume the paused session."""
        if self.current_session and self.is_paused:
            self.is_paused = False
            self.event_emitter.emit('session_resumed', {
                'session_id': self.current_session.id,
                'remaining_time': self.remaining_time
            })
            return True
        return False
    
    def stop_session(self) -> Optional[PomodoroSession]:
        """Stop and complete the current session."""
        if self.current_session:
            self.current_session.completed = True
            self.current_session.end_time = self.time_provider.now()
            self.sessions_today.append(self.current_session)
            
            if self.current_session.session_type == 'work':
                self.session_count += 1
            
            session = self.current_session
            self.current_session = None
            self.is_running = False
            self.is_paused = False
            self.remaining_time = 0
            
            # Emit completion event
            self.event_emitter.emit('session_completed', {
                'session': session.to_dict(),
                'stats': self.get_today_stats()
            })
            
            return session
        return None
    
    def reset_session(self) -> bool:
        """Reset the current session."""
        if self.current_session:
            self.remaining_time = self.current_session.duration
            self.is_paused = False
            
            self.event_emitter.emit('session_reset', {
                'session_id': self.current_session.id,
                'remaining_time': self.remaining_time
            })
            return True
        return False
    
    def tick(self) -> Dict[str, Any]:
        """Process one second of timer."""
        if self.is_running and not self.is_paused and self.remaining_time > 0:
            self.remaining_time -= 1
            
            # Emit tick event
            self.event_emitter.emit('timer_tick', {
                'remaining_time': self.remaining_time,
                'session_id': self.current_session.id if self.current_session else None
            })
            
            if self.remaining_time <= 0:
                # Session completed
                completed_session = self.stop_session()
                return {
                    'status': 'completed',
                    'session': completed_session.to_dict() if completed_session else None,
                    'remaining_time': 0,
                    'next_session_type': self._get_next_session_type()
                }
        
        return {
            'status': 'running' if self.is_running and not self.is_paused else 'paused' if self.is_paused else 'stopped',
            'remaining_time': self.remaining_time,
            'session': self.current_session.to_dict() if self.current_session else None,
            'is_running': self.is_running,
            'is_paused': self.is_paused
        }
    
    def start_timer_thread(self) -> None:
        """Start background timer thread."""
        if self._timer_thread and self._timer_thread.is_alive():
            return
        
        self._stop_event.clear()
        self._timer_thread = threading.Thread(target=self._timer_loop, daemon=True)
        self._timer_thread.start()
    
    def stop_timer_thread(self) -> None:
        """Stop background timer thread."""
        self._stop_event.set()
        if self._timer_thread:
            self._timer_thread.join(timeout=1.0)
    
    def _timer_loop(self) -> None:
        """Background timer loop."""
        while not self._stop_event.is_set():
            if self.is_running:
                state = self.tick()
                self.event_emitter.emit('timer_update', state)
            
            self.time_provider.sleep(1.0)
    
    def _get_next_session_type(self) -> str:
        """Determine the next session type."""
        work_sessions_today = sum(1 for s in self.sessions_today 
                                 if s.session_type == 'work' and s.completed)
        
        if work_sessions_today > 0 and work_sessions_today % self.config.sessions_until_long_break == 0:
            return 'long_break'
        elif any(s.session_type == 'work' for s in self.sessions_today[-1:]):
            return 'short_break'
        else:
            return 'work'
    
    def get_today_stats(self) -> Dict[str, Any]:
        """Get statistics for today."""
        completed_work_sessions = [s for s in self.sessions_today 
                                  if s.session_type == 'work' and s.completed]
        total_focus_time = sum(s.duration for s in completed_work_sessions)
        
        return {
            'completed_sessions': len(completed_work_sessions),
            'total_focus_time': total_focus_time,
            'total_focus_time_formatted': self._format_duration(total_focus_time),
            'sessions_today': [s.to_dict() for s in self.sessions_today]
        }
    
    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format duration in seconds to human-readable format."""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        
        if hours > 0:
            return f"{hours}時間{minutes}分"
        else:
            return f"{minutes}分"


# Factory function for creating testable instances
def create_timer(config: PomodoroConfig = None,
                time_provider: TimeProvider = None,
                event_emitter: EventEmitter = None) -> TestablePomodoroTimer:
    """Create a testable timer instance."""
    if config is None:
        config = PomodoroConfig()
    
    return TestablePomodoroTimer(
        config=config,
        time_provider=time_provider,
        event_emitter=event_emitter
    )