### Backend (Python - `pomodoro_app.py` & `refactored_timer.py`)

This is the "brain" of the application, responsible for managing the timer's state, handling the core logic, and communicating with the frontend.

1.  **Timer Lifecycle Management:**
    *   `start()`: Begins a new Pomodoro session (work, short break, or long break).
    *   `pause()`: Pauses the currently running timer.
    *   `resume()`: Resumes a paused timer.
    *   `reset()`: Stops the timer and resets it to the initial state for the selected session type.

2.  **State and Session Control:**
    *   `set_session_type(type)`: Switches the timer's mode between 'work', 'short_break', and 'long_break'.
    *   `_run_timer_loop()`: A private, continuously running background process that decrements the timer every second, checks if a session has ended, and triggers state changes (e.g., switching from work to break).

3.  **Data and Communication:**
    *   `get_current_state()`: Retrieves the complete current state of the timer (remaining time, status, completed sessions, etc.) to send to the frontend.
    *   `handle_event(event_name, data)`: A central function to emit real-time updates (e.g., 'timer_updated', 'session_completed') to the frontend via WebSockets (Socket.IO).

4.  **HTTP Endpoints (API):**
    *   `index()`: Renders the main HTML page (`pomodoro.html`) with the initial timer configuration and user statistics.
    *   API endpoints for each action (`/api/start`, `/api/pause`, etc.) that allow the frontend to control the timer.

### Frontend (JavaScript - `pomodoro.js`)

This is the "face" of the application, responsible for displaying information to the user and capturing their interactions.

1.  **Initialization:**
    *   `init()`: The main function that runs when the page loads. It sets up the initial timer display, establishes the WebSocket connection to the server, and registers all necessary event listeners.

2.  **Event Handlers (User Actions):**
    *   `handleStartClick()`: Called when the "Start" button is clicked; sends a 'start' command to the backend.
    *   `handlePauseClick()`: Called when the "Pause" button is clicked; sends a 'pause' command.
    *   `handleResumeClick()`: Called for the "Resume" button; sends a 'resume' command.
    *   `handleResetClick()`: Called for the "Reset" button; sends a 'reset' command.
    *   `handleSessionChange(type)`: Called when the user clicks "Work", "Short Break", or "Long Break"; tells the backend to switch modes.

3.  **UI Update Functions (Responding to Backend):**
    *   `updateTimerDisplay(time)`: Updates the large clock text (e.g., "25:00").
    *   `updateProgressCircle(percentage)`: Adjusts the circular progress bar to reflect the time elapsed.
    *   `updateStatusText(status)`: Changes the text to show the current mode (e.g., "Working", "On a Break").
    *   `updateControlButtons(state)`: Shows or hides the correct buttons (e.g., show "Pause" and hide "Start" when the timer is running).
    *   `updateStatistics(stats)`: Updates the "Completed Sessions" and "Total Focus Time" display.

4.  **Notifications:**
    *   `playCompletionSound()`: Plays an audio alert when a session ends.
    *   `showDesktopNotification()`: Asks for permission and shows a browser notification to alert the user that it's time to switch tasks.
