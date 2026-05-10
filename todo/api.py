from rest_framework import viewsets, status, filters
from .models import MeetingTag
from . import serializers
from .models import (
    Task, Tag, Subtask, Attachment, ActivityLog, Notification, NotificationPreference,
    MeetingTag, MeetingNote, MeetingAttachment, DailyPlan
)
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q
from .serializers import (
    TaskSerializer, TaskListSerializer, TagSerializer, SubtaskSerializer,
    AttachmentSerializer, ActivityLogSerializer, NotificationSerializer,
    NotificationPreferenceSerializer, MeetingTagSerializer,
    MeetingNoteDetailSerializer, MeetingNoteListSerializer, MeetingNoteCreateUpdateSerializer,
    MeetingNoteVersionSerializer, DailyPlanSerializer
)

class TaskViewSet(viewsets.ModelViewSet):
    serializer_class = TaskSerializer

    def get_serializer_class(self):
        if self.action == 'list':
            return TaskListSerializer
        return TaskSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['quadrant', 'completed', 'archived']
    search_fields = ['title', 'description']
    ordering_fields = ['created_at', 'due_date', 'order', 'priority']
    
    def get_queryset(self):
        from django.db.models import Case, When, IntegerField
        
        user = self.request.user
        queryset = Task.objects.filter(user=user).prefetch_related('tags', 'subtasks', 'attachments')
        
        # Filter by tags if provided
        tags = self.request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__id__in=tags).distinct()
        
        # Annotate with priority order for proper sorting
        queryset = queryset.annotate(
            priority_order=Case(
                When(priority='H', then=3),
                When(priority='M', then=2),
                When(priority='L', then=1),
                default=0,
                output_field=IntegerField()
            )
        ).order_by('-pinned', '-priority_order', 'due_date', '-created_at')
        
        return queryset

    def perform_create(self, serializer):
        try:
            serializer.save(user=self.request.user)
            # Log activity
            ActivityLog.objects.create(
                user=self.request.user,
                action='create',
                task=serializer.instance,
                meta={'title': serializer.instance.title}
            )
        except Exception as e:
            raise serializers.ValidationError(str(e))

    def perform_update(self, serializer):
        try:
            # Get old values for comparison
            old_instance = self.get_object()
            old_deadline = old_instance.due_date
            old_priority = old_instance.priority
            
            # Check if deadline was extended
            new_deadline = serializer.validated_data.get('due_date')
            new_priority = serializer.validated_data.get('priority')
            
            deadline_extended = False
            priority_changed = False
            
            if old_deadline and new_deadline and new_deadline > old_deadline:
                # Deadline was extended, increment counter
                serializer.instance.deadline_shift_count += 1
                deadline_extended = True
            
            if new_priority and old_priority != new_priority:
                priority_changed = True
            
            serializer.save()
            ActivityLog.objects.create(
                user=self.request.user,
                action='update',
                task=serializer.instance,
                meta={'title': serializer.instance.title}
            )
            
            # Create notifications
            from .services import NotificationService
            
            if deadline_extended:
                NotificationService.create_notification(
                    user=self.request.user,
                    notification_type='deadline_shifted',
                    title='Deadline Extended',
                    message=f'Deadline for task "{serializer.instance.title}" has been extended to {new_deadline.strftime("%b %d, %Y")}.',
                    task=serializer.instance,
                    old_deadline=str(old_deadline),
                    new_deadline=str(new_deadline)
                )
            
            if priority_changed:
                priority_labels = {'H': 'High', 'M': 'Medium', 'L': 'Low'}
                NotificationService.create_notification(
                    user=self.request.user,
                    notification_type='priority_changed',
                    title='Priority Changed',
                    message=f'Priority for task "{serializer.instance.title}" changed from {priority_labels.get(old_priority, old_priority)} to {priority_labels.get(new_priority, new_priority)}.',
                    task=serializer.instance,
                    old_priority=old_priority,
                    new_priority=new_priority
                )
        except Exception as e:
            raise serializers.ValidationError(str(e))

    def perform_destroy(self, instance):
        ActivityLog.objects.create(
            user=self.request.user,
            action='delete',
            meta={'title': instance.title}
        )
        instance.delete()

    @action(detail=True, methods=['post'])
    def toggle_complete(self, request, pk=None):
        """
        Toggle task completion status.
        No request body required - just POST to this endpoint.
        """
        from datetime import timedelta
        from django.utils import timezone
        
        try:
            task = self.get_object()
            
            # Verify task belongs to user
            if task.user != request.user:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            task.completed = not task.completed
            # Don't modify is_read - it's independent of completion status
            task.completed_at = timezone.now() if task.completed else None
            task.archived = task.completed  # Archive when completed
            task.save()
            
            # Handle repeat task creation if needed
            if task.completed and task.repeat != 'none' and task.repeat != 'custom':
                self._handle_repeat_task(task, request.user)
            
            # Log activity
            action_type = 'complete' if task.completed else 'uncomplete'
            ActivityLog.objects.create(
                user=request.user,
                action=action_type,
                task=task,
                meta={'completed': task.completed}
            )
            
            return Response(
                TaskSerializer(task, context={'request': request}).data,
                status=status.HTTP_200_OK
            )
            
        except Exception as e:
            import traceback
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f'Error in toggle_complete: {str(e)}')
            logger.error(traceback.format_exc())
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    def _handle_repeat_task(self, task, user):
        """Helper method to handle repeat task creation."""
        from datetime import timedelta
        
        new_due_date = None
        new_due_time = task.due_time
        
        if task.due_date:
            if task.repeat == 'daily':
                new_due_date = task.due_date + timedelta(days=1)
            elif task.repeat == 'weekly':
                new_due_date = task.due_date + timedelta(weeks=1)
            elif task.repeat == 'monthly':
                new_due_date = task.due_date + timedelta(days=30)
            elif task.repeat == 'yearly':
                new_due_date = task.due_date + timedelta(days=365)
        
        if new_due_date:
            # Check if a task with same title and due date already exists
            existing_task = Task.objects.filter(
                user=task.user,
                title=task.title,
                due_date=new_due_date,
                completed=False,
                archived=False
            ).first()
            
            if not existing_task:
                # Create new task
                new_task = Task.objects.create(
                    user=task.user,
                    title=task.title,
                    description=task.description,
                    quadrant=task.quadrant,
                    due_date=new_due_date,
                    due_time=new_due_time,
                    repeat=task.repeat,
                    repeat_rule=task.repeat_rule,
                    reminder=task.reminder,
                    priority=task.priority,
                    completed=False,
                    is_read=False,
                    archived=False  # Ensure new task is not archived
                )
                
                # Copy tags
                new_task.tags.set(task.tags.all())
                
                # Copy subtasks (reset to incomplete)
                for subtask in task.subtasks.all():
                    Subtask.objects.create(
                        task=new_task,
                        title=subtask.title,
                        completed=False,
                        order=subtask.order
                    )
                
                # Create notification if user exists (check if already exists)
                if task.user:
                    existing_notification = Notification.objects.filter(
                        user=task.user,
                        task=new_task,
                        notification_type='repeat_regenerated',
                        created_at__gte=timezone.now() - timedelta(minutes=5)
                    ).exists()
                    
                    if not existing_notification:
                        Notification.objects.create(
                            user=task.user,
                            task=new_task,
                            notification_type='repeat_regenerated',
                            title='Task Regenerated',
                            message=f'Task "{task.title}" has been regenerated with new due date {new_due_date.strftime("%b %d")}.'
                        )
                
                # Log activity
                ActivityLog.objects.create(
                    user=user,
                    action='create',
                    task=new_task,
                    meta={'title': new_task.title, 'from_repeat': True, 'original_task_id': str(task.id)}
                )

    @action(detail=True, methods=['post'])
    def move_quadrant(self, request, pk=None):
        task = self.get_object()
        new_quadrant = request.data.get('quadrant')
        
        if new_quadrant not in dict(Task.QUADRANT_CHOICES):
            return Response(
                {'error': 'Invalid quadrant'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        old_quadrant = task.quadrant
        task.quadrant = new_quadrant
        task.save()
        
        ActivityLog.objects.create(
            user=request.user,
            action='move',
            task=task,
            meta={'from': old_quadrant, 'to': new_quadrant}
        )
        
        return Response(TaskSerializer(task).data)

    @action(detail=False, methods=['get'])
    def completed(self, request):
        """Get all completed tasks."""
        tasks = self.get_queryset().filter(completed=True).order_by('-completed_at')
        page = self.paginate_queryset(tasks)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(tasks, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def regenerate(self, request, pk=None):
        """
        Regenerate a completed task as a new active task.
        Creates a new task with the same details but resets completion status.
        """
        try:
            task = self.get_object()
            
            # Verify task belongs to user
            if task.user != request.user:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # Only allow regeneration of completed tasks
            if not task.completed:
                return Response(
                    {'error': 'Task must be completed to regenerate'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Create new task with same details
            new_task = Task.objects.create(
                user=task.user,
                title=task.title,
                description=task.description,
                quadrant=task.quadrant,
                due_date=task.due_date,
                due_time=task.due_time,
                repeat=task.repeat,
                repeat_rule=task.repeat_rule,
                reminder=task.reminder,
                priority=task.priority,
                completed=False,
                is_read=False,
                archived=False
            )
            
            # Copy tags
            new_task.tags.set(task.tags.all())
            
            # Copy subtasks (reset to incomplete)
            for subtask in task.subtasks.all():
                Subtask.objects.create(
                    task=new_task,
                    title=subtask.title,
                    completed=False,
                    order=subtask.order
                )
            
            # Log activity
            ActivityLog.objects.create(
                user=request.user,
                action='create',
                task=new_task,
                meta={'title': new_task.title, 'from_regenerate': True, 'original_task_id': str(task.id)}
            )
            
            # Create notification for task recreation
            from .services import NotificationService
            NotificationService.create_notification(
                user=request.user,
                notification_type='task_recreated',
                title='Task Recreated',
                message=f'Task "{task.title}" has been recreated.',
                task=new_task,
                original_task_id=str(task.id)
            )
            
            return Response(
                {
                    'success': True,
                    'task': TaskSerializer(new_task, context={'request': request}).data
                },
                status=status.HTTP_201_CREATED
            )
            
        except Exception as e:
            import traceback
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f'Error in regenerate: {str(e)}')
            logger.error(traceback.format_exc())
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['post'])
    def bulk_export(self, request):
        """Export tasks to Excel file."""
        import openpyxl
        from django.http import HttpResponse
        
        workbook = openpyxl.Workbook()
        ws = workbook.active
        ws.title = 'Tasks'
        
        # Headers
        headers = ['Title', 'Quadrant', 'Description', 'Due Date', 'Due Time', 'Repeat', 'Reminder', 'Completed']
        ws.append(headers)
        
        # Data
        tasks = self.get_queryset()
        for task in tasks:
            ws.append([
                task.title,
                task.quadrant,
                task.description,
                task.due_date,
                task.due_time,
                task.repeat,
                task.reminder,
                task.completed
            ])
        
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = 'attachment; filename="tasks.xlsx"'
        workbook.save(response)
        return response


class TagViewSet(viewsets.ModelViewSet):
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']

    def get_queryset(self):
        return Tag.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SubtaskViewSet(viewsets.ModelViewSet):
    serializer_class = SubtaskSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        # Only return subtasks for tasks belonging to the current user
        queryset = Subtask.objects.filter(task__user=self.request.user)
        task_id = self.request.query_params.get('task_id')
        if task_id:
            queryset = queryset.filter(task_id=task_id)
        return queryset

    def perform_create(self, serializer):
        # Ensure the task belongs to the user
        # Note: SubtaskSerializer doesn't include 'task' field, so we get it from request.data
        task_id = self.request.data.get('task')
        if not task_id:
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Task ID is required to create a subtask")
        
        try:
            task = Task.objects.get(id=task_id, user=self.request.user)
            serializer.save(task=task)
        except Task.DoesNotExist:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Task not found or access denied")

    def partial_update(self, request, *args, **kwargs):
        """
        Custom partial update to handle subtask completion status.
        Also logs activity when subtask is completed.
        """
        instance = self.get_object()
        
        # Verify subtask belongs to user's task
        if instance.task.user != request.user:
            return Response(
                {'error': 'Permission denied'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Update the subtask
        serializer = self.get_serializer(instance, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        # Log activity if completion status changed
        if 'completed' in request.data:
            # Use valid action types that match ActivityLog.ACTION_CHOICES
            action_type = 'complete' if request.data['completed'] else 'uncomplete'
            ActivityLog.objects.create(
                user=request.user,
                action=action_type,
                task=instance.task,
                meta={
                    'subtask_id': str(instance.id),
                    'subtask_title': instance.title,
                    'completed': request.data['completed'],
                    'subtask_action': True  # Flag to indicate this is a subtask action
                }
            )
        
        return Response(serializer.data)


class AttachmentViewSet(viewsets.ModelViewSet):
    serializer_class = AttachmentSerializer
    permission_classes = [IsAuthenticated]
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def get_queryset(self):
        task_id = self.request.query_params.get('task_id')
        queryset = Attachment.objects.filter(task__user=self.request.user)
        if task_id:
            queryset = queryset.filter(task_id=task_id)
        return queryset

    def perform_create(self, serializer):
        # Ensure the task belongs to the user
        task_id = self.request.data.get('task')
        if task_id:
            try:
                task = Task.objects.get(id=task_id, user=self.request.user)
                serializer.save(task=task)
            except Task.DoesNotExist:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Task not found or access denied")
        else:
            serializer.save()


class ActivityLogViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ActivityLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['task', 'action']

    def get_queryset(self):
        queryset = ActivityLog.objects.filter(user=self.request.user)
        # Filter by task if provided
        task_id = self.request.query_params.get('task')
        if task_id:
            queryset = queryset.filter(task_id=task_id)
        return queryset.order_by('-timestamp')


class NotificationViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['is_read', 'notification_type']

    def get_queryset(self):
        queryset = Notification.objects.filter(user=self.request.user)
        
        # Exclude snoozed notifications unless they're due
        from django.utils import timezone
        now = timezone.now()
        queryset = queryset.filter(
            Q(snoozed_until__isnull=True) | Q(snoozed_until__lte=now)
        )
        
        return queryset.order_by('-created_at')

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response(NotificationSerializer(notification).data)

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'status': 'All notifications marked as read'})
    
    @action(detail=True, methods=['post'])
    def snooze(self, request, pk=None):
        """Snooze a notification until a specific time."""
        notification = self.get_object()
        snooze_until = request.data.get('snooze_until')
        
        if not snooze_until:
            return Response(
                {'error': 'snooze_until is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from django.utils import timezone
        from datetime import datetime
        
        try:
            # Parse the datetime
            snooze_datetime = timezone.make_aware(datetime.fromisoformat(snooze_until.replace('Z', '+00:00')))
            notification.snoozed_until = snooze_datetime
            notification.is_read = True
            notification.save()
            
            return Response(NotificationSerializer(notification).data)
        except (ValueError, TypeError) as e:
            return Response(
                {'error': f'Invalid datetime format: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Get count of unread notifications."""
        count = Notification.objects.filter(
            user=request.user,
            is_read=False,
            snoozed_until__isnull=True
        ).count()
        return Response({'count': count})
    
    @action(detail=False, methods=['get'])
    def history(self, request):
        """Get notification history with pagination."""
        from django.utils import timezone
        
        # Get all notifications including read ones
        queryset = Notification.objects.filter(user=request.user).order_by('-created_at')
        
        # Apply filters
        notification_type = request.query_params.get('type')
        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)
        
        # Paginate
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    serializer_class = NotificationPreferenceSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'put', 'patch']  # Allow POST for custom actions
    
    def get_queryset(self):
        return NotificationPreference.objects.filter(user=self.request.user)
    
    def get_object(self):
        """Get or create preference for current user."""
        obj, created = NotificationPreference.objects.get_or_create(user=self.request.user)
        return obj
    
    @action(detail=False, methods=['get'])
    def my_preferences(self, request):
        """Get current user's notification preferences."""
        preference, created = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(preference)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def update_preferences(self, request):
        """Update current user's notification preferences."""
        preference, created = NotificationPreference.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(preference, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'])
    def reset_to_defaults(self, request):
        """Reset notification preferences to defaults."""
        preference, created = NotificationPreference.objects.get_or_create(user=request.user)
        
        # Reset to defaults
        preference.email_notifications = False
        preference.browser_notifications = True
        preference.sound_enabled = True
        preference.do_not_disturb = False
        preference.dnd_start_time = '22:00:00'
        preference.dnd_end_time = '07:00:00'
        preference.type_preferences = {}
        preference.save()
        
        serializer = self.get_serializer(preference)
        return Response(serializer.data)


class MeetingTagViewSet(viewsets.ModelViewSet):
    """ViewSet for managing meeting tags with filtering and search."""
    serializer_class = serializers.MeetingTagSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'category']
    ordering_fields = ['created_at', 'name', 'category']
    ordering = ['name']
    
    def get_queryset(self):
        """Return tags for current user only."""
        return MeetingTag.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        """Create tag for current user."""
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def by_category(self, request):
        """Get tags grouped by category."""
        tags = self.get_queryset()
        grouped = {}
        
        for category_code, category_name in MeetingTag.CATEGORY_CHOICES:
            category_tags = tags.filter(category=category_code)
            if category_tags.exists():
                grouped[category_name] = serializers.MeetingTagSerializer(
                    category_tags, many=True, context={'request': request}
                ).data
        
        return Response(grouped)


class MeetingNoteViewSet(viewsets.ModelViewSet):
    """Professional ViewSet for managing meeting notes with full CRUD operations."""
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'priority', 'is_confidential']
    search_fields = ['title', 'content', 'agenda', 'action_items', 'decisions']
    ordering_fields = ['created_at', 'updated_at', 'meeting_date', 'priority']
    ordering = ['-meeting_date', '-created_at']
    
    def get_queryset(self):
        """Return meeting notes for current user with related data."""
        queryset = MeetingNote.objects.filter(
            user=self.request.user
        ).prefetch_related('tags', 'attachments', 'versions')
        
        # Filter by tags if provided
        tags = self.request.query_params.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__id__in=tags).distinct()
        
        # Filter by date range if provided
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if date_from:
            queryset = queryset.filter(meeting_date__gte=date_from)
        if date_to:
            queryset = queryset.filter(meeting_date__lte=date_to)
        
        # Exclude archived by default unless explicitly requested
        if not self.request.query_params.get('include_archived'):
            queryset = queryset.exclude(status='archived')
        
        return queryset
    
    def get_serializer_class(self):
        """Use different serializers for different actions."""
        if self.action == 'list':
            return serializers.MeetingNoteListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return serializers.MeetingNoteCreateUpdateSerializer
        return serializers.MeetingNoteDetailSerializer
    
    def perform_create(self, serializer):
        """Create meeting note for current user."""
        serializer.save(user=self.request.user)
    
    def perform_update(self, serializer):
        """Update meeting note and track changes."""
        serializer.save()
    
    @action(detail=True, methods=['post'])
    def mark_archived(self, request, pk=None):
        """Archive a meeting note."""
        meeting_note = self.get_object()
        meeting_note.mark_archived()
        
        serializer = self.get_serializer(meeting_note)
        return Response(serializer.data)
    

    @action(detail=True, methods=['post'])
    def mark_completed(self, request, pk=None):
        """Mark meeting note as completed."""
        meeting_note = self.get_object()
        meeting_note.mark_completed()
        
        serializer = self.get_serializer(meeting_note)
        return Response(serializer.data)


class DailyPlanViewSet(viewsets.ModelViewSet):
    """ViewSet for Daily Plan items."""
    serializer_class = DailyPlanSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return DailyPlan.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=False, methods=['post'])
    def bulk_update_order(self, request):
        """
        Update the order of multiple daily plan items.
        Expected data: [{'id': 1, 'order': 0}, {'id': 2, 'order': 1}, ...]
        """
        items = request.data
        if not items or not isinstance(items, list):
            return Response(
                {'error': 'Invalid data format. Expected a list of objects.'}, 
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate that all items belong to the user
        item_ids = [item.get('id') for item in items]
        user_items = DailyPlan.objects.filter(user=request.user, id__in=item_ids)
        if len(user_items) != len(items):
            return Response(
                {'error': 'One or more items do not belong to you or do not exist.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Update objects
        updated_items = []
        for item_data in items:
            item_id = item_data.get('id')
            new_order = item_data.get('order')
            
            # Find the object in our fetched list
            obj = next((x for x in user_items if str(x.id) == str(item_id)), None)
            if obj:
                obj.order = new_order
                updated_items.append(obj)
        
        # Bulk update
        DailyPlan.objects.bulk_update(updated_items, ['order'])
        
        return Response({'status': 'Order updated successfully'})



class MeetingAttachmentViewSet(viewsets.ModelViewSet):
    """ViewSet for managing meeting note attachments."""
    serializer_class = serializers.MeetingAttachmentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['created_at', 'name']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """Return attachments for meeting notes belonging to current user."""
        return MeetingAttachment.objects.filter(
            meeting_note__user=self.request.user
        )
    
    def perform_create(self, serializer):
        """Create attachment and set uploaded_by."""
        serializer.save(uploaded_by=self.request.user)
