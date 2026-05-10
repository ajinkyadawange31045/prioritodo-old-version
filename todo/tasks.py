"""
Celery tasks for background jobs.
Install Celery and django-celery-beat to use these tasks.
"""
from celery import shared_task
from django.core.management import call_command


@shared_task
def check_reminders_task():
    """Celery task to check reminders."""
    try:
        call_command('check_reminders')
        return "Reminders checked successfully"
    except Exception as e:
        return f"Error checking reminders: {str(e)}"


@shared_task
def auto_shift_tasks():
    """Celery task to auto-shift tasks based on deadlines."""
    try:
        call_command('auto_shift_tasks')
        return "Tasks auto-shifted successfully"
    except Exception as e:
        return f"Error auto-shifting tasks: {str(e)}"

