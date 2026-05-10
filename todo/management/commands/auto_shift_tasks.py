from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from todo.models import Task, ActivityLog


class Command(BaseCommand):
    help = 'Automatically shift tasks between quadrants based on deadline'

    def handle(self, *args, **options):
        # Get escalation days from settings or default to 2
        try:
            from django.conf import settings
            escalation_days = getattr(settings, 'QUADRANT_ESCALATION_DAYS', 2)
        except ImportError:
            escalation_days = 2
            
        today = timezone.now().date()
        deadline_threshold = today + timedelta(days=escalation_days)
        
        # Find tasks that should be moved to URGENT quadrant
        # Rule: Q2 (Important & Not Urgent) tasks due within threshold days move to Q1 (Important & Urgent)
        tasks_to_shift = Task.objects.filter(
            completed=False,
            archived=False,
            due_date__isnull=False,
            due_date__lte=deadline_threshold,
            due_date__gte=today,
            quadrant='IN'  # Only targeted escalation from Q2
        )
        
        shifted_count = 0
        for task in tasks_to_shift:
            old_quadrant = task.quadrant
            task.quadrant = 'IU'
            task.deadline_shift_count += 1
            task.save(update_fields=['quadrant', 'deadline_shift_count'])
            
            # Log the activity
            ActivityLog.objects.create(
                user=task.user,
                action='move',
                task=task,
                meta={
                    'from_quadrant': old_quadrant,
                    'to_quadrant': 'IU',
                    'reason': f'Auto-escalated: Quadrant 2 task deadline within {escalation_days} days',
                    'shift_count': task.deadline_shift_count,
                    'days_until_deadline': (task.due_date - today).days
                }
            )
            shifted_count += 1
        
        # Mark completed tasks with completion time
        completed_tasks = Task.objects.filter(
            completed=True,
            completed_at__isnull=True
        )
        
        for task in completed_tasks:
            task.completed_at = timezone.now()
            task.save(update_fields=['completed_at'])
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Successfully shifted {shifted_count} tasks and marked {completed_tasks.count()} completed tasks'
            )
        )
