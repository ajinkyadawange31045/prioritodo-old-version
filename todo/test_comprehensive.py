from django.test import TestCase, Client
from django.contrib.auth.models import User
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from django.core.management import call_command
from django.utils import timezone
from datetime import date, time, timedelta
from io import StringIO
import tempfile
import os

from .models import Task, Tag, Subtask, Attachment, ActivityLog, Notification


class ReminderFunctionalityTest(TestCase):
    """Test reminder functionality and the get_reminder_display fix."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.task = Task.objects.create(
            user=self.user,
            title='Task with Reminder',
            quadrant='IU',
            due_date=date.today() + timedelta(days=1),
            due_time=time(14, 0),  # 2 PM
            reminder=30  # 30 minutes before
        )
    
    def test_reminder_choices_exist(self):
        """Test that REMINDER_CHOICES are properly defined."""
        from .models import Task
        self.assertTrue(hasattr(Task, 'REMINDER_CHOICES'))
        self.assertIn((30, '30 minutes before'), Task.REMINDER_CHOICES)
        self.assertIn((0, 'No reminder'), Task.REMINDER_CHOICES)
    
    def test_get_reminder_display_works(self):
        """Test that get_reminder_display() method works correctly."""
        self.assertEqual(self.task.get_reminder_display(), '30 minutes before')
        
        # Test with no reminder
        self.task.reminder = 0
        self.task.save()
        self.assertEqual(self.task.get_reminder_display(), 'No reminder')
        
        # Test with None reminder
        self.task.reminder = None
        self.task.save()
        self.assertIsNone(self.task.get_reminder_display())
    
    def test_check_reminders_command(self):
        """Test the check_reminders management command."""
        # Set up a task that should trigger a reminder
        # Set reminder time to 5 minutes ago (within the 1-hour window)
        reminder_time = timezone.now() - timedelta(minutes=5)
        due_time = reminder_time + timedelta(minutes=30)  # 30 minute reminder
        
        self.task.due_date = due_time.date()
        self.task.due_time = due_time.time()
        self.task.reminder = 30
        self.task.save()
        
        # Run the command
        out = StringIO()
        call_command('check_reminders', stdout=out)
        
        # Check that a notification was created
        self.assertTrue(Notification.objects.filter(
            user=self.user,
            task=self.task,
            notification_type='reminder'
        ).exists())
        
        # Check command output
        output = out.getvalue()
        self.assertIn('Created', output)
    
    def test_check_reminders_no_duplicate(self):
        """Test that duplicate reminders are not created."""
        # Create an initial notification
        Notification.objects.create(
            user=self.user,
            task=self.task,
            notification_type='reminder',
            title='Test Reminder',
            message='Test message'
        )
        
        # Run the command twice
        call_command('check_reminders')
        initial_count = Notification.objects.filter(
            user=self.user,
            task=self.task,
            notification_type='reminder'
        ).count()
        
        call_command('check_reminders')
        final_count = Notification.objects.filter(
            user=self.user,
            task=self.task,
            notification_type='reminder'
        ).count()
        
        self.assertEqual(initial_count, final_count)


class TaskRepeatFunctionalityTest(TestCase):
    """Test task repeat functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
    
    def test_daily_repeat(self):
        """Test daily repeat functionality."""
        original_task = Task.objects.create(
            user=self.user,
            title='Daily Task',
            quadrant='IU',
            due_date=date.today(),
            repeat='daily'
        )
        
        # Use the API endpoint to toggle completion (which handles repeat logic)
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)
        
        response = client.post(f'/api/tasks/{original_task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Check that a new task was created for tomorrow
        new_task = Task.objects.filter(
            user=self.user,
            title='Daily Task',
            completed=False,
            due_date=date.today() + timedelta(days=1)
        ).first()
        
        self.assertIsNotNone(new_task)
        self.assertEqual(new_task.repeat, 'daily')
    
    def test_weekly_repeat(self):
        """Test weekly repeat functionality."""
        original_task = Task.objects.create(
            user=self.user,
            title='Weekly Task',
            quadrant='IU',
            due_date=date.today(),
            repeat='weekly'
        )
        
        # Use the API endpoint to toggle completion
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)
        
        response = client.post(f'/api/tasks/{original_task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Check that a new task was created for next week
        new_task = Task.objects.filter(
            user=self.user,
            title='Weekly Task',
            completed=False,
            due_date=date.today() + timedelta(weeks=1)
        ).first()
        
        self.assertIsNotNone(new_task)
        self.assertEqual(new_task.repeat, 'weekly')
    
    def test_repeat_with_subtasks(self):
        """Test that subtasks are copied to repeated tasks."""
        original_task = Task.objects.create(
            user=self.user,
            title='Task with Subtasks',
            quadrant='IU',
            due_date=date.today(),
            repeat='daily'
        )
        
        # Add subtasks
        Subtask.objects.create(task=original_task, title='Subtask 1', order=0)
        Subtask.objects.create(task=original_task, title='Subtask 2', order=1)
        
        # Use the API endpoint to toggle completion
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)
        
        response = client.post(f'/api/tasks/{original_task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Check that new task has subtasks
        new_task = Task.objects.filter(
            user=self.user,
            title='Task with Subtasks',
            completed=False
        ).first()
        
        self.assertIsNotNone(new_task)
        self.assertEqual(new_task.subtasks.count(), 2)
        # Check that subtasks are reset to incomplete
        self.assertFalse(new_task.subtasks.first().completed)
    
    def test_repeat_with_tags(self):
        """Test that tags are copied to repeated tasks."""
        tag = Tag.objects.create(user=self.user, name='Work', color='#FF6B6B')
        
        original_task = Task.objects.create(
            user=self.user,
            title='Tagged Task',
            quadrant='IU',
            due_date=date.today(),
            repeat='daily'
        )
        original_task.tags.add(tag)
        
        # Use the API endpoint to toggle completion
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)
        
        response = client.post(f'/api/tasks/{original_task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Check that new task has the same tag
        new_task = Task.objects.filter(
            user=self.user,
            title='Tagged Task',
            completed=False
        ).first()
        
        self.assertIsNotNone(new_task)
        self.assertIn(tag, new_task.tags.all())


class TaskCompletionAndArchiveTest(TestCase):
    """Test task completion and archiving behavior."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.task = Task.objects.create(
            user=self.user,
            title='Test Task',
            quadrant='IU'
        )
    
    def test_task_completion_archives(self):
        """Test that completing a task archives it."""
        self.assertFalse(self.task.completed)
        self.assertFalse(self.task.archived)
        
        # Use the API endpoint to toggle completion
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)
        
        response = client.post(f'/api/tasks/{self.task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Refresh from database
        self.task.refresh_from_db()
        
        self.assertTrue(self.task.completed)
        self.assertTrue(self.task.archived)
    
    def test_task_uncompletion_unarchives(self):
        """Test that uncompleting a task unarchives it."""
        # First complete and archive using API
        from rest_framework.test import APIClient
        client = APIClient()
        client.force_authenticate(user=self.user)
        
        # Complete the task
        response = client.post(f'/api/tasks/{self.task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Verify it's completed and archived
        self.task.refresh_from_db()
        self.assertTrue(self.task.completed)
        self.assertTrue(self.task.archived)
        
        # Now uncomplete using API again
        response = client.post(f'/api/tasks/{self.task.id}/toggle_complete/')
        self.assertEqual(response.status_code, 200)
        
        # Verify it's uncompleted and unarchived
        self.task.refresh_from_db()
        self.assertFalse(self.task.completed)
        self.assertFalse(self.task.archived)


class AttachmentFunctionalityTest(TestCase):
    """Test attachment functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.task = Task.objects.create(
            user=self.user,
            title='Task with Attachment',
            quadrant='IU'
        )
    
    def test_create_attachment(self):
        """Test creating an attachment."""
        # Create a temporary file
        with tempfile.NamedTemporaryFile(suffix='.txt') as tmp:
            tmp.write(b'Test content')
            tmp.seek(0)
            
            attachment = Attachment.objects.create(
                task=self.task,
                name='test.txt',
                file=tmp.name
            )
            
            self.assertEqual(attachment.name, 'test.txt')
            self.assertEqual(attachment.task, self.task)
    
    def test_attachment_file_url(self):
        """Test that attachment serializer returns file_url."""
        from .serializers import AttachmentSerializer
        attachment = Attachment.objects.create(
            task=self.task,
            name='test.txt',
            file='attachments/test.txt'
        )
        
        # Test serializer with mock request
        from unittest.mock import Mock
        request = Mock()
        request.build_absolute_uri = Mock(return_value='http://example.com/media/attachments/test.txt')
        
        serializer = AttachmentSerializer(attachment, context={'request': request})
        self.assertIn('file_url', serializer.data)
        self.assertEqual(serializer.data['file_url'], 'http://example.com/media/attachments/test.txt')


class SubtaskFunctionalityTest(TestCase):
    """Test subtask functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.task = Task.objects.create(
            user=self.user,
            title='Task with Subtasks',
            quadrant='IU'
        )
    
    def test_create_multiple_subtasks(self):
        """Test creating multiple subtasks."""
        subtasks_data = [
            {'title': 'Subtask 1', 'order': 0},
            {'title': 'Subtask 2', 'order': 1},
            {'title': 'Subtask 3', 'order': 2},
        ]
        
        for data in subtasks_data:
            Subtask.objects.create(task=self.task, **data)
        
        self.assertEqual(self.task.subtasks.count(), 3)
        
        # Test ordering
        subtasks = self.task.subtasks.all()
        self.assertEqual(subtasks[0].title, 'Subtask 1')
        self.assertEqual(subtasks[1].title, 'Subtask 2')
        self.assertEqual(subtasks[2].title, 'Subtask 3')
    
    def test_subtask_completion(self):
        """Test subtask completion."""
        subtask = Subtask.objects.create(
            task=self.task,
            title='Test Subtask',
            order=0
        )
        
        self.assertFalse(subtask.completed)
        
        # Mark as complete
        subtask.completed = True
        subtask.save()
        
        self.assertTrue(subtask.completed)


class NotificationFunctionalityTest(TestCase):
    """Test notification functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.task = Task.objects.create(
            user=self.user,
            title='Test Task',
            quadrant='IU'
        )
    
    def test_create_notification(self):
        """Test creating a notification."""
        notification = Notification.objects.create(
            user=self.user,
            task=self.task,
            notification_type='reminder',
            title='Test Notification',
            message='Test message'
        )
        
        self.assertEqual(notification.user, self.user)
        self.assertEqual(notification.task, self.task)
        self.assertEqual(notification.notification_type, 'reminder')
        self.assertFalse(notification.is_read)
    
    def test_mark_notification_read(self):
        """Test marking a notification as read."""
        notification = Notification.objects.create(
            user=self.user,
            task=self.task,
            notification_type='reminder',
            title='Test Notification',
            message='Test message'
        )
        
        self.assertFalse(notification.is_read)
        
        notification.is_read = True
        notification.save()
        
        self.assertTrue(notification.is_read)


class APITestCaseComprehensive(APITestCase):
    """Comprehensive API tests."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.tag = Tag.objects.create(user=self.user, name='Work', color='#FF6B6B')
    
    def test_task_with_subtasks_api(self):
        """Test creating a task with subtasks via API."""
        data = {
            'title': 'Task with Subtasks',
            'quadrant': 'IU',
            'subtasks_data': [
                {'title': 'Subtask 1', 'completed': False},
                {'title': 'Subtask 2', 'completed': False}
            ]
        }
        
        response = self.client.post('/api/tasks/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        task = Task.objects.get(id=response.data['id'])
        self.assertEqual(task.subtasks.count(), 2)
    
    def test_task_toggle_complete_api(self):
        """Test the toggle_complete API endpoint."""
        task = Task.objects.create(
            user=self.user,
            title='Test Task',
            quadrant='IU',
            repeat='daily',
            due_date=date.today()  # Need due_date for repeat to work
        )
        
        # Toggle to complete
        response = self.client.post(f'/api/tasks/{task.id}/toggle_complete/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['completed'])
        
        # Check that task is archived
        task.refresh_from_db()
        self.assertTrue(task.archived)
        
        # Check that a new task was created for tomorrow
        new_task = Task.objects.filter(
            user=self.user,
            title='Test Task',
            completed=False,
            due_date=date.today() + timedelta(days=1)
        ).first()
        
        self.assertIsNotNone(new_task)
    
    def test_task_with_attachments_api(self):
        """Test uploading attachments via API."""
        task = Task.objects.create(
            user=self.user,
            title='Task with Attachments',
            quadrant='IU'
        )
        
        # Create test content
        test_content = b'Test content'
        
        # Use SimpleUploadedFile instead of temporary file
        from django.core.files.uploadedfile import SimpleUploadedFile
        
        uploaded_file = SimpleUploadedFile(
            "test.txt",
            test_content,
            content_type="text/plain"
        )
        
        response = self.client.post('/api/attachments/', {
            'task': str(task.id),
            'file': uploaded_file,
            'name': 'test.txt'
        }, format='multipart')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Attachment.objects.filter(task=task).exists())
    
    def test_notification_api(self):
        """Test notification API endpoints."""
        # Create a notification
        Notification.objects.create(
            user=self.user,
            notification_type='reminder',
            title='Test Notification',
            message='Test message'
        )
        
        # List notifications
        response = self.client.get('/api/notifications/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        
        # Mark as read
        notification = Notification.objects.first()
        response = self.client.post(f'/api/notifications/{notification.id}/mark_read/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        notification.refresh_from_db()
        self.assertTrue(notification.is_read)
        
        # Mark all as read
        Notification.objects.create(
            user=self.user,
            notification_type='reminder',
            title='Another Notification',
            message='Another message'
        )
        
        response = self.client.post('/api/notifications/mark_all_read/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        # Check all are read
        unread_count = Notification.objects.filter(user=self.user, is_read=False).count()
        self.assertEqual(unread_count, 0)


class ViewsTestCase(TestCase):
    """Test view functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='testpass')
        self.client = Client()
        self.client.login(username='testuser', password='testpass')
    
    def test_index_view_excludes_completed(self):
        """Test that index view excludes completed tasks."""
        # Create tasks
        Task.objects.create(user=self.user, title='Active Task', quadrant='IU')
        Task.objects.create(user=self.user, title='Completed Task', quadrant='IU', completed=True, archived=True)
        
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        
        # Check context
        tasks_by_quadrant = response.context['tasks_by_quadrant']
        self.assertEqual(len(tasks_by_quadrant['IU']), 1)
        self.assertEqual(tasks_by_quadrant['IU'][0].title, 'Active Task')
    
    def test_completed_tasks_view(self):
        """Test completed tasks view."""
        # Create completed tasks
        Task.objects.create(
            user=self.user,
            title='Completed Today',
            quadrant='IU',
            completed=True,
            completed_at=timezone.now()
        )
        Task.objects.create(
            user=self.user,
            title='Completed Yesterday',
            quadrant='IN',
            completed=True,
            completed_at=timezone.now() - timedelta(days=1)
        )
        
        response = self.client.get('/completed/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'todo/completed_tasks.html')
    
    def test_deadline_wise_view(self):
        """Test deadline-wise view."""
        # Create tasks with different deadlines
        Task.objects.create(
            user=self.user,
            title='Overdue Task',
            quadrant='IU',
            due_date=date.today() - timedelta(days=1)
        )
        Task.objects.create(
            user=self.user,
            title='Due Tomorrow',
            quadrant='IN',
            due_date=date.today() + timedelta(days=1)
        )
        
        response = self.client.get('/deadline-wise/')
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'todo/deadline_wise.html')
