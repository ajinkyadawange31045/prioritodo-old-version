from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import TemplateView
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.db.models import Count, Q, Avg, F, Sum
from django.utils import timezone
from datetime import timedelta, datetime
from collections import defaultdict
from .models import Task, Tag, ActivityLog, MeetingNote
from .views_share import share_meeting_note_api


@login_required
def index(request):
    """Main dashboard view showing the Eisenhower matrix."""
    from datetime import datetime, timedelta
    
    quadrants = {
        'IU': {'label': 'Important & Urgent', 'color': '#FDECEC', 'accent': '#D46B60'},
        'IN': {'label': 'Important & Not Urgent', 'color': '#DFF6E9', 'accent': '#3F7A57'},
        'UI': {'label': 'Urgent & Not Important', 'color': '#FFF2D9', 'accent': '#C97A38'},
        'NN': {'label': 'Not Important Nor Urgent', 'color': '#E6EEF0', 'accent': '#415860'},
    }
    
    # Extract filter parameters from query string
    tag_ids = request.GET.getlist('tags')
    priorities = request.GET.getlist('priority')
    due_date_range = request.GET.get('due_date_range')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    today = datetime.now().date()
    selected_tags = tag_ids
    selected_priorities = priorities
    
    # Helper function to apply filters to queryset
    def apply_filters(queryset):
        # Tag filtering
        if tag_ids:
            queryset = queryset.filter(tags__id__in=tag_ids).distinct()
        
        # Priority filtering
        if priorities:
            queryset = queryset.filter(priority__in=priorities)
        
        # Due date range filtering
        if due_date_range == 'today':
            queryset = queryset.filter(due_date=today)
        elif due_date_range == '7days':
            queryset = queryset.filter(due_date__gte=today, due_date__lte=today + timedelta(days=7))
        elif due_date_range == '30days':
            queryset = queryset.filter(due_date__gte=today, due_date__lte=today + timedelta(days=30))
        elif due_date_range == 'custom':
            try:
                if date_from:
                    date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
                    queryset = queryset.filter(due_date__gte=date_from_obj)
                if date_to:
                    date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
                    queryset = queryset.filter(due_date__lte=date_to_obj)
            except (ValueError, TypeError):
                pass
        
        return queryset
    
    tasks_by_quadrant = {}
    for quadrant_code in ['IU', 'IN', 'UI', 'NN']:
        # Use CASE expression to properly sort priority: H > M > L
        from django.db.models import Case, When, IntegerField, F
        from django.db.models.functions import Coalesce
        
        base_queryset = Task.objects.filter(
            user=request.user,
            quadrant=quadrant_code,
            completed=False,  # Only show incomplete tasks
            archived=False
        ).prefetch_related('tags', 'subtasks')
        
        # Apply filters
        base_queryset = apply_filters(base_queryset)
        
        tasks_by_quadrant[quadrant_code] = base_queryset.annotate(
            # Convert priority to numeric for proper sorting: H=3, M=2, L=1
            priority_order=Case(
                When(priority='H', then=3),
                When(priority='M', then=2),
                When(priority='L', then=1),
                default=0,
                output_field=IntegerField()
            )
        ).order_by(
            '-pinned',           # Pinned tasks first
            '-priority_order',   # Then by priority: High > Medium > Low
            'due_date',          # Then by deadline: soonest first (nulls last)
            '-created_at'        # Finally by creation date: newest first
        )
    
    all_tags = Tag.objects.filter(user=request.user)
    
    # Get upcoming deadlines for home page section
    upcoming_deadlines = Task.objects.filter(
        user=request.user,
        completed=False,
        archived=False,
        due_date__isnull=False
    ).prefetch_related('tags').order_by('due_date')[:10]  # Top 10 upcoming
    
    context = {
        'quadrants': quadrants,
        'tasks_by_quadrant': tasks_by_quadrant,
        'all_tags': all_tags,
        'selected_tags': selected_tags,
        'selected_priorities': selected_priorities,
        'due_date_range': due_date_range,
        'date_from': date_from,
        'date_to': date_to,
        'upcoming_deadlines': upcoming_deadlines,
        'today': today,
    }
    
    return render(request, 'todo/index.html', context)


