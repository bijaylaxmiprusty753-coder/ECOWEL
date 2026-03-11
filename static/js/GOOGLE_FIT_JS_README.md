# ECOWELL Google Fit Integration - JavaScript Documentation

## Overview

The `google-fit.js` file provides a complete JavaScript interface to interact with your Python Flask backend and Google Fit API. It handles:

✅ Connecting/disconnecting from Google Fit  
✅ Fetching real-time step data  
✅ Syncing data to the database  
✅ Displaying statistics and progress  
✅ Error handling and alerts  

---

## Installation

### 1. Include the Script in Your HTML

Add this to your HTML file (in the `<head>` or before `</body>`):

```html
<script src="{{ url_for('static', filename='js/google-fit.js') }}"></script>
```

### 2. Make Sure Bootstrap is Included

The manager works best with Bootstrap for styling alerts and progress bars:

```html
<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
```

---

## Core Class: GoogleFitManager

The main class that handles all Google Fit operations.

### Initialization

**Automatic (Recommended):**
```javascript
// Automatically initialized on DOM ready
window.googleFitManager
```

**Manual:**
```javascript
const fitManager = new GoogleFitManager();
```

---

## API Reference

### Connection Methods

#### `checkConnection()`
Checks if the user is connected to Google Fit.

```javascript
await googleFitManager.checkConnection();
console.log(googleFitManager.isConnected); // true or false
```

#### `connectGoogleFit()`
Redirects user to Google OAuth consent screen.

```javascript
<button onclick="googleFitManager.connectGoogleFit()">
    Connect Google Fit
</button>
```

#### `disconnectGoogleFit()`
Disconnects from Google Fit and clears session.

```javascript
<button onclick="googleFitManager.disconnectGoogleFit()">
    Disconnect
</button>
```

---

### Data Fetching Methods

#### `fetchTodaySteps()`
Fetches today's step count from Google Fit API.

```javascript
const stepsData = await googleFitManager.fetchTodaySteps();
console.log(stepsData);
// Output: { date: "2026-02-17", steps: 7057 }
```

#### `syncTodayData()`
Syncs today's data with the backend database.

```javascript
const success = await googleFitManager.syncTodayData();
if (success) {
    console.log('Data synced successfully!');
}
```

#### `getStatistics(days = 7)`
Fetches statistics for the past N days.

```javascript
const stats = await googleFitManager.getStatistics(7);
console.log(stats);
// Output:
// {
//     totalSteps: 50000,
//     totalCalories: 15000,
//     avgSteps: 7142,
//     maxSteps: 10000,
//     minSteps: 3000,
//     daysTracked: 7
// }
```

---

### Display Methods

#### `displayTodaySteps()`
Fetches and displays today's steps on the page.

Automatically updates elements with IDs:
- `today-steps` - Number of steps
- `today-distance` - Distance in km
- `today-calories` - Calories burned
- `steps-progress` - Progress bar (0-10000)
- `calories-progress` - Progress bar (0-2500)

```javascript
<div id="today-steps">0</div>
<div id="today-distance">0 km</div>
<div id="today-calories">0 kcal</div>

<script>
googleFitManager.displayTodaySteps();
</script>
```

#### `displayStatistics()`
Displays weekly statistics on the page.

Automatically updates elements with IDs:
- `total-steps`
- `avg-steps`
- `max-steps`
- `total-calories`
- `days-tracked`

```javascript
<p>Total Steps: <span id="total-steps">0</span></p>
<p>Average Steps: <span id="avg-steps">0</span></p>

<script>
googleFitManager.displayStatistics();
</script>
```

#### `updateElement(elementId, value)`
Updates a DOM element with text content.

```javascript
googleFitManager.updateElement('today-steps', '7057');
```

#### `updateProgressBar(elementId, current, target)`
Updates a progress bar element.

```javascript
googleFitManager.updateProgressBar('steps-progress', 7057, 10000);
// Sets bar to 70.57%
```

#### `showAlert(message, type)`
Shows a dismissible alert to the user.

Types: `'info'`, `'success'`, `'warning'`, `'danger'`

```javascript
googleFitManager.showAlert('Data synced successfully!', 'success');
googleFitManager.showAlert('Please connect to Google Fit first', 'warning');
googleFitManager.showAlert('Error fetching data', 'danger');
```

---

## HTML Element IDs Reference

| Element ID | Purpose | Example |
|-----------|---------|---------|
| `connect-fit-btn` | Connect button | Appears when disconnected |
| `disconnect-fit-btn` | Disconnect button | Appears when connected |
| `sync-fit-btn` | Sync button | Disabled until connected |
| `display-steps-btn` | Refresh display button | Always enabled |
| `fit-status-badge` | Connection status | Shows "Connected" or "Disconnected" |
| `today-steps` | Today's step display | Shows step count |
| `today-distance` | Today's distance display | Shows km |
| `today-calories` | Today's calories display | Shows kcal |
| `steps-progress` | Steps progress bar | Fills to 100% at 10k steps |
| `calories-progress` | Calories progress bar | Fills to 100% at 2.5k calories |
| `total-steps` | Weekly total steps | Statistics display |
| `avg-steps` | Average daily steps | Statistics display |
| `max-steps` | Best day steps | Statistics display |
| `total-calories` | Weekly total calories | Statistics display |
| `days-tracked` | Days tracked | Statistics display |

