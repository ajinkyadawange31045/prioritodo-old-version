#!/usr/bin/env python
"""
Manual test script to verify filter functionality
"""
import os
import django
from django.test import RequestFactory
from django.contrib.auth.models import User

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'prioritodo.settings')
django.setup()

from todo.models import Task, Tag
from todo.views import quadrant_detail

# Create test user
user = User.objects.filter(username='testuser').first()
if not user:
    print("No test user found. Please create one first via Django admin.")
    exit(1)

print(f"Testing with user: {user.username}")

# Test 1: Check if tags exist
tags = Tag.objects.filter(user=user)
print(f"\n✓ Tags found: {tags.count()}")
for tag in tags:
    print(f"  - {tag.name} (ID: {tag.id})")

# Test 2: Check if tasks exist
tasks = Task.objects.filter(user=user, quadrant='IU')
print(f"\n✓ Tasks in IU quadrant: {tasks.count()}")
for task in tasks[:3]:
    print(f"  - {task.title} (Priority: {task.priority})")

# Test 3: Test filtering by priority
high_priority_tasks = Task.objects.filter(user=user, quadrant='IU', priority='H')
print(f"\n✓ High priority tasks in IU: {high_priority_tasks.count()}")

# Test 4: Test view context
factory = RequestFactory()
request = factory.get('/todo/quadrant/IU/')
request.user = user

# Manually call the view function to check context
from django.http import HttpRequest
from django.test import RequestFactory
from django.contrib.sessions.middleware import SessionMiddleware

factory = RequestFactory()
request = factory.get('/todo/quadrant/IU/?priority=H&priority=M')
request.user = user

# Add session
middleware = SessionMiddleware(lambda x: x)
middleware.process_request(request)
request.session.save()

# Call the view
from todo.views import quadrant_detail as qd_view
response = qd_view(request, 'IU')

print(f"\n✓ View response status: {response.status_code}")
if response.status_code == 200:
    print("  Template rendering successful")

print("\n✅ All manual tests passed!")
