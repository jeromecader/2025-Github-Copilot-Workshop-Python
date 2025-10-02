/**
 * Pomodoro Timer Application
 * Modern JavaScript implementation with real-time updates
 */

class PomodoroApp {
    constructor(config = {}, initialStats = {}) {
        // Configuration
        this.config = {
            work_duration: 25 * 60,
            short_break_duration: 5 * 60,
            long_break_duration: 15 * 60,
            sessions_until_long_break: 4,
            ...config
        };

        // State
        this.currentSession = null;
        this.isRunning = false;
        this.isPaused = false;
        this.remainingTime = 0;
        this.currentSessionType = 'work';
        this.stats = {
            completed_sessions: 0,
            total_focus_time: 0,
            total_focus_time_formatted: '0分',
            ...initialStats
        };

        // DOM elements
        this.elements = {};
        
        // Socket connection
        this.socket = null;
        
        // Audio
        this.completeSound = null;
        
        // Notification permission
        this.notificationsEnabled = false;
        
        // Animation frame for smooth updates
        this.animationFrame = null;
    }

    /**
     * Initialize the application
     */
    init() {
        this.initializeElements();
        this.initializeSocket();
        this.initializeAudio();
        this.initializeNotifications();
        this.bindEvents();
        this.updateDisplay();
        this.requestNotificationPermission();
        
        console.log('🍅 Pomodoro Timer initialized');
    }

    /**
     * Initialize DOM element references
     */
    initializeElements() {
        this.elements = {
            timerWindow: document.getElementById('timerWindow'),
            statusText: document.getElementById('statusText'),
            timerDisplay: document.getElementById('timerDisplay'),
            progressCircle: document.getElementById('progressCircle'),
            startBtn: document.getElementById('startBtn'),
            pauseBtn: document.getElementById('pauseBtn'),
            resumeBtn: document.getElementById('resumeBtn'),
            resetBtn: document.getElementById('resetBtn'),
            completedSessions: document.getElementById('completedSessions'),
            totalFocusTime: document.getElementById('totalFocusTime'),
            sessionBtns: document.querySelectorAll('.session-btn'),
            notificationDialog: document.getElementById('notificationDialog'),
            enableNotifications: document.getElementById('enableNotifications'),
            disableNotifications: document.getElementById('disableNotifications')
        };
    }

    /**
     * Initialize Socket.IO connection
     */
    initializeSocket() {
        this.socket = io();
        
        this.socket.on('connect', () => {
            console.log('🔌 Connected to server');
            this.socket.emit('request_status');
        });

        this.socket.on('timer_update', (data) => {
            this.handleTimerUpdate(data);
        });

        this.socket.on('session_completed', (data) => {
            this.handleSessionCompleted(data);
        });

        this.socket.on('stats_update', (data) => {
            this.updateStats(data);
        });

        this.socket.on('disconnect', () => {
            console.log('🔌 Disconnected from server');
        });
    }

    /**
     * Initialize audio elements
     */
    initializeAudio() {
        this.completeSound = document.getElementById('completeSound');
        if (this.completeSound) {
            this.completeSound.volume = 0.5;
        }
    }

    /**
     * Initialize notifications
     */
    initializeNotifications() {
        // Check if notifications are supported
        if ('Notification' in window) {
            this.notificationsEnabled = Notification.permission === 'granted';
        }
    }

    /**
     * Request notification permission
     */
    requestNotificationPermission() {
        if ('Notification' in window && Notification.permission === 'default') {
            this.elements.notificationDialog.style.display = 'flex';
        }
    }