---

## Quick Start Examples

### Example 1: Simple Dashboard

```html
<!DOCTYPE html>
<html>
<head>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
</head>
<body>
    <div class="container mt-5">
        <h1>My Fitness Stats</h1>
        
        <button id="sync-fit-btn" class="btn btn-primary">Sync Data</button>
        
        <p>Steps: <strong id="today-steps">0</strong></p>
        <p>Distance: <strong id="today-distance">0 km</strong></p>
        <p>Calories: <strong id="today-calories">0 kcal</strong></p>
    </div>

    <script src="{{ url_for('static', filename='js/google-fit.js') }}"></script>
    <script>
        document.addEventListener('DOMContentLoaded', () => {
            googleFitManager.displayTodaySteps();
        });
    </script>
</body>
</html>
```

### Example 2: Activity Page Integration

```html
<!-- Add this to activity.html -->

<div id="google-fit-section">
    <h3>Real-time Google Fit Data</h3>
    
    <div class="btn-group">
        <button id="connect-fit-btn" class="btn btn-primary">Connect Google Fit</button>
        <button id="sync-fit-btn" class="btn btn-success" disabled>Sync Today</button>
        <button id="display-steps-btn" class="btn btn-info">Refresh</button>
    </div>
    
    <div class="row mt-3">
        <div class="col-md-4">
            <div class="card">
                <div class="card-body">
                    <p class="card-title">Today's Steps</p>
                    <h2 id="today-steps">0</h2>
                </div>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card">
                <div class="card-body">
                    <p class="card-title">Distance</p>
                    <h2 id="today-distance">0 km</h2>
                </div>
            </div>
        </div>
        <div class="col-md-4">
            <div class="card">
                <div class="card-body">
                    <p class="card-title">Calories</p>
                    <h2 id="today-calories">0 kcal</h2>
                </div>
            </div>
        </div>
    </div>
</div>

<script src="{{ url_for('static', filename='js/google-fit.js') }}"></script>
```

### Example 3: Auto-refresh Data Every 30 Seconds

```javascript
document.addEventListener('DOMContentLoaded', () => {
    // Initial display
    googleFitManager.displayTodaySteps();
    
    // Auto-refresh every 30 seconds
    setInterval(() => {
        if (googleFitManager.isConnected) {
            googleFitManager.displayTodaySteps();
        }
    }, 30000);
});
```

### Example 4: Debugging

```javascript
// Enable debugging in console
localStorage.debug = 'ecowell:*';

// Check connection status
console.log('Connected:', googleFitManager.isConnected);

// Fetch raw data
const data = await googleFitManager.fetchTodaySteps();
console.log('Today steps:', data);

// Get full statistics
const stats = await googleFitManager.getStatistics();
console.log('Weekly stats:', stats);
```

---

## Error Handling

The manager has built-in error handling:

```javascript
// All methods are try-catch protected
// Errors are logged to console
// User-friendly alerts are shown

// Example error handling:
googleFitManager.showAlert('Error syncing data', 'danger');
```

Console logging:
- `[INIT]` - Initialization messages
- `[CONNECTION]` - Connection status changes
- `[FETCH]` - Data fetching operations
- `[SYNC]` - Synchronization operations
- `[DISPLAY]` - UI update operations
- `[ERROR]` - Error messages
- `[WARNING]` - Warning messages

---

## Backend Endpoints Used

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/fit/status` | GET | Check connection status |
| `/fit/connect` | GET | Redirect to Google OAuth |
| `/fit/disconnect` | GET | Disconnect from Google Fit |
| `/fit/debug-sync` | GET | Get today's step data |
| `/fit/sync-today` | GET | Sync today's data to DB |
| `/debug-activity-data` | GET | Get historical statistics |

---

## Troubleshooting

### Issue: "Not connected to Google Fit"
**Solution:** Click the Connect button and complete the OAuth flow.

### Issue: Steps showing as 2102 instead of actual steps
**Solution:** The sync might be using wrong timezone. Data will sync once timezone is correctly set in backend (Asia/Kolkata for India).

### Issue: Buttons not appearing
**Solution:** Make sure element IDs match exactly:
- `connect-fit-btn`
- `disconnect-fit-btn`
- `sync-fit-btn`

### Issue: Data not updating
**Solution:** 
1. Check if connected: `console.log(googleFitManager.isConnected)`
2. Manually sync: Click "Sync Today's Data" button
3. Check browser console for errors

---

## Full Example File

See `static/html/fitness-dashboard-example.html` for a complete working example.

---

## Code Quality

✅ Fully documented with JSDoc comments  
✅ Comprehensive error handling  
✅ Automatic initialization  
✅ Event listeners setup  
✅ Console logging for debugging  
✅ Alert notifications system  
✅ Progress bar animations  

---

## Version Info

- **Version:** 1.0
- **Last Updated:** Feb 17, 2026
- **Compatible With:** All modern browsers with ES6 support
- **Dependencies:** Bootstrap 5.x (optional, for alerts styling)
