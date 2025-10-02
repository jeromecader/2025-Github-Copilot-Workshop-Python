"""
Configuration settings for the Pomodoro Timer application.
"""

import os
from datetime import timedelta

class Config:
    """Base configuration class."""
    
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'pomodoro-dev-key-change-in-production'
    
    # Pomodoro timer settings (in seconds)
    WORK_DURATION = int(os.environ.get('WORK_DURATION', 25 * 60))  # 25 minutes
    SHORT_BREAK_DURATION = int(os.environ.get('SHORT_BREAK_DURATION', 5 * 60))  # 5 minutes
    LONG_BREAK_DURATION = int(os.environ.get('LONG_BREAK_DURATION', 15 * 60))  # 15 minutes
    SESSIONS_UNTIL_LONG_BREAK = int(os.environ.get('SESSIONS_UNTIL_LONG_BREAK', 4))  # 4 sessions
    
    # Database settings
    DATABASE_PATH = os.environ.get('DATABASE_PATH') or 'pomodoro.db'
    
    # Socket.IO settings
    SOCKETIO_ASYNC_MODE = 'eventlet'
    SOCKETIO_CORS_ALLOWED_ORIGINS = "*"
    
    # Audio settings
    ENABLE_SOUND = os.environ.get('ENABLE_SOUND', 'true').lower() == 'true'
    
    # Notification settings
    ENABLE_NOTIFICATIONS = os.environ.get('ENABLE_NOTIFICATIONS', 'true').lower() == 'true'

class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    ENV = 'development'

class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    ENV = 'production'
    
    # Use more secure settings in production
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'

class TestingConfig(Config):
    """Testing configuration."""
    TESTING = True
    ENV = 'testing'
    DATABASE_PATH = ':memory:'  # Use in-memory database for tests

# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}