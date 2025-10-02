"""
Pomodoro Timer Web Application

A Flask-based web application implementing the Pomodoro Technique
with real-time updates and session tracking.
"""

from flask import Flask, render_template, request, jsonify
from flask_socketio import SocketIO, emit
from datetime import datetime
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any

# Import the new refactored components
from refactored_timer import (
    PomodoroTimerService,
    TimerController,
    TimerEventHandler,
    SystemTimeService,
    InMemoryTimerRepository,
    TimerState
)

@dataclass
class PomodoroSession:
    """Represents a single Pomodoro session."""
    id: str
    start_time: datetime
    duration: int  # in seconds
    session_type: str  # 'work', 'short_break', 'long_break'
    completed: bool = False
    end_time: Optional[datetime] = None
    
    def to_dict(self) -> dict:
        """Convert session to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'start_time': self.start_time.isoformat(),
            'duration': self.duration,
            'session_type': self.session_type,
            'completed': self.completed,
            'end_time': self.end_time.isoformat() if self.end_time else None
        }

@dataclass
class PomodoroConfig:
    """Configuration for Pomodoro timer."""
    work_duration: int = 25 * 60  # 25 minutes in seconds
    short_break_duration: int = 5 * 60  # 5 minutes
    long_break_duration: int = 15 * 60  # 15 minutes
    sessions_until_long_break: int = 4

# Flask application setup
app = Flask(__name__)
app.config['SECRET_KEY'] = 'pomodoro-secret-key-change-in-production'
socketio = SocketIO(app, cors_allowed_origins="*")

# --- New Architecture Integration ---

class SocketIOEventHandler(TimerEventHandler):
    """An event handler that emits events to Socket.IO clients."""
    def __init__(self, socketio_instance: SocketIO, timer_service_instance: PomodoroTimerService):
        self.socketio = socketio_instance
        self.timer_service = timer_service_instance

    def _emit_timer_update(self, state: TimerState):
        """Helper to emit a standard timer update."""
        status = 'running' if state.is_running and not state.is_paused else \
                 'paused' if state.is_paused else 'stopped'
        
        self.socketio.emit('timer_update', {
            'status': status,
            'remaining_time': state.remaining_time,
            'session': state.current_session.to_dict() if state.current_session else None,
            'is_running': state.is_running,
            'is_paused': state.is_paused
        })

    def on_session_started(self, session: PomodoroSession) -> None:
        self._emit_timer_update(self.timer_service.state)

    def on_session_paused(self, session: PomodoroSession, remaining_time: int) -> None:
        self._emit_timer_update(self.timer_service.state)

    def on_session_resumed(self, session: PomodoroSession, remaining_time: int) -> None:
        self._emit_timer_update(self.timer_service.state)

    def on_session_completed(self, session: PomodoroSession, stats: Dict[str, Any]) -> None:
        self.socketio.emit('session_completed', {
            'completed_session': session.to_dict(),
            'next_session_type': self.timer_service._get_next_session_type(),
            'stats': stats
        })
        self._emit_timer_update(self.timer_service.state)

    def on_session_reset(self, session: PomodoroSession, remaining_time: int) -> None:
        self._emit_timer_update(self.timer_service.state)

    def on_timer_tick(self, remaining_time: int, session: Optional[PomodoroSession]) -> None:
        self._emit_timer_update(self.timer_service.state)

# Global timer instances
pomodoro_config = PomodoroConfig()

# Factory function to create the production timer
def create_production_timer_with_socketio(config: PomodoroConfig, socketio_instance: SocketIO) -> tuple[PomodoroTimerService, TimerController]:
    """Create a production timer wired up with a SocketIO event handler."""
    time_service = SystemTimeService()
    repository = InMemoryTimerRepository()
    
    # The timer service needs to be created first
    timer_service = PomodoroTimerService(config, time_service, repository)
    
    # The event handler needs both socketio and the timer service
    event_handler = SocketIOEventHandler(socketio_instance, timer_service)
    
    # Now, assign the event handler back to the timer service
    timer_service.event_handler = event_handler
    
    controller = TimerController(timer_service, enable_threading=True)
    
    return timer_service, controller

# Create the global timer service and controller
timer_service, timer_controller = create_production_timer_with_socketio(pomodoro_config, socketio)

# --- End of New Architecture Integration ---

@app.route('/')
def index():
    """Main timer page."""
    return render_template('pomodoro.html', 
                         config=asdict(pomodoro_config),
                         stats=timer_service.get_today_stats())

@app.route('/api/start', methods=['POST'])
def start_timer():
    """Start a new Pomodoro session."""
    data = request.get_json()
    session_type = data.get('session_type', 'work')
    
    try:
        session = timer_service.start_session(session_type)
        # The background thread is already running, so we don't need to start it here.
        return jsonify({
            'success': True,
            'session': session.to_dict(),
            'message': f'{session_type.replace("_", " ").title()} session started'
        })
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)}), 400

@app.route('/api/pause', methods=['POST'])
def pause_timer():
    """Pause the current session."""
    success = timer_service.pause_session()
    return jsonify({
        'success': success,
        'message': 'Session paused' if success else 'No active session to pause'
    })

@app.route('/api/resume', methods=['POST'])
def resume_timer():
    """Resume the paused session."""
    success = timer_service.resume_session()
    return jsonify({
        'success': success,
        'message': 'Session resumed' if success else 'No paused session to resume'
    })

@app.route('/api/stop', methods=['POST'])
def stop_timer():
    """Stop the current session."""
    session = timer_service.stop_session()
    return jsonify({
        'success': True,
        'completed_session': session.to_dict() if session else None,
        'stats': timer_service.get_today_stats(),
        'message': 'Session stopped'
    })

@app.route('/api/reset', methods=['POST'])
def reset_timer():
    """Reset the current session."""
    success = timer_service.reset_session()
    return jsonify({
        'success': success,
        'message': 'Session reset' if success else 'No active session to reset'
    })

@app.route('/api/stats')
def get_stats():
    """Get current statistics."""
    return jsonify(timer_service.get_today_stats())

@app.route('/api/status')
def get_status():
    """Get current timer status."""
    return jsonify(timer_service.tick())

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    # When a new client connects, send them the current state.
    state = timer_service.state
    status = 'running' if state.is_running and not state.is_paused else \
             'paused' if state.is_paused else 'stopped'
    
    emit('timer_update', {
        'status': status,
        'remaining_time': state.remaining_time,
        'session': state.current_session.to_dict() if state.current_session else None,
        'is_running': state.is_running,
        'is_paused': state.is_paused
    })
    emit('stats_update', timer_service.get_today_stats())

@socketio.on('request_status')
def handle_status_request():
    """Handle status request from client."""
    # This is the same as handle_connect, ensuring client can re-sync.
    handle_connect()

if __name__ == '__main__':
    print("🍅 Starting Pomodoro Timer Application...")
    print("📱 Access the app at: http://localhost:5000")
    timer_controller.start_background_timer() # Start the background thread
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)