@login_required
def quadrant_detail(request, quadrant):
    """Full-screen view for a single quadrant."""
    from datetime import datetime, timedelta
    
    valid_quadrants = ['IU', 'IN', 'UI', 'NN']
    if quadrant not in valid_quadrants:
        return render(request, '404.html', status=404)
    
    quadrant_info = {
        'IU': {'label': 'Important & Urgent', 'color': '#FDECEC', 'accent': '#D46B60'},
        'IN': {'label': 'Important & Not Urgent', 'color': '#DFF6E9', 'accent': '#3F7A57'},
        'UI': {'label': 'Urgent & Not Important', 'color': '#FFF2D9', 'accent': '#C97A38'},
        'NN': {'label': 'Not Important Nor Urgent', 'color': '#E6EEF0', 'accent': '#415860'},
    }
    
    # Start with base queryset
    tasks = Task.objects.filter(
        user=request.user,
        quadrant=quadrant,
        archived=False
    ).prefetch_related('tags')
    
    # Apply filters from query parameters
    # Tag filtering
    tag_ids = request.GET.getlist('tags')
    if tag_ids:
        tasks = tasks.filter(tags__id__in=tag_ids).distinct()
    
    # Priority filtering
    priorities = request.GET.getlist('priority')
    if priorities:
        tasks = tasks.filter(priority__in=priorities)
    
    # Due date range filtering
    due_date_range = request.GET.get('due_date_range')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    today = datetime.now().date()
    seven_days = today + timedelta(days=7)
    thirty_days = today + timedelta(days=30)
    
    if due_date_range == 'today':
        tasks = tasks.filter(due_date=today)
    elif due_date_range == 'next_7_days':
        tasks = tasks.filter(due_date__gte=today, due_date__lte=seven_days)
    elif due_date_range == 'next_30_days':
        tasks = tasks.filter(due_date__gte=today, due_date__lte=thirty_days)
    elif due_date_range == 'custom' and date_from and date_to:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d').date()
            to_date = datetime.strptime(date_to, '%Y-%m-%d').date()
            tasks = tasks.filter(due_date__gte=from_date, due_date__lte=to_date)
        except ValueError:
            pass  # Invalid date format, ignore filter
    
    # Get all tags for filter UI
    all_tags = Tag.objects.filter(user=request.user).order_by('name')
    
    context = {
        'quadrant': quadrant,
        'quadrant_info': quadrant_info[quadrant],
        'tasks': tasks,
        'today': today,
        'all_tags': all_tags,
        'selected_tags': tag_ids,
        'selected_priorities': priorities,
        'due_date_range': due_date_range,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'todo/quadrant_detail.html', context)


class CustomLoginView(LoginView):
    """Custom login view for user authentication."""
    template_name = 'todo/login.html'
    success_url = reverse_lazy('todo:index')
    redirect_authenticated_user = True

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = 'Login - PrioriTodo'
        return context


from django.views.generic import View
from django.contrib.auth import logout
from django.shortcuts import redirect

class CustomLogoutView(View):
    def post(self, request, *args, **kwargs):
        logout(request)
        return redirect('todo:login')
    
    def get(self, request, *args, **kwargs):
        # For backward compatibility, also handle GET requests
        return self.post(request, *args, **kwargs)


@login_required
def completed_tasks(request):
    """View for completed tasks grouped by date."""
    from datetime import datetime, timedelta
    
    today = datetime.now().date()
    week_ago = today - timedelta(days=7)
    
    # Show all completed tasks (both archived and not archived)
    tasks = Task.objects.filter(
        user=request.user,
        completed=True
    ).prefetch_related('tags').order_by('-completed_at')
    
    # Group by date
    today_tasks = tasks.filter(completed_at__date=today)
    week_tasks = tasks.filter(completed_at__date__gte=week_ago, completed_at__date__lt=today)
    older_tasks = tasks.filter(completed_at__date__lt=week_ago)
    
    context = {
        'today_tasks': today_tasks,
        'week_tasks': week_tasks,
        'older_tasks': older_tasks,
    }
    
    return render(request, 'todo/completed_tasks.html', context)


