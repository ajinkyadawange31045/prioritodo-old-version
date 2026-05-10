"""
Notification service for centralized notification management.
"""
from django.utils import timezone
from datetime import timedelta
from .models import Notification, NotificationPreference


class NotificationService:
    """Centralized service for creating and managing notifications."""
    
    @staticmethod
    def create_notification(user, notification_type, title, message, task=None, **metadata):
        """
        Create a notification for a user.
        
        Args:
            user: User object
            notification_type: Type of notification (from Notification.TYPE_CHOICES)
            title: Notification title
            message: Notification message
            task: Optional Task object
            **metadata: Additional metadata to store with notification
            
        Returns:
            Notification object if created, None if blocked by preferences
        """
        # Get or create user preferences
        preferences, _ = NotificationPreference.objects.get_or_create(user=user)
        
        # Check if notification type is enabled
        if not preferences.is_notification_enabled(notification_type):
            return None
        
        # Check Do Not Disturb mode
        if preferences.is_dnd_active():
            # Store for later or skip based on notification type
            # For now, we'll skip non-critical notifications during DND
            critical_types = ['reminder', 'deadline_approaching']
            if notification_type not in critical_types:
                return None
        
        # Check for duplicate notifications (within last 5 minutes)
        recent_duplicate = Notification.objects.filter(
            user=user,
            task=task,
            notification_type=notification_type,
            created_at__gte=timezone.now() - timedelta(minutes=5)
        ).exists()
        
        if recent_duplicate:
            return None
        
        # Create notification
        notification = Notification.objects.create(
            user=user,
            task=task,
            notification_type=notification_type,
            title=title,
            message=message,
            metadata=metadata
        )
        
        # Send email if enabled
        if preferences.email_notifications:
            NotificationService._send_email_notification(user, notification)
        
        return notification
    
    @staticmethod
    def _send_email_notification(user, notification):
        """
        Send email notification to user.
        This is a placeholder for email functionality.
        """
        # TODO: Implement email sending
        # from django.core.mail import send_mail
        # send_mail(
        #     subject=notification.title,
        #     message=notification.message,
        #     from_email='noreply@prioritodo.com',
        #     recipient_list=[user.email],
        #     fail_silently=True,
        # )
        pass
    
    @staticmethod
    def mark_as_read(notification_ids, user):
        """Mark multiple notifications as read."""
        Notification.objects.filter(
            id__in=notification_ids,
            user=user
        ).update(is_read=True)
    
    @staticmethod
    def mark_all_as_read(user):
        """Mark all notifications as read for a user."""
        Notification.objects.filter(
            user=user,
            is_read=False
        ).update(is_read=True)
    
    @staticmethod
    def snooze_notification(notification_id, user, snooze_until):
        """Snooze a notification until a specific time."""
        try:
            notification = Notification.objects.get(id=notification_id, user=user)
            notification.snoozed_until = snooze_until
            notification.is_read = True  # Mark as read when snoozed
            notification.save()
            return notification
        except Notification.DoesNotExist:
            return None
    
    @staticmethod
    def get_unread_count(user):
        """Get count of unread notifications for a user."""
        return Notification.objects.filter(
            user=user,
            is_read=False,
            snoozed_until__isnull=True
        ).count()
    
    @staticmethod
    def get_active_notifications(user, limit=10):
        """
        Get active (unread or snoozed) notifications for a user.
        Includes snoozed notifications that are due.
        """
        now = timezone.now()
        return Notification.objects.filter(
            user=user
        ).filter(
            models.Q(is_read=False) | 
            models.Q(snoozed_until__lte=now)
        ).order_by('-created_at')[:limit]
    
    @staticmethod
    def bulk_create_notifications(notifications_data):
        """
        Bulk create notifications.
        
        Args:
            notifications_data: List of dicts with notification data
        """
        notifications = []
        for data in notifications_data:
            user = data.get('user')
            notification_type = data.get('notification_type')
            
            # Get preferences
            preferences, _ = NotificationPreference.objects.get_or_create(user=user)
            
            # Check if enabled
            if not preferences.is_notification_enabled(notification_type):
                continue
            
            # Check DND
            if preferences.is_dnd_active():
                critical_types = ['reminder', 'deadline_approaching']
                if notification_type not in critical_types:
                    continue
            
            notifications.append(Notification(
                user=user,
                task=data.get('task'),
                notification_type=notification_type,
                title=data.get('title'),
                message=data.get('message'),
                metadata=data.get('metadata', {})
            ))
        
        if notifications:
            Notification.objects.bulk_create(notifications)
        
        return len(notifications)


# Import models at the end to avoid circular imports
from django.db import models
