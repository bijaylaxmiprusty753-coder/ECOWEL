#!/usr/bin/env python3
"""
Run Flask in subprocess and time a sync request
Shows both request time and server logs
"""
import subprocess
import time
import requests
from requests.auth import HTTPBasicAuth
import threading
import sys

print("\n" + "="*70)
print("STARTING FLASK SERVER WITH LOGGING")
print("="*70)

# Start Flask in subprocess
proc = subprocess.Popen(
    [
        'C:/Users/Subham/AppData/Local/Programs/Python/Python39/python.exe',
        'app.py'
    ],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    cwd='c:\\Users\\Subham\\Desktop\\ECOWELL'
)

# Print server logs in a thread
def print_logs():
    for line in proc.stdout:
        if '[TIMER]' in line or '[SYNC]' in line or '[FETCH]' in line or '[OK]' in line or '[ERROR]' in line or '[WARNING]' in line:
            print(f"[SERVER] {line.rstrip()}")

log_thread = threading.Thread(target=print_logs, daemon=True)
log_thread.start()

# Wait for server to start
print("\nWaiting for server to start...")
time.sleep(3)

# Create session for auth
session = requests.Session()

# Login
print("\nLogging in...")
login_data = {'email': 'test@test.com', 'password': 'password123'}
session.post('http://127.0.0.1:5000/login', data=login_data, allow_redirects=True)

# Test sync multiple times
print("\n" + "="*70)
print("TESTING SYNC ENDPOINT")
print("="*70)

for i in range(2):
    print(f"\n>>> SYNC TEST {i+1}")
    start = time.time()
    
    try:
        response = session.get('http://127.0.0.1:5000/fit/sync-today', timeout=120)
        elapsed = time.time() - start
        
        print(f"Status: {response.status_code}")
        print(f"Total Request Time: {elapsed:.2f}s")
        
        # Give server time to print logs
        time.sleep(1)
        
    except Exception as e:
        elapsed = time.time() - start
        print(f"Error ({elapsed:.2f}s): {e}")

# Cleanup
print("\n" + "="*70)
print("STOPPING SERVER")
print("="*70)

proc.terminate()
proc.wait(timeout=5)