@login_required
def deadline_wise_tasks(request):
    """View for tasks sorted by deadline."""
    from datetime import datetime, timedelta
    
    today = datetime.now().date()
    two_days = today + timedelta(days=2)
    seven_days = today + timedelta(days=7)
    thirty_days = today + timedelta(days=30)
    
    # Start with base queryset
    tasks = Task.objects.filter(
        user=request.user,
        completed=False,
        archived=False,
        due_date__isnull=False
    ).prefetch_related('tags').order_by('due_date')
    
    # Apply filters from query parameters
    # Tag filtering
    tag_ids = request.GET.getlist('tags')
    if tag_ids:
        tasks = tasks.filter(tags__id__in=tag_ids).distinct()
    
    # Priority filtering
    priorities = request.GET.getlist('priority')
    if priorities:
        tasks = tasks.filter(priority__in=priorities)
    
    # Due date range filtering
    due_date_range = request.GET.get('due_date_range')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if due_date_range == 'today':
        tasks = tasks.filter(due_date=today)
    elif due_date_range == 'next_7_days':
        tasks = tasks.filter(due_date__gte=today, due_date__lte=seven_days)
    elif due_date_range == 'next_30_days':
        tasks = tasks.filter(due_date__gte=today, due_date__lte=thirty_days)
    elif due_date_range == 'custom' and date_from and date_to:
        try:
            from_date = datetime.strptime(date_from, '%Y-%m-%d').date()
            to_date = datetime.strptime(date_to, '%Y-%m-%d').date()
            tasks = tasks.filter(due_date__gte=from_date, due_date__lte=to_date)
        except ValueError:
            pass  # Invalid date format, ignore filter
    
    # Group by deadline urgency
    overdue = tasks.filter(due_date__lt=today)
    urgent = tasks.filter(due_date__gte=today, due_date__lte=two_days)
    soon = tasks.filter(due_date__gt=two_days, due_date__lte=seven_days)
    later = tasks.filter(due_date__gt=seven_days)
    
    # Get all tags for filter UI
    all_tags = Tag.objects.filter(user=request.user).order_by('name')
    
    context = {
        'overdue': overdue,
        'urgent': urgent,
        'soon': soon,
        'later': later,
        'all_tags': all_tags,
        'selected_tags': tag_ids,
        'selected_priorities': priorities,
        'due_date_range': due_date_range,
        'date_from': date_from,
        'date_to': date_to,
    }
    
    return render(request, 'todo/deadline_wise.html', context)


