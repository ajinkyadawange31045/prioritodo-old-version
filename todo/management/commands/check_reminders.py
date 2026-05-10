from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from todo.models import Task, Notification


class Command(BaseCommand):
    help = 'Check for tasks with reminders and create notifications'

    def handle(self, *args, **options):
        now = timezone.now()
        
        # Find tasks with reminders that are due soon
        tasks_with_reminders = Task.objects.filter(
            completed=False,
            archived=False,
            reminder__isnull=False,
            due_date__isnull=False
        )
        
        notification_count = 0
        
        self.stdout.write(f'Checking {tasks_with_reminders.count()} tasks with reminders...')
        
        for task in tasks_with_reminders:
            if not task.due_date:
                continue
            
            # Calculate when reminder should fire
            from datetime import datetime as dt
            due_time = task.due_time or dt.min.time()
            due_datetime = timezone.make_aware(
                dt.combine(task.due_date, due_time)
            )
            reminder_time = due_datetime - timedelta(minutes=task.reminder)
            
            # Check if reminder time is within the last 2 minutes (to avoid duplicate notifications)
            # This gives a 2-minute window for the scheduled task to catch the reminder
            time_diff = now - reminder_time
            if timedelta(minutes=0) <= time_diff <= timedelta(minutes=2):
                # Check if notification already exists for this task
                existing_notification = Notification.objects.filter(
                    user=task.user,
                    task=task,
                    notification_type='reminder',
                    created_at__gte=reminder_time - timedelta(minutes=5)
                ).exists()
                
                if not existing_notification:
                    # Create reminder notification
                    Notification.objects.create(
                        user=task.user,
                        task=task,
                        notification_type='reminder',
                        title=f'Reminder: {task.title}',
                        message=f'Task "{task.title}" is due in {task.reminder} minutes.'
                    )
                    notification_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'Created reminder for task: {task.title}')
                    )
        
        # Also check for tasks approaching deadline (within 2 days)
        two_days_from_now = now.date() + timedelta(days=2)
        approaching_tasks = Task.objects.filter(
            user__isnull=False,
            completed=False,
            archived=False,
            due_date__isnull=False,
            due_date__lte=two_days_from_now,
            due_date__gte=now.date()
        )
        
        for task in approaching_tasks:
            # Check if notification already exists
            existing_notification = Notification.objects.filter(
                user=task.user,
                task=task,
                notification_type='deadline_approaching',
                created_at__gte=now - timedelta(days=1)
            ).exists()
            
            if not existing_notification:
                days_until = (task.due_date - now.date()).days
                Notification.objects.create(
                    user=task.user,
                    task=task,
                    notification_type='deadline_approaching',
                    title=f'Deadline Approaching: {task.title}',
                    message=f'Task "{task.title}" is due in {days_until} day(s).'
                )
                notification_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created deadline notification for task: {task.title}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(f'Total notifications created: {notification_count}')
        )

