#!/usr/bin/env python
"""
Debug script to verify CRON_SECRET_KEY configuration
Run this to diagnose why authorization is failing
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
django.setup()

from django.conf import settings

def main():
    print("\n" + "="*70)
    print("CRON-JOB.ORG SECRET KEY CONFIGURATION DEBUG")
    print("="*70)
    
    # Check environment variable
    print("\n1. ENVIRONMENT VARIABLE:")
    env_key = os.getenv('CRON_SECRET_KEY')
    if env_key:
        print(f"   ✓ CRON_SECRET_KEY is set in environment")
        print(f"   Value: {env_key[:20]}...{env_key[-10:]}")
        print(f"   Length: {len(env_key)} characters")
    else:
        print(f"   ✗ CRON_SECRET_KEY is NOT set in environment")
    
    # Check Django settings
    print("\n2. DJANGO SETTINGS:")
    django_key = getattr(settings, 'CRON_SECRET_KEY', None)
    if django_key:
        print(f"   ✓ CRON_SECRET_KEY is set in Django settings")
        print(f"   Value: {django_key[:20]}...{django_key[-10:]}")
        print(f"   Length: {len(django_key)} characters")
    else:
        print(f"   ✗ CRON_SECRET_KEY is NOT set in Django settings")
    
    # Compare
    print("\n3. VALIDATION:")
    if env_key and django_key:
        if env_key == django_key:
            print(f"   ✓ Environment variable matches Django settings")
        else:
            print(f"   ✗ Mismatch! Environment and Django settings differ")
            print(f"      Env:     {env_key[:20]}...")
            print(f"      Django:  {django_key[:20]}...")
    
    # Test URL format
    print("\n4. EXPECTED cron-job.org URL:")
    if django_key:
        url = f"https://prioritodo.pythonanywhere.com/trigger-reminders/{django_key}/"
        print(f"   {url}")
    else:
        print(f"   ✗ Cannot generate URL - secret key not configured")
    
    # Usage instructions
    print("\n5. HOW TO SET CRON_SECRET_KEY:")
    print("\n   ON PYTHONANYWHERE:")
    print("   1. Go to Web app settings")
    print("   2. Scroll to 'Environment variables'")
    print("   3. Add: CRON_SECRET_KEY = your-secret-key-here")
    print("   4. Click 'Add'")
    print("   5. Reload your web app")
    print("\n   ALTERNATIVE (hardcode in settings.py):")
    print("   Edit prioritodo/settings.py and uncomment:")
    print("   CRON_SECRET_KEY = '8FAaToKSDx8bHAveQSY7RykZo6ot6brSSofNTWtthgQ'")
    
    # Test endpoint
    print("\n6. TESTING ENDPOINT:")
    if django_key:
        print(f"\n   Run this command to test:")
        url = f"https://prioritodo.pythonanywhere.com/trigger-reminders/{django_key}/"
        print(f"   curl -X POST '{url}'")
        print(f"\n   Expected response: 200 OK with JSON")
    else:
        print(f"   ✗ Cannot test - secret key not configured")
    
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    main()