@login_required
def profile_view(request):
    """Profile view with comprehensive statistics and analytics."""
    user = request.user
    now = timezone.now()
    today = now.date()
    
    # ========== Task Overview ==========
    total_tasks = Task.objects.filter(user=user).count()
    completed_tasks = Task.objects.filter(user=user, completed=True).count()
    in_progress = Task.objects.filter(user=user, completed=False, archived=False).count()
    overdue_tasks = Task.objects.filter(
        user=user,
        completed=False,
        due_date__lt=today,
        archived=False
    ).count()
    
    tasks_due_today = Task.objects.filter(
        user=user,
        completed=False,
        due_date=today,
        archived=False
    ).count()
    
    tasks_due_tomorrow = Task.objects.filter(
        user=user,
        completed=False,
        due_date=today + timedelta(days=1),
        archived=False
    ).count()
    
    completion_rate = (completed_tasks / total_tasks * 100) if total_tasks > 0 else 0
    
    # ========== Quadrant Analysis ==========
    quadrant_labels = {
        'IU': 'Important & Urgent',
        'IN': 'Important & Not Urgent',
        'UI': 'Urgent & Not Important',
        'NN': 'Not Important Nor Urgent'
    }
    
    quadrant_stats = []
    for code, label in quadrant_labels.items():
        quadrant_tasks = Task.objects.filter(user=user, quadrant=code)
        total = quadrant_tasks.count()
        completed = quadrant_tasks.filter(completed=True).count()
        completion_rate_q = (completed / total * 100) if total > 0 else 0
        
        # Calculate average time to complete for this quadrant
        completed_with_dates = quadrant_tasks.filter(
            completed=True,
            completed_at__isnull=False,
            created_at__isnull=False
        )
        avg_completion_time = None
        if completed_with_dates.exists():
            time_diffs = []
            for task in completed_with_dates:
                if task.completed_at and task.created_at:
                    diff = (task.completed_at - task.created_at).total_seconds() / 3600  # hours
                    time_diffs.append(diff)
            if time_diffs:
                avg_completion_time = sum(time_diffs) / len(time_diffs)
        
        quadrant_stats.append({
            'code': code,
            'label': label,
            'total': total,
            'completed': completed,
            'in_progress': total - completed,
            'completion_rate': completion_rate_q,
            'avg_completion_time': avg_completion_time
        })
    
    # ========== Productivity Metrics ==========
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    weekly_completed = Task.objects.filter(
        user=user,
        completed=True,
        completed_at__gte=week_ago
    ).count()
    
    monthly_completed = Task.objects.filter(
        user=user,
        completed=True,
        completed_at__gte=month_ago
    ).count()
    
    # Daily completion trend (last 7 days)
    daily_completion = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        count = Task.objects.filter(
            user=user,
            completed=True,
            completed_at__date=date
        ).count()
        daily_completion.append({
            'date': date.strftime('%a'),
            'count': count
        })
    
    # Weekly completion trend (last 4 weeks)
    weekly_trend = []
    for i in range(3, -1, -1):
        week_start = today - timedelta(days=(i * 7) + 6)
        week_end = today - timedelta(days=i * 7)
        count = Task.objects.filter(
            user=user,
            completed=True,
            completed_at__date__gte=week_start,
            completed_at__date__lte=week_end
        ).count()
        weekly_trend.append({
            'week': f'Week {4-i}',
            'count': count
        })
    
    # Calculate streak
    current_streak = 0
    check_date = today
    while True:
        day_completed = Task.objects.filter(
            user=user,
            completed=True,
            completed_at__date=check_date
        ).exists()
        if day_completed:
            current_streak += 1
            check_date -= timedelta(days=1)
        else:
            break
    
    # ========== Time-based Analytics ==========
    # Busiest day of the week
    weekday_counts = defaultdict(int)
    for task in Task.objects.filter(user=user, created_at__isnull=False):
        weekday = task.created_at.strftime('%A')
        weekday_counts[weekday] += 1
    
    busiest_day = max(weekday_counts.items(), key=lambda x: x[1]) if weekday_counts else ('N/A', 0)
    
    # Most productive time of day
    hour_counts = defaultdict(int)
    for task in Task.objects.filter(user=user, completed=True, completed_at__isnull=False):
        hour = task.completed_at.hour
        hour_counts[hour] += 1
    
    most_productive_hour = max(hour_counts.items(), key=lambda x: x[1]) if hour_counts else (12, 0)
    
    # Average time to complete tasks (in hours)
    completed_with_times = Task.objects.filter(
        user=user,
        completed=True,
        completed_at__isnull=False,
        created_at__isnull=False
    )
    avg_completion_time = None
    if completed_with_times.exists():
        time_diffs = []
        for task in completed_with_times:
            diff = (task.completed_at - task.created_at).total_seconds() / 3600
            time_diffs.append(diff)
        if time_diffs:
            avg_completion_time = sum(time_diffs) / len(time_diffs)
    
    # ========== Category/Tag Analysis ==========
    tag_stats = []
    user_tags = Tag.objects.filter(user=user)
    
    for tag in user_tags:
        tag_tasks = Task.objects.filter(user=user, tags=tag)
        total_tag = tag_tasks.count()
        completed_tag = tag_tasks.filter(completed=True).count()
        overdue_tag = tag_tasks.filter(
            completed=False,
            due_date__lt=today,
            archived=False
        ).count()
        completion_rate_tag = (completed_tag / total_tag * 100) if total_tag > 0 else 0
        
        tag_stats.append({
            'tag': tag,
            'total': total_tag,
            'completed': completed_tag,
            'overdue': overdue_tag,
            'completion_rate': completion_rate_tag
        })
    
    # Sort by total tasks (most used)
    tag_stats.sort(key=lambda x: x['total'], reverse=True)
    
    # ========== Recent Activity ==========
    recent_activities = ActivityLog.objects.filter(
        user=user
    ).select_related('task').order_by('-timestamp')[:10]
    
    # ========== Meeting Notes Stats ==========
    from .models import MeetingNote
    total_meeting_notes = MeetingNote.objects.filter(user=user).count()
    completed_meeting_notes = MeetingNote.objects.filter(
        user=user,
        status='completed'
    ).count()
    
    context = {
        # Task Overview
        'total_tasks': total_tasks,
        'completed_tasks': completed_tasks,
        'in_progress': in_progress,
        'overdue_tasks': overdue_tasks,
        'tasks_due_today': tasks_due_today,
        'tasks_due_tomorrow': tasks_due_tomorrow,
        'completion_rate': completion_rate,
        
        # Meeting Notes Overview
        'total_meeting_notes': total_meeting_notes,
        'completed_meeting_notes': completed_meeting_notes,
        
        # Quadrant Analysis
        'quadrant_stats': quadrant_stats,
        
        # Productivity Metrics
        'weekly_completed': weekly_completed,
        'monthly_completed': monthly_completed,
        'daily_completion': daily_completion,
        'weekly_trend': weekly_trend,
        'current_streak': current_streak,
        
        # Time-based Analytics
        'busiest_day': busiest_day,
        'most_productive_hour': most_productive_hour,
        'avg_completion_time': avg_completion_time,
        
        # Tag Analysis
        'tag_stats': tag_stats[:10],  # Top 10 tags
        
        # Recent Activity
        'recent_activities': recent_activities,
    }
    
    return render(request, 'todo/profile.html', context)


