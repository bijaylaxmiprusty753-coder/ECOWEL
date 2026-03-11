#!/usr/bin/env python3
"""Test sync endpoint with auth and timing"""
import time
import requests
from requests.auth import HTTPBasicAuth

print("\n" + "="*70)
print("TESTING GOOGLE FIT SYNC WITH TIMING (Authenticated)")
print("="*70)

# Create a session to handle cookies/login
session = requests.Session()

# First, try to login via the test endpoint or direct auth
print("\n1. Attempting to authenticate...")
login_url = 'http://127.0.0.1:5000/login'
sync_url = 'http://127.0.0.1:5000/fit/sync-today'

# Get login page to see if there's a CSRF token needed
login_data = {
    'email': 'test@test.com',
    'password': 'password123'
}

try:
    # Try direct login
    response = session.post(login_url, data=login_data, allow_redirects=True)
    print(f"Login attempt status: {response.status_code}")
    
    # Now try sync
    print("\n2. Making sync request...")
    start = time.time()
    sync_response = session.get(sync_url, timeout=120)
    elapsed = time.time() - start
    
    print(f"Sync response status: {sync_response.status_code}")
    print(f"Total sync time: {elapsed:.2f}s")
    print(f"\nResponse content (first 300 chars):")
    print(sync_response.text[:300])
    
except requests.exceptions.Timeout:
    print(f"REQUEST TIMEOUT after {time.time() - start:.2f}s")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

print("="*70)
