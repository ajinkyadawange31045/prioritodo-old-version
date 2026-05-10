#!/usr/bin/env python
"""
Utility script for managing cron-job.org integration
Helps with secret key generation, validation, and configuration
"""

import os
import secrets
import sys
import django
from pathlib import Path


def setup_django():
    """Set up Django environment"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
    BASE_DIR = Path(__file__).resolve().parent
    sys.path.insert(0, str(BASE_DIR))
    django.setup()


def generate_secret_key(length=32):
    """
    Generate a cryptographically secure secret key
    
    Args:
        length: Length of the key (default 32 characters)
    
    Returns:
        A secure random string
    """
    return secrets.token_urlsafe(length)


def validate_secret_key(key):
    """
    Validate that a secret key is reasonable
    
    Args:
        key: The secret key to validate
    
    Returns:
        Tuple of (is_valid, message)
    """
    errors = []
    
    if not key:
        errors.append("Secret key is empty")
    
    if len(key) < 20:
        errors.append(f"Secret key is too short ({len(key)} chars). Minimum 20 recommended.")
    
    if key == 'your-unique-secret-key-change-this':
        errors.append("You're using the default placeholder key! Please generate a unique key.")
    
    if ' ' in key:
        errors.append("Secret key contains spaces, which is invalid")
    
    if not errors:
        return True, f"✓ Secret key is valid ({len(key)} characters, safe characters)"
    
    return False, f"✗ Validation failed:\n" + "\n".join([f"  • {e}" for e in errors])


def display_setup_instructions(secret_key):
    """Display formatted setup instructions"""
    print("\n" + "="*70)
    print("CRON-JOB.ORG SETUP INSTRUCTIONS")
    print("="*70)
    
    print("\n📋 STEP 1: Update Django Settings")
    print("-" * 70)
    print(f"Edit: prioritodo/settings.py")
    print(f"\nFind this line:")
    print(f"  CRON_SECRET_KEY = 'your-unique-secret-key-change-this'")
    print(f"\nReplace with:")
    print(f"  CRON_SECRET_KEY = '{secret_key}'")
    
    print("\n🌐 STEP 2: Test Endpoint")
    print("-" * 70)
    print(f"Run this command to verify setup:")
    print(f"  curl https://prioritodo.pythonanywhere.com/cron-status/")
    
    print("\n⚙️  STEP 3: Create Cron Job on cron-job.org")
    print("-" * 70)
    print(f"Go to: https://cron-job.org/")
    print(f"Create new cronjob with these settings:")
    print(f"\n  Title:            Prioritodo Reminders")
    print(f"  URL:              https://prioritodo.pythonanywhere.com/trigger-reminders/{secret_key}/")
    print(f"  Request Method:   POST")
    print(f"  Schedule:         Every 5 minutes")
    print(f"  Enabled:          YES ✓")
    
    print("\n🧪 STEP 4: Test")
    print("-" * 70)
    print(f"After setup, run in cron-job.org: Click 'Run Now'")
    print(f"Or manually test:")
    print(f"  curl -X POST https://prioritodo.pythonanywhere.com/trigger-reminders/{secret_key}/")
    
    print("\n🔐 STEP 5: Security")
    print("-" * 70)
    print(f"Add to .gitignore:")
    print(f"  echo 'CRON_SECRET_KEY*' >> .gitignore")
    print(f"\nDon't share this key! Keep it secret.")
    
    print("\n" + "="*70 + "\n")


def show_menu():
    """Display interactive menu"""
    print("\n" + "="*70)
    print("CRON-JOB.ORG CONFIGURATION UTILITY")
    print("="*70)
    print("\nOptions:")
    print("  1. Generate a new secret key")
    print("  2. Validate an existing secret key")
    print("  3. Show setup instructions")
    print("  4. Check current configuration")
    print("  5. Exit")
    print()


def check_current_config():
    """Check current cron configuration"""
    setup_django()
    from django.conf import settings
    
    print("\n" + "="*70)
    print("CURRENT CONFIGURATION")
    print("="*70)
    
    current_key = getattr(settings, 'CRON_SECRET_KEY', None)
    
    if not current_key:
        print("\n❌ CRON_SECRET_KEY not set in settings!")
        return
    
    is_valid, message = validate_secret_key(current_key)
    
    print(f"\n{message}")
    print(f"Key: {current_key[:20]}...{current_key[-10:]}")
    
    # Test endpoint
    print("\n🧪 Testing endpoint:")
    try:
        from django.test import Client
        client = Client()
        response = client.get('/cron-status/')
        print(f"  Status endpoint: {response.status_code} {'✓' if response.status_code == 200 else '✗'}")
    except Exception as e:
        print(f"  Could not test endpoint: {e}")
    
    print("\n" + "="*70 + "\n")


def main():
    """Main interactive menu"""
    while True:
        show_menu()
        choice = input("Select option (1-5): ").strip()
        
        if choice == "1":
            print("\n🔐 Generating new secret key...")
            new_key = generate_secret_key()
            is_valid, message = validate_secret_key(new_key)
            print(f"\n{message}")
            print(f"\nYour secret key:\n  {new_key}")
            display_setup_instructions(new_key)
        
        elif choice == "2":
            print()
            key_to_validate = input("Enter secret key to validate: ").strip()
            is_valid, message = validate_secret_key(key_to_validate)
            print(f"\n{message}\n")
        
        elif choice == "3":
            print("\n🔐 Generating example secret key...")
            example_key = generate_secret_key()
            display_setup_instructions(example_key)
        
        elif choice == "4":
            check_current_config()
        
        elif choice == "5":
            print("Goodbye! 👋\n")
            break
        
        else:
            print("❌ Invalid option. Please select 1-5.\n")


if __name__ == "__main__":
    # Check if running with arguments
    if len(sys.argv) > 1:
        command = sys.argv[1]
        
        if command == "generate":
            key = generate_secret_key()
            print(f"Generated secret key: {key}")
        
        elif command == "validate":
            if len(sys.argv) < 3:
                print("Usage: python cron_setup.py validate <key>")
                sys.exit(1)
            is_valid, message = validate_secret_key(sys.argv[2])
            print(message)
        
        elif command == "setup":
            key = generate_secret_key()
            display_setup_instructions(key)
        
        elif command == "check":
            check_current_config()
        
        else:
            print("Unknown command. Available commands:")
            print("  python cron_setup.py generate   - Generate a new secret key")
            print("  python cron_setup.py validate <key> - Validate a key")
            print("  python cron_setup.py setup      - Show setup instructions")
            print("  python cron_setup.py check      - Check current config")
            sys.exit(1)
    
    else:
        # Interactive mode
        main()
