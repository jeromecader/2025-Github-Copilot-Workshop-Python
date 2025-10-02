# 🍅 Pomodoro Timer Web Application

A modern, real-time Pomodoro timer web application built with Flask and vanilla JavaScript. Features a beautiful UI matching the provided mockup with real-time synchronization and session tracking.

## 🎯 Features

- **Real-time Timer**: WebSocket-based real-time updates across all connected clients
- **Session Management**: Work sessions, short breaks, and long breaks
- **Statistics Tracking**: Daily progress tracking with session counts and focus time
- **Modern UI**: Beautiful, responsive design matching the provided mockup
- **Desktop Notifications**: Optional notifications for session completion
- **Keyboard Shortcuts**: Space bar to start/pause/resume
- **Audio Feedback**: Sound notifications for session completion
- **Mobile Responsive**: Works on desktop, tablet, and mobile devices

## 🏗️ Architecture

### Backend (Flask + SocketIO)
```
pomodoro_app.py         # Main Flask application with SocketIO
├── PomodoroSession     # Data class for session management
├── PomodoroConfig      # Configuration settings
├── PomodoroTimer       # Core timer logic
└── Flask Routes        # API endpoints and WebSocket handlers
```

### Frontend (Vanilla JavaScript)
```
static/
├── css/pomodoro.css    # Modern CSS with animations and responsive design
├── js/pomodoro.js      # Main application logic with real-time updates
└── audio/              # Sound files for notifications (optional)
```

### Templates (Jinja2)
```
templates/
└── pomodoro.html       # Main application template
```

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
# Development mode (with debug and auto-reload)
python main.py

# Production mode
python main.py --prod

# Custom port
python main.py --port 8080
```

### 3. Open Your Browser
Navigate to `http://localhost:5000` to access the Pomodoro timer.

## 📋 Project Structure

```
pomodoro-timer/
├── main.py                 # Application entry point
├── pomodoro_app.py         # Main Flask application
├── config.py               # Configuration settings
├── requirements.txt        # Python dependencies
├── templates/
│   └── pomodoro.html       # Main application template
├── static/
│   ├── css/
│   │   └── pomodoro.css    # Application styles
│   ├── js/
│   │   └── pomodoro.js     # Frontend application logic
│   └── audio/              # Audio files (optional)
└── README.md               # This file
```

Built with ❤️ using Flask, SocketIO, and modern web technologies.