    /**
     * Bind event listeners
     */
    bindEvents() {
        // Timer controls
        this.elements.startBtn.addEventListener('click', () => this.startSession());
        this.elements.pauseBtn.addEventListener('click', () => this.pauseSession());
        this.elements.resumeBtn.addEventListener('click', () => this.resumeSession());
        this.elements.resetBtn.addEventListener('click', () => this.resetSession());

        // Session type buttons
        this.elements.sessionBtns.forEach(btn => {
            btn.addEventListener('click', (e) => {
                this.selectSessionType(e.target.dataset.type);
            });
        });

        // Notification permission buttons
        this.elements.enableNotifications.addEventListener('click', () => {
            this.enableNotifications();
        });

        this.elements.disableNotifications.addEventListener('click', () => {
            this.disableNotifications();
        });

        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (e.code === 'Space' && !e.target.matches('button')) {
                e.preventDefault();
                if (this.isRunning && !this.isPaused) {
                    this.pauseSession();
                } else if (this.isPaused) {
                    this.resumeSession();
                } else {
                    this.startSession();
                }
            }
        });

        // Window visibility change (pause when window is hidden)
        document.addEventListener('visibilitychange', () => {
            if (document.hidden && this.isRunning && !this.isPaused) {
                // Don't automatically pause, but could add this feature
            }
        });
    }

    /**
     * Handle timer updates from server
     */
    handleTimerUpdate(data) {
        this.isRunning = data.is_running || false;
        this.isPaused = data.is_paused || false;
        this.remainingTime = data.remaining_time || 0;
        this.currentSession = data.session;

        if (this.currentSession) {
            this.currentSessionType = this.currentSession.session_type;
        }

        this.updateDisplay();
        this.updateButtons();
        this.updateProgress();
    }

    /**
     * Handle session completion
     */
    handleSessionCompleted(data) {
        this.playCompletionSound();
        this.showCompletionNotification(data.completed_session);
        this.addCompletionEffect();
        this.updateStats(data.stats);
        
        // Suggest next session type
        if (data.next_session_type) {
            this.suggestNextSession(data.next_session_type);
        }
    }

    /**
     * Start a new session
     */
    async startSession() {
        try {
            const response = await fetch('/api/start', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    session_type: this.currentSessionType
                })
            });

            const data = await response.json();
            if (data.success) {
                console.log('✅ Session started:', data.message);
            }
        } catch (error) {
            console.error('❌ Error starting session:', error);
            this.showError('セッションの開始に失敗しました');
        }
    }

    /**
     * Pause current session
     */
    async pauseSession() {
        try {
            const response = await fetch('/api/pause', {
                method: 'POST'
            });

            const data = await response.json();
            if (data.success) {
                console.log('⏸️ Session paused');
            }
        } catch (error) {
            console.error('❌ Error pausing session:', error);
        }
    }

    /**
     * Resume paused session
     */
    async resumeSession() {
        try {
            const response = await fetch('/api/resume', {
                method: 'POST'
            });

            const data = await response.json();
            if (data.success) {
                console.log('▶️ Session resumed');
            }
        } catch (error) {
            console.error('❌ Error resuming session:', error);
        }
    }

    /**
     * Reset current session
     */
    async resetSession() {
        try {
            const response = await fetch('/api/reset', {
                method: 'POST'
            });

            const data = await response.json();
            if (data.success) {
                console.log('🔄 Session reset');
            }
        } catch (error) {
            console.error('❌ Error resetting session:', error);
        }
    }

    /**
     * Select session type
     */
    selectSessionType(type) {
        if (this.isRunning) {
            return; // Don't allow changing during active session
        }

        this.currentSessionType = type;
        
        // Update UI
        this.elements.sessionBtns.forEach(btn => {
            btn.classList.toggle('active', btn.dataset.type === type);
        });

        // Update timer display
        const durations = {
            work: this.config.work_duration,
            short_break: this.config.short_break_duration,
            long_break: this.config.long_break_duration
        };

        this.remainingTime = durations[type];
        this.updateDisplay();
        this.updateProgress();
    }

    /**
     * Update timer display
     */
    updateDisplay() {
        const minutes = Math.floor(this.remainingTime / 60);
        const seconds = this.remainingTime % 60;
        const timeString = `${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        
        this.elements.timerDisplay.textContent = timeString;

        // Update status text
        const statusMap = {
            work: '作業中',
            short_break: '短い休憩',
            long_break: '長い休憩'
        };

        let statusText = statusMap[this.currentSessionType] || '待機中';
        if (this.isPaused) {
            statusText += ' (一時停止)';
        }

        this.elements.statusText.textContent = statusText;

        // Update window class for styling
        this.elements.timerWindow.className = `timer-window ${this.currentSessionType}`;
        if (this.isPaused) {
            this.elements.timerWindow.classList.add('paused');
        }

        // Update page title
        document.title = `${timeString} - ${statusText} | ポモドーロタイマー`;
    }

    /**
     * Update button states
     */
    updateButtons() {
        this.elements.startBtn.style.display = this.isRunning ? 'none' : 'inline-block';
        this.elements.pauseBtn.style.display = (this.isRunning && !this.isPaused) ? 'inline-block' : 'none';
        this.elements.resumeBtn.style.display = this.isPaused ? 'inline-block' : 'none';
        this.elements.resetBtn.disabled = !this.isRunning && !this.isPaused;

        // Disable session type buttons during active session
        this.elements.sessionBtns.forEach(btn => {
            btn.disabled = this.isRunning;
        });
    }

    /**
     * Update circular progress
     */
    updateProgress() {
        const totalDuration = this.getCurrentSessionDuration();
        const progress = totalDuration > 0 ? (totalDuration - this.remainingTime) / totalDuration : 0;
        const circumference = 2 * Math.PI * 130; // radius = 130
        const dashOffset = circumference - (progress * circumference);
        
        this.elements.progressCircle.style.strokeDashoffset = dashOffset;
    }

    /**
     * Get current session duration
     */
    getCurrentSessionDuration() {
        const durations = {
            work: this.config.work_duration,
            short_break: this.config.short_break_duration,
            long_break: this.config.long_break_duration
        };
        return durations[this.currentSessionType] || this.config.work_duration;
    }

    /**
     * Update statistics
     */
    updateStats(stats) {
        this.stats = { ...this.stats, ...stats };
        this.elements.completedSessions.textContent = this.stats.completed_sessions;
        this.elements.totalFocusTime.textContent = this.stats.total_focus_time_formatted;
    }

    /**
     * Play completion sound
     */
    playCompletionSound() {
        if (this.completeSound) {
            this.completeSound.currentTime = 0;
            this.completeSound.play().catch(e => {
                console.log('Could not play sound:', e.message);
            });
        }
    }

    /**
     * Show completion notification
     */
    showCompletionNotification(session) {
        if (this.notificationsEnabled && 'Notification' in window) {
            const typeMap = {
                work: '作業セッション',
                short_break: '短い休憩',
                long_break: '長い休憩'
            };

            const title = `${typeMap[session.session_type]}完了！`;
            const body = 'お疲れ様でした。次のセッションの準備はいかがですか？';

            new Notification(title, {
                body: body,
                icon: '/static/images/pomodoro-icon.png',
                tag: 'pomodoro-complete'
            });
        }
    }

    /**
     * Add visual completion effect
     */
    addCompletionEffect() {
        this.elements.timerWindow.classList.add('completed');
        setTimeout(() => {
            this.elements.timerWindow.classList.remove('completed');
        }, 3000);
    }

    /**
     * Suggest next session type
     */
    suggestNextSession(nextType) {
        setTimeout(() => {
            const typeMap = {
                work: '作業',
                short_break: '短い休憩',
                long_break: '長い休憩'
            };

            if (confirm(`次は${typeMap[nextType]}セッションです。開始しますか？`)) {
                this.selectSessionType(nextType);
                this.startSession();
            } else {
                this.selectSessionType(nextType);
            }
        }, 1000);
    }

    /**
     * Enable notifications
     */
    enableNotifications() {
        if ('Notification' in window) {
            Notification.requestPermission().then(permission => {
                this.notificationsEnabled = permission === 'granted';
                this.elements.notificationDialog.style.display = 'none';
                
                if (this.notificationsEnabled) {
                    console.log('🔔 Notifications enabled');
                }
            });
        }
    }

    /**
     * Disable notifications
     */
    disableNotifications() {
        this.elements.notificationDialog.style.display = 'none';
        console.log('🔕 Notifications disabled');
    }

    /**
     * Show error message
     */
    showError(message) {
        // Could implement a toast notification system here
        console.error('Error:', message);
        alert(message); // Simple fallback
    }

    /**
     * Clean up resources
     */
    destroy() {
        if (this.socket) {
            this.socket.disconnect();
        }
        
        if (this.animationFrame) {
            cancelAnimationFrame(this.animationFrame);
        }
    }
}

// Export for use
window.PomodoroApp = PomodoroApp;