import uuid
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta


class Tag(models.Model):
    """Filter/Tag model for categorizing tasks."""
    COLORS = [
        ('#FF6B6B', 'Red'),
        ('#4ECDC4', 'Teal'),
        ('#45B7D1', 'Blue'),
        ('#FFA07A', 'Salmon'),
        ('#98D8C8', 'Mint'),
        ('#F7DC6F', 'Yellow'),
        ('#BB8FCE', 'Purple'),
        ('#85C1E2', 'Sky Blue'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tags', null=True, blank=True)
    name = models.CharField(max_length=50)
    color = models.CharField(max_length=7, choices=COLORS, default='#4ECDC4')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        unique_together = ('user', 'name')

    def __str__(self):
        return self.name


class Task(models.Model):
    """Task model for Eisenhower Matrix."""
    QUADRANT_CHOICES = [
        ('IU', 'Important & Urgent'),
        ('IN', 'Important & Not Urgent'),
        ('UI', 'Urgent & Not Important'),
        ('NN', 'Not Important & Not Urgent'),
    ]
    
    REPEAT_CHOICES = [
        ('none', 'No Repeat'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('yearly', 'Yearly'),
        ('custom', 'Custom'),
    ]
    
    REMINDER_CHOICES = [
        (0, 'No reminder'),
        (5, '5 minutes before'),
        (10, '10 minutes before'),
        (15, '15 minutes before'),
        (30, '30 minutes before'),
        (45, '45 minutes before'),
        (60, '1 hour before'),
        (120, '2 hours before'),
        (180, '3 hours before'),
        (360, '6 hours before'),
        (720, '12 hours before'),
        (1440, '1 day before'),
        (2880, '2 days before'),
        (4320, '3 days before'),
        (10080, '1 week before'),
        (20160, '2 weeks before'),
    ]
    
    PRIORITY_CHOICES = [
        ('H', 'High'),
        ('M', 'Medium'),
        ('L', 'Low'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks', null=True, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, default='')
    quadrant = models.CharField(max_length=2, choices=QUADRANT_CHOICES)
    tags = models.ManyToManyField(Tag, related_name='tasks', blank=True)
    due_date = models.DateField(null=True, blank=True)
    due_time = models.TimeField(null=True, blank=True)
    repeat = models.CharField(max_length=10, choices=REPEAT_CHOICES, default='none')
    repeat_rule = models.JSONField(null=True, blank=True)
    reminder = models.IntegerField(null=True, blank=True, choices=REMINDER_CHOICES, help_text='Reminder time in minutes')
    completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived = models.BooleanField(default=False)
    pinned = models.BooleanField(default=False)
    deadline_shift_count = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    priority = models.CharField(
        max_length=1,
        choices=PRIORITY_CHOICES,
        default='M'
    )
    order = models.IntegerField(default=0, validators=[MinValueValidator(0)])

    class Meta:
        ordering = ['order', '-created_at']
        indexes = [
            models.Index(fields=['user', 'quadrant']),
            models.Index(fields=['user', 'completed']),
            models.Index(fields=['user', 'archived']),
        ]

    def clean(self):
        """Validate task constraints before saving."""
        # Check if the quadrant already has 20 active (non-completed) tasks (excluding current task if updating)
        quadrant_tasks = Task.objects.filter(
            user=self.user, 
            quadrant=self.quadrant,
            completed=False  # Only count active tasks
        )
        if self.pk:  # If updating existing task
            quadrant_tasks = quadrant_tasks.exclude(pk=self.pk)
        
        if quadrant_tasks.count() >= 20:
            raise ValidationError(
                f"Cannot add more than 20 active tasks to the {self.get_quadrant_display()} quadrant. "
                f"Current count: {quadrant_tasks.count()}"
            )

    def save(self, *args, **kwargs):
        """Override save to enforce validation."""
        # Auto-escalate logic: IN (Q2) to IU (Q1) if deadline is within 2 days
        if self.quadrant == 'IN' and self.due_date and not self.completed:
            today = timezone.now().date()
            escalation_threshold = today + timedelta(days=2)
            if self.due_date <= escalation_threshold:
                self.quadrant = 'IU'
                self.deadline_shift_count += 1
                # We don't want to create a recursive loop or multiple logs in one save
                # but this is a simple direct field update before super().save()

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Subtask(models.Model):
    """Subtasks for breaking down tasks."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='subtasks')
    title = models.CharField(max_length=255)
    completed = models.BooleanField(default=False)
    order = models.IntegerField(default=0, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at']

    def __str__(self):
        return self.title


class Attachment(models.Model):
    """File attachments for tasks."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='attachments/%Y/%m/%d/')
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class ActivityLog(models.Model):
    """Activity log for tracking changes."""
    ACTION_CHOICES = [
        ('create', 'Created'),
        ('update', 'Updated'),
        ('delete', 'Deleted'),
        ('complete', 'Completed'),
        ('uncomplete', 'Uncompleted'),
        ('move', 'Moved'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='activity_logs', null=True, blank=True)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='activity_logs', null=True, blank=True)
    meta = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.action} - {self.task}'


class Notification(models.Model):
    """In-app notifications for users."""
    TYPE_CHOICES = [
        ('task_created', 'Task Created'),
        ('reminder', 'Reminder'),
        ('auto_shifted', 'Auto Shifted'),
        ('repeat_regenerated', 'Repeat Regenerated'),
        ('deadline_approaching', 'Deadline Approaching'),
        ('task_recreated', 'Task Recreated'),
        ('priority_changed', 'Priority Changed'),
        ('tag_added', 'Tag Added'),
        ('deadline_shifted', 'Deadline Shifted'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='notifications', null=True, blank=True)
    notification_type = models.CharField(max_length=25, choices=TYPE_CHOICES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False)
    snoozed_until = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['user', 'notification_type']),
            models.Index(fields=['user', 'is_read', 'created_at']),
        ]

    def __str__(self):
        return f'{self.notification_type} - {self.user.username}'


class NotificationPreference(models.Model):
    """User preferences for notifications."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences')
    
    # General notification toggles
    email_notifications = models.BooleanField(default=False)
    browser_notifications = models.BooleanField(default=True)
    sound_enabled = models.BooleanField(default=True)
    
    # Do Not Disturb mode
    do_not_disturb = models.BooleanField(default=False)
    dnd_start_time = models.TimeField(default='22:00:00', help_text='Do Not Disturb start time (24-hour format)')
    dnd_end_time = models.TimeField(default='07:00:00', help_text='Do Not Disturb end time (24-hour format)')
    
    # Type-specific preferences (JSON field for flexibility)
    # Example: {'task_created': True, 'reminder': True, 'deadline_approaching': False}
    type_preferences = models.JSONField(
        default=dict,
        blank=True,
        help_text='Notification type-specific preferences'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Notification Preference'
        verbose_name_plural = 'Notification Preferences'
    
    def __str__(self):
        return f'Notification Preferences for {self.user.username}'
    
    def is_notification_enabled(self, notification_type):
        """Check if a specific notification type is enabled."""
        # If type_preferences is empty, all notifications are enabled by default
        if not self.type_preferences:
            return True
        return self.type_preferences.get(notification_type, True)
    
    def is_dnd_active(self):
        """Check if Do Not Disturb mode is currently active."""
        if not self.do_not_disturb:
            return False
        
        from django.utils import timezone
        now = timezone.localtime(timezone.now()).time()
        
        # Handle cases where DND spans midnight
        if self.dnd_start_time < self.dnd_end_time:
            return self.dnd_start_time <= now < self.dnd_end_time
        else:
            return now >= self.dnd_start_time or now < self.dnd_end_time


class MeetingTag(models.Model):
    """Tags for organizing and filtering meeting notes."""
    CATEGORY_CHOICES = [
        ('meeting', 'Meeting'),
        ('project', 'Project'),
        ('team', 'Team'),
        ('client', 'Client'),
        ('strategy', 'Strategy'),
        ('action_item', 'Action Item'),
        ('decision', 'Decision'),
        ('follow_up', 'Follow-up'),
        ('other', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meeting_tags')
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    color = models.CharField(max_length=7, choices=Tag.COLORS, default='#4ECDC4')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['name']
        unique_together = ('user', 'name')
        verbose_name = 'Meeting Tag'
        verbose_name_plural = 'Meeting Tags'
        indexes = [
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} ({self.get_category_display()})"


class MeetingNote(models.Model):
    """Professional meeting notes with rich text support and tagging."""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('completed', 'Completed'),
        ('archived', 'Archived'),
    ]
    
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='meeting_notes')
    title = models.CharField(max_length=300, db_index=True)
    
    # Meeting details
    meeting_date = models.DateField(db_index=True)
    meeting_time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=255, blank=True)
    attendees = models.TextField(
        blank=True,
        help_text='List of attendees, separated by commas'
    )
    
    # Content
    content = models.TextField(blank=True, help_text='Rich text content of the meeting')
    agenda = models.TextField(blank=True, help_text='Meeting agenda points')
    action_items = models.TextField(blank=True, help_text='Action items and responsibilities')
    decisions = models.TextField(blank=True, help_text='Key decisions made')
    
    # Metadata
    tags = models.ManyToManyField(MeetingTag, related_name='notes', blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    
    # Tracking
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    archived_at = models.DateTimeField(null=True, blank=True)
    
    # Additional metadata
    is_confidential = models.BooleanField(default=False)
    allow_sharing = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-meeting_date', '-created_at']
        verbose_name = 'Meeting Note'
        verbose_name_plural = 'Meeting Notes'
        indexes = [
            models.Index(fields=['user', '-meeting_date']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} ({self.meeting_date.strftime('%b %d, %Y')})"
    
    def get_action_items_list(self):
        """Parse action items into a list."""
        if not self.action_items:
            return []
        return [item.strip() for item in self.action_items.split('\n') if item.strip()]
    
    def get_attendees_list(self):
        """Parse attendees into a list."""
        if not self.attendees:
            return []
        return [person.strip() for person in self.attendees.split(',') if person.strip()]
    
    def mark_archived(self):
        """Archive this meeting note."""
        self.status = 'archived'
        self.archived_at = timezone.now()
        self.save(update_fields=['status', 'archived_at'])
    
    def mark_completed(self):
        """Mark this meeting note as completed."""
        self.status = 'completed'
        self.save(update_fields=['status'])


class MeetingAttachment(models.Model):
    """File attachments for meeting notes."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meeting_note = models.ForeignKey(
        MeetingNote,
        on_delete=models.CASCADE,
        related_name='attachments'
    )
    file = models.FileField(upload_to='meeting_attachments/%Y/%m/%d/')
    name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=20, blank=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Meeting Attachment'
        verbose_name_plural = 'Meeting Attachments'
    
    def __str__(self):
        return f"{self.name} - {self.meeting_note.title}"
    
    def save(self, *args, **kwargs):
        """Auto-populate file_type from file extension."""
        if self.file:
            import os
            self.file_type = os.path.splitext(self.file.name)[1][1:].lower()
        super().save(*args, **kwargs)


class MeetingNoteVersion(models.Model):
    """Version history for meeting notes - audit trail."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meeting_note = models.ForeignKey(
        MeetingNote,
        on_delete=models.CASCADE,
        related_name='versions'
    )
    content = models.TextField()
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    change_summary = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Meeting Note Version'
        verbose_name_plural = 'Meeting Note Versions'
    
    def __str__(self):
        return f"Version of {self.meeting_note.title} - {self.created_at.strftime('%b %d, %Y %I:%M %p')}"


class MeetingNoteShareToken(models.Model):
    """Sharing tokens for public access to meeting notes."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    meeting_note = models.ForeignKey(
        MeetingNote,
        on_delete=models.CASCADE,
        related_name='share_tokens'
    )
    token = models.CharField(max_length=255, unique=True, db_index=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Meeting Note Share Token'
        verbose_name_plural = 'Meeting Note Share Tokens'
    
    def __str__(self):
        return f"Share token for {self.meeting_note.title}"
    
    def is_expired(self):
        """Check if token has expired."""
        if self.expires_at is None:
            return False
        return timezone.now() > self.expires_at
    
    def is_valid(self):
        """Check if token is valid and can be used for sharing."""
        return self.is_active and not self.is_expired()
    
    @classmethod
    def generate_token(cls):
        """Generate a unique sharing token."""
        import secrets
        return secrets.token_urlsafe(32)



class DailyPlan(models.Model):
    """Daily Plan model for simple task tracking."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_plans')
    content = models.TextField()
    is_completed = models.BooleanField(default=False)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-created_at']

    def __str__(self):
        return self.content[:50]
