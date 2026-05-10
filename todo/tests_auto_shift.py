from django.test import TestCase
from django.utils import timezone
from django.core.management import call_command
from datetime import timedelta
from todo.models import Task, ActivityLog
from django.contrib.auth import get_user_model

User = get_user_model()

class AutoShiftTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='testuser', password='password')
        self.today = timezone.now().date()
        
    def test_quadrant2_escalation(self):
        """Test that Q2 (IN) tasks due within 2 days are moved to Q1 (IU)."""
        # Task in Q2 due tomorrow
        task = Task.objects.create(
            user=self.user,
            title='Urgent Task',
            quadrant='IN',
            due_date=self.today + timedelta(days=1)
        )
        
        call_command('auto_shift_tasks')
        
        task.refresh_from_db()
        self.assertEqual(task.quadrant, 'IU')
        self.assertEqual(task.deadline_shift_count, 1)
        
        # Verify log
        log = ActivityLog.objects.filter(task=task, action='move').last()
        self.assertIsNotNone(log)
        self.assertEqual(log.meta['from_quadrant'], 'IN')
        self.assertEqual(log.meta['to_quadrant'], 'IU')

    def test_quadrant2_no_escalation_far_deadline(self):
        """Test that Q2 (IN) tasks due later than 2 days are NOT moved."""
        # Task in Q2 due in 3 days
        task = Task.objects.create(
            user=self.user,
            title='Not So Urgent Task',
            quadrant='IN',
            due_date=self.today + timedelta(days=3)
        )
        
        call_command('auto_shift_tasks')
        
        task.refresh_from_db()
        self.assertEqual(task.quadrant, 'IN')

    def test_other_quadrants_not_affected(self):
        """Test that Q4 (NN) or Q3 (UI) tasks are NOT affected by this logic."""
        # Task in Q4 due tomorrow
        task_q4 = Task.objects.create(
            user=self.user,
            title='Q4 Task',
            quadrant='NN',
            due_date=self.today + timedelta(days=1)
        )
        
        call_command('auto_shift_tasks')
        
        task_q4.refresh_from_db()
        self.assertEqual(task_q4.quadrant, 'NN')

    def test_completed_tasks_ignored(self):
        """Test that completed tasks are not shifted."""
        task = Task.objects.create(
            user=self.user,
            title='Completed Task',
            quadrant='IN',
            due_date=self.today + timedelta(days=1),
            completed=True
        )
        
        call_command('auto_shift_tasks')
        
        task.refresh_from_db()
        self.assertEqual(task.quadrant, 'IN')
