#!/usr/bin/env python3
"""Test sync endpoint with timing"""
import time
import requests

print("\n" + "="*70)
print("TESTING GOOGLE FIT SYNC WITH TIMING")
print("="*70)

start = time.time()
print("Sending sync request...")

try:
    response = requests.get('http://127.0.0.1:5000/fit/sync-today', timeout=120)
    elapsed = time.time() - start
    
    print(f"Response status: {response.status_code}")
    print(f"Total time: {elapsed:.2f}s")
    print(f"\nResponse content (first 500 chars):")
    print(response.text[:500])
    
except requests.exceptions.Timeout:
    print(f"REQUEST TIMEOUT after {time.time() - start:.2f}s")
except Exception as e:
    print(f"Error: {e}")

print("="*70)
