#!/usr/bin/env python
"""
Local test script for cron-job.org endpoint
Tests the trigger-reminders endpoint without needing external cron service
"""

import os
import sys
import django
import requests

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
django.setup()

from django.conf import settings
from django.test import Client

def test_local_endpoint():
    """Test the endpoint locally using Django test client"""
    print("\n" + "="*70)
    print("TESTING CRON ENDPOINT LOCALLY")
    print("="*70)
    
    # Get secret key
    secret_key = getattr(settings, 'CRON_SECRET_KEY', None)
    if not secret_key:
        print("\n✗ CRON_SECRET_KEY not configured!")
        return False
    
    print(f"\n✓ Secret key configured: {secret_key[:20]}...")
    
    # Create test client
    client = Client()
    
    # Test 1: Status endpoint
    print("\n1. Testing /cron-status/ endpoint:")
    response = client.get('/cron-status/')
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    if response.status_code == 200:
        print("   ✓ PASS")
    else:
        print("   ✗ FAIL")
    
    # Test 2: Health endpoint
    print("\n2. Testing /cron-health/ endpoint:")
    response = client.get('/cron-health/')
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    if response.status_code == 200:
        print("   ✓ PASS")
    else:
        print("   ✗ FAIL")
    
    # Test 3: Invalid secret key
    print("\n3. Testing /trigger-reminders/ with INVALID key:")
    response = client.post('/trigger-reminders/invalid-key/')
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    if response.status_code == 401:
        print("   ✓ PASS (correctly rejected invalid key)")
    else:
        print(f"   ✗ FAIL (expected 401, got {response.status_code})")
    
    # Test 4: Valid secret key
    print(f"\n4. Testing /trigger-reminders/ with VALID key:")
    url = f'/trigger-reminders/{secret_key}/'
    print(f"   URL: {url}")
    response = client.post(url)
    print(f"   Status: {response.status_code}")
    try:
        data = response.json()
        print(f"   Response: {data}")
    except:
        print(f"   Response (text): {response.content}")
    
    if response.status_code == 200:
        print("   ✓ PASS")
        return True
    else:
        print(f"   ✗ FAIL (expected 200, got {response.status_code})")
        return False
    
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    try:
        success = test_local_endpoint()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
