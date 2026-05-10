"""
Test script to create sample notifications for testing the notification system.
Run this script with: python manage.py shell < test_notifications.py
"""

from django.contrib.auth.models import User
from todo.models import Task, Notification, NotificationPreference
from todo.services import NotificationService
from django.utils import timezone

# Get the first user (or create one if needed)
try:
    user = User.objects.first()
    if not user:
        print("No users found. Please create a user first.")
        exit()
    
    print(f"Testing notifications for user: {user.username}")
    
    # Create notification preferences if they don't exist
    prefs, created = NotificationPreference.objects.get_or_create(user=user)
    if created:
        print(f"Created notification preferences for {user.username}")
    else:
        print(f"Using existing notification preferences for {user.username}")
    
    # Get a task for testing (or None)
    task = Task.objects.filter(user=user).first()
    
    # Test 1: Create a task_created notification
    print("\n1. Creating 'task_created' notification...")
    notif1 = NotificationService.create_notification(
        user=user,
        notification_type='task_created',
        title='New Task Created',
        message='A new task "Test Task" has been created.',
        task=task
    )
    if notif1:
        print(f"   ✓ Created notification: {notif1.id}")
    else:
        print("   ✗ Notification blocked by preferences")
    
    # Test 2: Create a priority_changed notification
    print("\n2. Creating 'priority_changed' notification...")
    notif2 = NotificationService.create_notification(
        user=user,
        notification_type='priority_changed',
        title='Priority Changed',
        message='Task priority changed from Medium to High.',
        task=task,
        old_priority='M',
        new_priority='H'
    )
    if notif2:
        print(f"   ✓ Created notification: {notif2.id}")
    else:
        print("   ✗ Notification blocked by preferences")
    
    # Test 3: Create a deadline_approaching notification
    print("\n3. Creating 'deadline_approaching' notification...")
    notif3 = NotificationService.create_notification(
        user=user,
        notification_type='deadline_approaching',
        title='Deadline Approaching',
        message='Task "Important Project" is due in 2 days.',
        task=task
    )
    if notif3:
        print(f"   ✓ Created notification: {notif3.id}")
    else:
        print("   ✗ Notification blocked by preferences")
    
    # Test 4: Create a task_recreated notification
    print("\n4. Creating 'task_recreated' notification...")
    notif4 = NotificationService.create_notification(
        user=user,
        notification_type='task_recreated',
        title='Task Recreated',
        message='Task "Weekly Review" has been recreated.',
        task=task
    )
    if notif4:
        print(f"   ✓ Created notification: {notif4.id}")
    else:
        print("   ✗ Notification blocked by preferences")
    
    # Test 5: Create a deadline_shifted notification
    print("\n5. Creating 'deadline_shifted' notification...")
    notif5 = NotificationService.create_notification(
        user=user,
        notification_type='deadline_shifted',
        title='Deadline Extended',
        message='Deadline for task "Project Report" has been extended to Dec 15, 2025.',
        task=task,
        old_deadline='2025-12-10',
        new_deadline='2025-12-15'
    )
    if notif5:
        print(f"   ✓ Created notification: {notif5.id}")
    else:
        print("   ✗ Notification blocked by preferences")
    
    # Get unread count
    unread_count = NotificationService.get_unread_count(user)
    print(f"\n✓ Total unread notifications: {unread_count}")
    
    # List all notifications
    print("\nAll notifications for user:")
    all_notifs = Notification.objects.filter(user=user).order_by('-created_at')[:10]
    for n in all_notifs:
        status = "✓ Read" if n.is_read else "● Unread"
        print(f"  {status} - {n.notification_type}: {n.title}")
    
    print("\n✓ Test completed successfully!")
    print("\nYou can now:")
    print("1. Open the app in your browser")
    print("2. Look for the notification bell icon in the sidebar")
    print("3. Click it to see the notifications")
    
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
