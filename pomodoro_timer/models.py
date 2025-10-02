"""
This module defines the core data structures for the Pomodoro timer application.
"""
from dataclasses import dataclass, field
from typing import Dict

@dataclass
class TimerConfig:
    """
    Holds the configuration for the timer sessions.

    Attributes:
        work_minutes (int): Duration of a work session in minutes.
        short_break_minutes (int): Duration of a short break in minutes.
        long_break_minutes (int): Duration of a long break in minutes.
        long_break_interval (int): Number of work sessions before a long break.
    """
    work_minutes: int = 25
    short_break_minutes: int = 5
    long_break_minutes: int = 15
    long_break_interval: int = 4

    def to_dict(self) -> Dict:
        """Serializes the configuration to a dictionary."""
        return {
            "work_minutes": self.work_minutes,
            "short_break_minutes": self.short_break_minutes,
            "long_break_minutes": self.long_break_minutes,
            "long_break_interval": self.long_break_interval,
        }

@dataclass
class TimerState:
    """
    Represents the current state of the Pomodoro timer at any given moment.

    Attributes:
        is_running (bool): True if the timer is currently ticking.
        is_paused (bool): True if the timer is paused.
        session_type (str): The current session type ('work', 'short_break', 'long_break').
        remaining_seconds (int): The time left in the current session, in seconds.
        completed_sessions (int): The number of work sessions completed.
        total_focus_seconds (int): The total accumulated time spent in work sessions.
    """
    is_running: bool = False
    is_paused: bool = False
    session_type: str = "work"
    remaining_seconds: int = 25 * 60
    completed_sessions: int = 0
    total_focus_seconds: int = 0

    def to_dict(self) -> Dict:
        """Serializes the state to a dictionary for client-side consumption."""
        return {
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "session_type": self.session_type,
            "remaining_seconds": self.remaining_seconds,
            "completed_sessions": self.completed_sessions,
            "total_focus_seconds": self.total_focus_seconds,
            "total_focus_time_formatted": self.formatted_focus_time,
        }

    @property
    def formatted_focus_time(self) -> str:
        """Returns the total focus time as a formatted string (e.g., '1h 30m')."""
        hours = self.total_focus_seconds // 3600
        minutes = (self.total_focus_seconds % 3600) // 60
        return f"{hours}h {minutes}m"
