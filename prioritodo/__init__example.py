"""
Example __init__.py for Celery integration.
Copy the content to prioritodo/__init__.py
"""
# This will make sure the app is always imported when
# Django starts so that shared_task will use this app.
from .celery import app as celery_app

__all__ = ('celery_app',)

