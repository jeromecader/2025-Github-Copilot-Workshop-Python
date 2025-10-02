# Pomodoro Web Application: Architecture Proposal

## 1. Overview

This document outlines the proposed architecture for the Pomodoro web application. The architecture is designed to be robust, scalable, and highly testable, following modern software design principles. It separates the core business logic from the web framework and other infrastructure concerns, allowing for independent development, testing, and evolution of each part of the system.

The core of the application is a testable, dependency-injected `PomodoroTimerService` that manages the timer's state and logic. This service is consumed by a Flask and SocketIO-based web layer, which handles user interactions and real-time updates.

## 2. Guiding Principles

The architecture is guided by the following principles:

-   **Separation of Concerns**: The application is divided into distinct layers:
    -   **Core Domain Logic**: The rules and processes of the Pomodoro technique.
    -   **Application Service Layer**: Orchestrates the domain logic.
    -   **Infrastructure Layer**: Handles external concerns like web requests, database persistence, time, and threading.
-   **Dependency Injection (DI)**: Dependencies are "injected" into components rather than being created internally. This decouples components and is the key to making the architecture testable.
-   **Protocol-Based Design**: Interfaces for dependencies are defined using Python's `Protocol`. This allows for loose coupling and easy implementation of mock objects (test doubles) for unit testing.
-   **Testability**: Every component, especially the core business logic, is designed to be easily and thoroughly tested without relying on external systems like databases or real-time clocks.

## 3. Architecture Components

The application is composed of the following key components:

![Architecture Diagram](https://i.imgur.com/rA9Y3hV.png)

### 3.1. Core Domain (`pomodoro_app.py`)

-   **`PomodoroConfig`**: A data class holding the configuration for the timer (e.g., work duration, break duration).
-   **`PomodoroSession`**: A data class representing a single Pomodoro session (work or break).

### 3.2. Application & Service Layer (`refactored_timer.py`)

This is the heart of the application, containing the main business logic, free from any web or framework-specific code.

-   **`PomodoroTimerService`**:
    -   The central service that manages the timer's state machine (e.g., starting, pausing, stopping, and resetting sessions).
    -   It is initialized with dependencies (`TimeService`, `TimerRepository`, `TimerEventHandler`), making it fully testable.
    -   It is stateless in the sense that its behavior depends only on its current state object and its injected dependencies.

-   **Dependency Protocols (Interfaces)**:
    -   **`TimeService`**: An interface for time-related operations (`now()`, `sleep()`). This allows us to use a `MockTimeService` in tests to control time.
    -   **`TimerRepository`**: An interface for persisting session data (`save_session()`, `get_today_sessions()`). This allows us to use an `InMemoryTimerRepository` for fast, isolated tests.
    -   **`TimerEventHandler`**: An interface for handling events that occur in the timer service (e.g., `on_session_started`, `on_timer_tick`). This decouples the core logic from the notification mechanism (like WebSockets).

-   **`TimerController`**:
    -   A component responsible for managing the background thread that drives the timer's ticks.
    -   It can be disabled during testing to allow for synchronous, deterministic test execution.

### 3.3. Infrastructure Layer

This layer contains the implementation details and integrations with external systems.

-   **Web Framework (`main.py`)**:
    -   **Flask**: Used to serve the main HTML page and handle HTTP requests.
    -   **Flask-SocketIO**: Used for real-time, bidirectional communication between the client and server to send timer updates.
    -   The web layer instantiates the `PomodoroTimerService` with "real" production dependencies (`SystemTimeService`, `InMemoryTimerRepository`, and a SocketIO-based event handler).

-   **Service Implementations (`refactored_timer.py`)**:
    -   **`SystemTimeService`**: The production implementation of `TimeService` that uses the system's actual clock.
    -   **`InMemoryTimerRepository`**: The production implementation for storing session data. For a more persistent application, this could be replaced with a `DatabaseTimerRepository` without changing the core service logic.

-   **Frontend (`static/`)**:
    -   **HTML, CSS, JavaScript**: The user interface of the application.
    -   JavaScript connects to the server via Socket.IO to receive timer updates and sends commands to start/pause/reset the timer.

### 3.4. Testing Layer (`tests/`)

-   A comprehensive suite of tests that ensures the correctness of the application.
-   **`test_refactored.py`**: Unit tests for the `PomodoroTimerService` using mock dependencies. These tests are fast, isolated, and cover all business logic and edge cases.
-   **Mock Implementations**:
    -   **`MockTimeService`**: A test double for `TimeService` that allows tests to manipulate time (e.g., advance time by 25 minutes instantly).
    -   **`MockEventHandler`**: A test double that records events, allowing tests to assert that specific events were triggered.

## 4. Data Flow Example: Starting a Timer

1.  **Client**: The user clicks the "Start" button in their browser.
2.  **Frontend (JS)**: A Socket.IO event (e.g., `'start_timer'`) is emitted to the server.
3.  **Web Layer (`main.py`)**: The Socket.IO server receives the event and calls the `start_session()` method on the `PomodoroTimerService` instance.
4.  **Service Layer (`refactored_timer.py`)**:
    -   The `PomodoroTimerService` creates a new `PomodoroSession`.
    -   It updates its internal state to `running`.
    -   It calls `on_session_started()` on its `TimerEventHandler` dependency.
5.  **Event Handling**: The SocketIO-based event handler receives the `on_session_started` call and emits a `'session_started'` event back to the client with the session details.
6.  **Background Ticks**: The `TimerController`'s background thread periodically calls the `tick()` method on the `PomodoroTimerService`.
7.  **Tick Handling**:
    -   The `tick()` method decrements the remaining time.
    -   It calls `on_timer_tick()` on the `TimerEventHandler`.
    -   The event handler emits a `'timer_update'` event to all clients, which then update their UI.

## 5. Testing Strategy

This architecture enables a multi-layered testing strategy:

-   **Unit Tests**: The core business logic in `PomodoroTimerService` is tested in complete isolation. These tests are extremely fast and reliable. We use our mock objects (`MockTimeService`, `MockEventHandler`, `InMemoryTimerRepository`) to simulate different scenarios and verify behavior.
-   **Integration Tests**: We can test the integration between the web layer (`main.py`) and the service layer, ensuring that API endpoints and Socket.IO events correctly interact with the `PomodoroTimerService`.
-   **End-to-End (E2E) Tests**: These tests can run against a live server to simulate real user interaction from the browser, though they are slower and used more sparingly.

The ability to disable threading in the `TimerController` is crucial for making tests deterministic and free of race conditions.

## 6. Directory Structure

```
.
├── main.py                     # Flask/SocketIO web application entry point
├── pomodoro_app.py             # Core data models (PomodoroConfig, PomodoroSession)
├── refactored_timer.py         # Core business logic and service architecture
├── requirements.txt            # Python dependencies
├── architecture.md             # This file
├── static/
│   ├── css/
│   │   └── style.css           # Stylesheets
│   ├── js/
│   │   └── main.js             # Frontend JavaScript logic
│   └── index.html              # Main HTML file
└── tests/
    ├── __init__.py
    └── test_refactored.py      # Unit tests for the refactored timer service
```