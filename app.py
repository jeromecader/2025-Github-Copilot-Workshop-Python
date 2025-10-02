import threading
import time
from flask import Flask, render_template
from flask_socketio import SocketIO
from pomodoro_timer.controller import TimerController
from pomodoro_timer.service import PomodoroTimerService
from pomodoro_timer.protocols import TimerEventHandler, TimeService

# --- Application Setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, async_mode='threading')

# --- Event Handler for Socket.IO ---
class SocketIOEventHandler(TimerEventHandler):
    """
    An implementation of the TimerEventHandler protocol that emits events to the
    frontend using Flask-SocketIO.
    """
    def handle_event(self, event_name: str, data: dict):
        """Emits a socket event to all connected clients."""
        socketio.emit(event_name, data)

class RealTimeService(TimeService):
    """An implementation of the TimeService protocol that uses the real `time` module."""
    def sleep(self, seconds: float):
        """Pauses execution for a given number of seconds."""
        time.sleep(seconds)

from pomodoro_timer.models import TimerConfig, TimerState

# --- Timer Initialization ---
# Create a single, shared instance of the timer service and controller
config = TimerConfig()
state = TimerState(remaining_seconds=config.work_minutes * 60)
timer_service = PomodoroTimerService(config=config, state=state)
event_handler = SocketIOEventHandler()
time_service = RealTimeService()
# The controller will run the timer in a background thread
timer_controller = TimerController(
    timer_service=timer_service,
    time_service=time_service,
    event_handler=event_handler
)

# --- HTTP Routes ---
@app.route('/')
def index():
    """Serves the main HTML page for the Pomodoro timer."""
    return render_template('pomodoro.html')

# --- Socket.IO Event Handlers ---
@socketio.on('connect')
def handle_connect():
    """
    When a client connects, send them the current state of the timer.
    """
    print("Client connected")
    socketio.emit('timer_updated', timer_service.state.to_dict())

@socketio.on('disconnect')
def handle_disconnect():
    """Handles client disconnection."""
    print('Client disconnected')

@socketio.on('start_timer')
def handle_start_timer():
    """Starts the timer."""
    print("Received start_timer event")
    timer_service.start()

@socketio.on('pause_timer')
def handle_pause_timer():
    """Pauses the timer."""
    print("Received pause_timer event")
    timer_service.pause()

@socketio.on('reset_timer')
def handle_reset_timer():
    """Resets the timer to the initial state."""
    print("Received reset_timer event")
    timer_service.reset()

@socketio.on('set_session')
def handle_set_session(data):
    """Sets the session type."""
    session_type = data.get('session_type')
    if session_type:
        print(f"Received set_session event for {session_type}")
        timer_service.set_session_type(session_type)
        # After changing session, send the new state to all clients
        socketio.emit('timer_updated', timer_service.state.to_dict())

# --- Main Execution ---
if __name__ == '__main__':
    # The timer loop is started in a background thread by the controller's __init__
    # We just need to start the web server.
    # The `use_reloader=False` is important to prevent the script from running twice,
    # which would create two timer threads.
    timer_controller.start_background_timer()
    socketio.run(app, debug=True, use_reloader=False)
