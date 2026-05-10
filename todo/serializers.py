from rest_framework import serializers
from .models import (
    Task, Tag, Subtask, Attachment, ActivityLog, Notification, NotificationPreference,
    MeetingNote, MeetingTag, MeetingAttachment, MeetingNoteVersion, MeetingNoteShareToken, DailyPlan
)


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'color', 'created_at']
        read_only_fields = ['id', 'created_at']


class SubtaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subtask
        fields = ['id', 'title', 'completed', 'order', 'created_at']
        read_only_fields = ['id', 'created_at']


class AttachmentSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Attachment
        fields = ['id', 'name', 'file', 'file_url', 'created_at']
        read_only_fields = ['id', 'created_at', 'file_url']
    
    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None


class TaskListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing tasks in the dashboard."""
    tags = TagSerializer(many=True, read_only=True)
    quadrant_display = serializers.CharField(source='get_quadrant_display', read_only=True)
    
    class Meta:
        model = Task
        fields = [
            'id', 'title', 'quadrant', 'quadrant_display', 'due_date', 'due_time',
            'completed', 'priority', 'created_at', 'tags'
        ]
        read_only_fields = ['id', 'created_at']

class TaskSerializer(serializers.ModelSerializer):
    tags = TagSerializer(many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=Tag.objects.all(),
        write_only=True,
        many=True,
        required=False,
        source='tags'
    )
    subtasks = SubtaskSerializer(many=True, read_only=True)
    subtasks_data = serializers.ListField(
        child=serializers.DictField(),
        write_only=True,
        required=False
    )
    attachments = AttachmentSerializer(many=True, read_only=True)
    quadrant_display = serializers.CharField(source='get_quadrant_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'quadrant', 'quadrant_display', 'description',
            'tags', 'tag_ids', 'due_date', 'due_time', 'repeat', 'reminder',
            'completed', 'completed_at', 'is_read', 'archived', 'pinned', 'priority', 'priority_display',
            'deadline_shift_count', 'order', 'created_at', 'updated_at',
            'subtasks', 'subtasks_data', 'attachments'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'deadline_shift_count']

    def create(self, validated_data):
        tags = validated_data.pop('tags', [])
        subtasks_data = validated_data.pop('subtasks_data', [])
        task = Task.objects.create(**validated_data)
        if tags:
            task.tags.set(tags)
        # Create subtasks
        for idx, subtask_data in enumerate(subtasks_data):
            Subtask.objects.create(
                task=task, 
                order=idx,
                title=subtask_data.get('title', ''),
                completed=subtask_data.get('completed', False)
            )
        return task

    def update(self, instance, validated_data):
        tags = validated_data.pop('tags', None)
        subtasks_data = validated_data.pop('subtasks_data', None)
        
        # Update task fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if tags is not None:
            instance.tags.set(tags)
        
        # Update subtasks if provided
        if subtasks_data is not None:
            # Delete existing subtasks
            instance.subtasks.all().delete()
            # Create new subtasks
            for idx, subtask_data in enumerate(subtasks_data):
                Subtask.objects.create(
                    task=instance, 
                    order=idx,
                    title=subtask_data.get('title', ''),
                    completed=subtask_data.get('completed', False)
                )
        
        return instance


class ActivityLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActivityLog
        fields = ['id', 'action', 'task', 'meta', 'timestamp']
        read_only_fields = ['id', 'timestamp']


class NotificationSerializer(serializers.ModelSerializer):
    task_title = serializers.CharField(source='task.title', read_only=True)
    
    class Meta:
        model = Notification
        fields = ['id', 'user', 'task', 'task_title', 'notification_type', 'title', 'message', 'metadata', 'is_read', 'snoozed_until', 'created_at']
        read_only_fields = ['id', 'created_at']


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = NotificationPreference
        fields = [
            'user', 'email_notifications', 'browser_notifications', 'sound_enabled',
            'do_not_disturb', 'dnd_start_time', 'dnd_end_time', 'type_preferences',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']


# Meeting Notes Serializers

class MeetingTagSerializer(serializers.ModelSerializer):
    """Serializer for meeting tags with category support."""
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    
    class Meta:
        model = MeetingTag
        fields = ['id', 'name', 'category', 'category_display', 'color', 'created_at']
        read_only_fields = ['id', 'created_at']


class MeetingAttachmentSerializer(serializers.ModelSerializer):
    """Serializer for meeting note attachments."""
    file_url = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    
    class Meta:
        model = MeetingAttachment
        fields = ['id', 'name', 'file', 'file_url', 'file_type', 'file_size', 'uploaded_by', 'created_at']
        read_only_fields = ['id', 'file_type', 'created_at']
    
    def get_file_url(self, obj):
        request = self.context.get('request')
        if obj.file and request:
            return request.build_absolute_uri(obj.file.url)
        return None
    
    def get_file_size(self, obj):
        """Return file size in KB."""
        if obj.file:
            return round(obj.file.size / 1024, 2)
        return None


class MeetingNoteVersionSerializer(serializers.ModelSerializer):
    """Serializer for meeting note version history."""
    changed_by_username = serializers.CharField(source='changed_by.username', read_only=True)
    
    class Meta:
        model = MeetingNoteVersion
        fields = ['id', 'content', 'changed_by', 'changed_by_username', 'change_summary', 'created_at']
        read_only_fields = ['id', 'created_at']


class MeetingNoteDetailSerializer(serializers.ModelSerializer):
    """Detailed serializer for meeting notes with nested data."""
    tags = MeetingTagSerializer(many=True, read_only=True)
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=MeetingTag.objects.all(),
        write_only=True,
        many=True,
        required=False,
        source='tags'
    )
    attachments = MeetingAttachmentSerializer(many=True, read_only=True)
    versions = MeetingNoteVersionSerializer(many=True, read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    action_items_list = serializers.SerializerMethodField()
    attendees_list = serializers.SerializerMethodField()
    
    class Meta:
        model = MeetingNote
        fields = [
            'id', 'title', 'meeting_date', 'meeting_time', 'location',
            'attendees', 'attendees_list', 'content', 'agenda',
            'action_items', 'action_items_list', 'decisions',
            'tags', 'tag_ids', 'priority', 'priority_display',
            'status', 'status_display', 'is_confidential', 'allow_sharing',
            'attachments', 'versions',
            'created_at', 'updated_at', 'archived_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'archived_at', 'versions']
    
    def get_action_items_list(self, obj):
        """Parse action items into a list."""
        return obj.get_action_items_list()
    
    def get_attendees_list(self, obj):
        """Parse attendees into a list."""
        return obj.get_attendees_list()


class MeetingNoteListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing meeting notes."""
    tags = MeetingTagSerializer(many=True, read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    attachment_count = serializers.SerializerMethodField()
    
    class Meta:
        model = MeetingNote
        fields = [
            'id', 'title', 'meeting_date', 'meeting_time', 'location',
            'tags', 'priority', 'priority_display',
            'status', 'status_display', 'is_confidential',
            'attachment_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_attachment_count(self, obj):
        return obj.attachments.count()


class MeetingNoteCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating and updating meeting notes."""
    tag_ids = serializers.PrimaryKeyRelatedField(
        queryset=MeetingTag.objects.all(),
        write_only=True,
        many=True,
        required=False,
        source='tags'
    )
    
    class Meta:
        model = MeetingNote
        fields = [
            'title', 'meeting_date', 'meeting_time', 'location',
            'attendees', 'content', 'agenda', 'action_items', 'decisions',
            'tag_ids', 'priority', 'status', 'is_confidential', 'allow_sharing'
        ]
    
    def create(self, validated_data):
        """Create a new meeting note."""
        tags = validated_data.pop('tags', [])
        meeting_note = MeetingNote.objects.create(**validated_data)
        
        if tags:
            meeting_note.tags.set(tags)
        
        # Create initial version
        MeetingNoteVersion.objects.create(
            meeting_note=meeting_note,
            content=meeting_note.content,
            changed_by=self.context['request'].user,
            change_summary='Initial creation'
        )
        
        return meeting_note
    
    def update(self, instance, validated_data):
        """Update an existing meeting note."""
        tags = validated_data.pop('tags', None)
        
        # Store old content for version history
        old_content = instance.content
        
        # Update fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.save()
        
        # Update tags
        if tags is not None:
            instance.tags.set(tags)
        
        # Create version if content changed
        if old_content != instance.content:
            MeetingNoteVersion.objects.create(
                meeting_note=instance,
                content=instance.content,
                changed_by=self.context['request'].user,
                change_summary=f'Content updated'
            )
        
        return instance

class MeetingNoteShareTokenSerializer(serializers.ModelSerializer):
    """Serializer for meeting note share tokens."""
    share_url = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()
    
    class Meta:
        model = MeetingNoteShareToken
        fields = ['id', 'token', 'created_at', 'expires_at', 'is_active', 'share_url', 'is_expired']
        read_only_fields = ['id', 'token', 'created_at']
    
    def get_share_url(self, obj):
        """Generate the public share URL."""
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(f'/shared/meeting/{obj.token}/')
        return f'/shared/meeting/{obj.token}/'

    
    def get_is_expired(self, obj):
        """Check if token is expired."""
        return obj.is_expired()


class DailyPlanSerializer(serializers.ModelSerializer):
    """Serializer for Daily Plan items."""
    class Meta:
        model = DailyPlan
        fields = ['id', 'content', 'is_completed', 'order', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']
