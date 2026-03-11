/**
 * ECOWELL - Google Fit Integration
 * Handles fetching and displaying live fitness data from Google Fit API
 */

class GoogleFitManager {
    constructor() {
        this.apiBaseUrl = 'http://127.0.0.1:5000';
        this.isConnected = false;
        this.init();
    }

    /**
     * Initialize Google Fit Manager
     */
    async init() {
        console.log('[INIT] Google Fit Manager initialized');
        await this.checkConnection();
        this.setupEventListeners();
    }

    /**
     * Check if user is connected to Google Fit
     */
    async checkConnection() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/fit/status`);
            const data = await response.json();
            this.isConnected = data.connected;
            console.log(`[CONNECTION] Google Fit connected: ${this.isConnected}`);
            this.updateConnectionUI();
        } catch (error) {
            console.error('[ERROR] Failed to check connection:', error);
        }
    }

    /**
     * Connect to Google Fit
     */
    connectGoogleFit() {
        console.log('[ACTION] Connecting to Google Fit...');
        window.location.href = `${this.apiBaseUrl}/fit/connect`;
    }

    /**
     * Disconnect from Google Fit
     */
    async disconnectGoogleFit() {
        console.log('[ACTION] Disconnecting from Google Fit...');
        try {
            window.location.href = `${this.apiBaseUrl}/fit/disconnect`;
        } catch (error) {
            console.error('[ERROR] Failed to disconnect:', error);
        }
    }

    /**
     * Fetch today's steps from Google Fit
     */
    async fetchTodaySteps() {
        console.log('[FETCH] Fetching today\'s steps...');

        if (!this.isConnected) {
            this.showAlert('Not connected to Google Fit', 'warning');
            return null;
        }

        try {
            const response = await fetch(`${this.apiBaseUrl}/fit/debug-sync`);
            const data = await response.json();

            if (data.status === 'success' && data.steps_data.length > 0) {
                const todayData = data.steps_data[0];
                console.log(`[SUCCESS] Today's steps: ${todayData.steps}`);
                return todayData;
            } else {
                console.warn('[WARNING] No data received');
                return null;
            }
        } catch (error) {
            console.error('[ERROR] Failed to fetch steps:', error);
            this.showAlert('Error fetching data', 'danger');
            return null;
        }
    }

    /**
     * Sync today's data with backend database
     */
    async syncTodayData() {
        console.log('[SYNC] Syncing today\'s data...');

        if (!this.isConnected) {
            this.showAlert('Please connect to Google Fit first', 'warning');
            return false;
        }

        try {
            const response = await fetch(`${this.apiBaseUrl}/fit/sync-today`);

            if (response.ok) {
                this.showAlert('Successfully synced data!', 'success');
                console.log('[SUCCESS] Data synced');
                await this.displayTodaySteps();
                return true;
            } else {
                this.showAlert('Failed to sync data', 'danger');
                return false;
            }
        } catch (error) {
            console.error('[ERROR] Failed to sync:', error);
            this.showAlert('Error syncing data', 'danger');
            return false;
        }
    }

    /**
     * Display today's steps on the page
     */
    async displayTodaySteps() {
        const stepsData = await this.fetchTodaySteps();

        if (!stepsData) {
            console.warn('[WARNING] No data to display');
            return;
        }

        const steps = stepsData.steps;
        const distance = (steps * 0.0008).toFixed(2);
        const calories = Math.round(steps * 0.04);

        console.log(`[DISPLAY] Steps: ${steps}, Distance: ${distance}km, Calories: ${calories}`);

        // Update elements with IDs
        this.updateElement('today-steps', steps.toLocaleString());
        this.updateElement('today-distance', `${distance} km`);
        this.updateElement('today-calories', `${calories} kcal`);

        // Update progress bars
        this.updateProgressBar('steps-progress', steps, 10000);
        this.updateProgressBar('calories-progress', calories, 2500);
    }

    /**
     * Update a DOM element with text
     */
    updateElement(elementId, value) {
        const element = document.getElementById(elementId);
        if (element) {
            element.textContent = value;
            console.log(`[UPDATE] ${elementId}: ${value}`);
        } else {
            console.warn(`[WARNING] Element not found: ${elementId}`);
        }
    }

    /**
     * Update progress bar
     */
    updateProgressBar(elementId, current, target) {
        const element = document.getElementById(elementId);
        if (!element) return;

        const percentage = Math.min((current / target) * 100, 100);
        element.style.width = `${percentage}%`;
        element.textContent = `${Math.round(percentage)}%`;
        console.log(`[PROGRESS] ${elementId}: ${percentage.toFixed(1)}%`);
    }

    /**
     * Show alert message
     */
    showAlert(message, type = 'info') {
        console.log(`[ALERT] ${type.toUpperCase()}: ${message}`);

        // Try to find existing alert container
        let alertContainer = document.getElementById('alert-container');
        if (!alertContainer) {
            alertContainer = document.createElement('div');
            alertContainer.id = 'alert-container';
            alertContainer.style.cssText = 'position: fixed; top: 20px; right: 20px; z-index: 9999;';
            document.body.appendChild(alertContainer);
        }

        // Create alert element
        const alertId = `alert-${Date.now()}`;
        const alertHtml = `
            <div id="${alertId}" class="alert alert-${type} alert-dismissible fade show" role="alert" style="min-width: 300px; margin-bottom: 10px;">
                <strong>${type.charAt(0).toUpperCase() + type.slice(1)}:</strong> ${message}
                <button type="button" class="btn-close" onclick="document.getElementById('${alertId}').remove()"></button>
            </div>
        `;

        alertContainer.insertAdjacentHTML('beforeend', alertHtml);

        // Auto-remove after 5 seconds
        setTimeout(() => {
            const alert = document.getElementById(alertId);
            if (alert) alert.remove();
        }, 5000);
    }

    /**
     * Update UI based on connection status
     */
    updateConnectionUI() {
        const connectBtn = document.getElementById('connect-fit-btn');
        const disconnectBtn = document.getElementById('disconnect-fit-btn');
        const syncBtn = document.getElementById('sync-fit-btn');
        const statusBadge = document.getElementById('fit-status-badge');

        if (connectBtn) {
            connectBtn.style.display = this.isConnected ? 'none' : 'block';
        }
        if (disconnectBtn) {
            disconnectBtn.style.display = this.isConnected ? 'block' : 'none';
        }
        if (syncBtn) {
            syncBtn.disabled = !this.isConnected;
        }
        if (statusBadge) {
            statusBadge.textContent = this.isConnected ? 'Connected' : 'Disconnected';
            statusBadge.className = `badge ${this.isConnected ? 'bg-success' : 'bg-danger'}`;
        }

        console.log(`[UI] Connection UI updated: ${this.isConnected ? 'connected' : 'disconnected'}`);
    }

    /**
     * Setup event listeners for buttons
     */
    setupEventListeners() {
        const connectBtn = document.getElementById('connect-fit-btn');
        const disconnectBtn = document.getElementById('disconnect-fit-btn');
        const syncBtn = document.getElementById('sync-fit-btn');
        const displayBtn = document.getElementById('display-steps-btn');

        if (connectBtn) {
            connectBtn.addEventListener('click', () => this.connectGoogleFit());
        }
        if (disconnectBtn) {
            disconnectBtn.addEventListener('click', () => this.disconnectGoogleFit());
        }
        if (syncBtn) {
            syncBtn.addEventListener('click', () => this.syncTodayData());
        }
        if (displayBtn) {
            displayBtn.addEventListener('click', () => this.displayTodaySteps());
        }

        console.log('[LISTENERS] Event listeners setup complete');
    }

    /**
     * Get detailed statistics
     */
    async getStatistics(days = 7) {
        console.log(`[STATS] Fetching statistics for last ${days} days...`);

        try {
            const response = await fetch(`${this.apiBaseUrl}/debug-activity-data`);
            const data = await response.json();

            if (data.count > 0) {
                const stats = this.calculateStatistics(data.activities);
                console.log('[STATS] Statistics calculated:', stats);
                return stats;
            }
        } catch (error) {
            console.error('[ERROR] Failed to get statistics:', error);
        }
        return null;
    }

    /**
     * Calculate statistics from activities
     */
    calculateStatistics(activities) {
        let totalSteps = 0;
        let totalCalories = 0;
        let avgSteps = 0;
        const stepsList = [];

        activities.forEach(activity => {
            totalSteps += activity.steps;
            totalCalories += activity.calories;
            stepsList.push(activity.steps);
        });

        avgSteps = activities.length > 0 ? Math.round(totalSteps / activities.length) : 0;

        return {
            totalSteps,
            totalCalories,
            avgSteps,
            maxSteps: Math.max(...stepsList),
            minSteps: Math.min(...stepsList),
            daysTracked: activities.length
        };
    }

    /**
     * Display statistics on page
     */
    async displayStatistics() {
        const stats = await this.getStatistics();

        if (!stats) {
            this.showAlert('Could not load statistics', 'warning');
            return;
        }

        this.updateElement('total-steps', stats.totalSteps.toLocaleString());
        this.updateElement('avg-steps', stats.avgSteps.toLocaleString());
        this.updateElement('max-steps', stats.maxSteps.toLocaleString());
        this.updateElement('total-calories', stats.totalCalories.toLocaleString());
        this.updateElement('days-tracked', stats.daysTracked);

        console.log('[DISPLAY] Statistics displayed on page');
    }
}

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.googleFitManager = new GoogleFitManager();
    console.log('[READY] Google Fit Manager ready for use');
});
