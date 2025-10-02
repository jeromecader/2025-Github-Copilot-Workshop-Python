#!/usr/bin/env python3
"""
Pomodoro Timer Web Application
Main entry point for the Flask application.

Usage:
    python main.py                  # Run in development mode
    python main.py --prod           # Run in production mode
    python main.py --port 8080      # Run on custom port
"""

import os
import sys
import argparse
from config import config

def create_app(config_name=None):
    """Application factory pattern."""
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')
    
    # Import here to avoid circular imports
    from pomodoro_app import app, socketio, timer_controller
    
    # Configure the app
    app.config.from_object(config[config_name])
    
    # Start the background timer thread
    timer_controller.start_background_timer()
    
    return app, socketio

def main():
    """Main function to run the application."""
    parser = argparse.ArgumentParser(description='Pomodoro Timer Web Application')
    parser.add_argument('--prod', action='store_true', help='Run in production mode')
    parser.add_argument('--port', type=int, default=5000, help='Port to run on (default: 5000)')
    parser.add_argument('--host', default='127.0.0.1', help='Host to bind to (default: 127.0.0.1)')
    
    args = parser.parse_args()
    
    # Determine configuration
    config_name = 'production' if args.prod else 'development'
    
    # Create application
    app, socketio = create_app(config_name)
    
    # Print startup information
    print("🍅 Pomodoro Timer Web Application")
    print("=" * 40)
    print(f"📁 Environment: {config_name}")
    print(f"🌐 URL: http://{args.host}:{args.port}")
    print(f"🔧 Debug mode: {app.config.get('DEBUG', False)}")
    print("=" * 40)
    print("Press Ctrl+C to stop the server")
    print()
    
    try:
        # Run the application
        socketio.run(
            app,
            debug=app.config.get('DEBUG', False),
            host=args.host,
            port=args.port,
            use_reloader=app.config.get('DEBUG', False)
        )
    except KeyboardInterrupt:
        print("\n👋 Shutting down Pomodoro Timer...")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Error starting application: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()