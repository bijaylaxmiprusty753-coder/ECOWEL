#!/usr/bin/env python3
"""
Start Flask server and show ALL output (especially timing logs)
Make sync request from browser developer tools or curl
"""
import subprocess
import os

os.chdir('c:\\Users\\Subham\\Desktop\\ECOWELL')

print("\n" + "="*70)
print("STARTING FLASK WITH SYNC TIMINGS VISIBLE")
print("="*70)
print("\nServer will display timing information for Google Fit API calls.")
print("Open browser and:")
print("  1. Go to: http://127.0.0.1:5000")
print("  2. Login with: test@test.com / password123")
print("  3. Click 'Sync Today' button")
print("  4. Watch the console below for timing logs")
print("\n" + "="*70 + "\n")

# Start Flask - don't redirect output, show everything
subprocess.run([
    'C:/Users/Subham/AppData/Local/Programs/Python/Python39/python.exe',
    'app.py'
])