@login_required
def notification_settings(request):
    """Notification settings page for managing user preferences."""
    from .models import NotificationPreference
    
    # Get or create notification preferences for the user
    preferences, created = NotificationPreference.objects.get_or_create(user=request.user)
    
    context = {
        'preferences': preferences,
        'notification_types': [
            {'value': 'task_created', 'label': 'Task Created'},
            {'value': 'reminder', 'label': 'Reminders'},
            {'value': 'auto_shifted', 'label': 'Auto Shifted Tasks'},
            {'value': 'repeat_regenerated', 'label': 'Repeat Task Regenerated'},
            {'value': 'deadline_approaching', 'label': 'Deadline Approaching'},
            {'value': 'task_recreated', 'label': 'Task Recreated'},
            {'value': 'priority_changed', 'label': 'Priority Changed'},
            {'value': 'tag_added', 'label': 'Tag Added'},
            {'value': 'deadline_shifted', 'label': 'Deadline Shifted'},
        ]
    }
    
    return render(request, 'todo/notification_settings.html', context)


@login_required
def api_tags(request):
    """API endpoint to get all tags for the current user."""
    if not request.user.is_authenticated:
        return JsonResponse([], safe=False)
    
    tags = Tag.objects.filter(user=request.user).values('id', 'name', 'color').order_by('name')
    return JsonResponse(list(tags), safe=False)


def shared_meeting_note(request, token):
    """Public view for accessing shared meeting notes without authentication."""
    from .models import MeetingNote, MeetingNoteShareToken
    
    try:
        share_token = MeetingNoteShareToken.objects.get(token=token)
        
        # Verify token is valid
        if not share_token.is_valid():
            return render(request, 'todo/shared_note_expired.html', {
                'message': 'This sharing link has expired or been revoked.'
            }, status=403)
        
        meeting_note = share_token.meeting_note
        
        # Double-check sharing is allowed
        if meeting_note.is_confidential or not meeting_note.allow_sharing:
            return render(request, 'todo/shared_note_expired.html', {
                'message': 'Access to this note has been restricted.'
            }, status=403)
        
        context = {
            'meeting_note': meeting_note,
            'tags': meeting_note.tags.all(),
            'attachments': meeting_note.attachments.all(),
            'is_shared': True
        }
        return render(request, 'todo/shared_meeting_note.html', context)
    

    except MeetingNoteShareToken.DoesNotExist:
        return render(request, 'todo/shared_note_expired.html', {
            'message': 'The sharing link is invalid or has been removed.'
        }, status=404)


@login_required
def daily_plan(request):
    """View for the Daily Plan page."""
    return render(request, 'todo/daily_plan.html')

