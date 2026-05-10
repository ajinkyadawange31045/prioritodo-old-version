"""
Example Celery configuration for automatic reminder checking.
Copy this to prioritodo/celery.py and configure your broker.

To use:
1. Install: pip install celery redis django-celery-beat
2. Copy this file to prioritodo/celery.py
3. Update prioritodo/__init__.py (see below)
4. Run: celery -A prioritodo worker --loglevel=info
5. Run: celery -A prioritodo beat --loglevel=info
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set default Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')

app = Celery('prioritodo')

# Load task modules from all registered Django apps
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Periodic task schedule
app.conf.beat_schedule = {
    # Check reminders every 5 minutes
    'check-reminders-every-5-minutes': {
        'task': 'todo.tasks.check_reminders_task',
        'schedule': 300.0,  # 5 minutes in seconds
        # Alternative: crontab(minute='*/5')  # Every 5 minutes
    },
    
    # Auto-shift tasks daily at 2 AM
    'auto-shift-tasks-daily': {
        'task': 'todo.tasks.auto_shift_tasks',
        'schedule': crontab(hour=2, minute=0),  # Daily at 2 AM
    },
}

# Timezone
app.conf.timezone = 'UTC'

# Task routing (optional)
app.conf.task_routes = {
    'todo.tasks.check_reminders_task': {'queue': 'reminders'},
    'todo.tasks.auto_shift_tasks': {'queue': 'tasks'},
}

