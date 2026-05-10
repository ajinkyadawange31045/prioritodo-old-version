from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api import (
    TaskViewSet, TagViewSet, SubtaskViewSet, AttachmentViewSet, ActivityLogViewSet,
    NotificationViewSet, NotificationPreferenceViewSet,
    MeetingNoteViewSet, MeetingTagViewSet, MeetingAttachmentViewSet, DailyPlanViewSet
)
from . import views
from . import views_cron
from django.conf import settings
from django.conf.urls.static import static

router = DefaultRouter()
router.register(r'tasks', TaskViewSet, basename='task')
router.register(r'tags', TagViewSet, basename='tag')
router.register(r'subtasks', SubtaskViewSet, basename='subtask')
router.register(r'attachments', AttachmentViewSet, basename='attachment')
router.register(r'activity-logs', ActivityLogViewSet, basename='activity-log')
router.register(r'notifications', NotificationViewSet, basename='notification')
router.register(r'notification-preferences', NotificationPreferenceViewSet, basename='notification-preference')
router.register(r'meeting-notes', MeetingNoteViewSet, basename='meeting-note')
router.register(r'meeting-tags', MeetingTagViewSet, basename='meeting-tag')
router.register(r'meeting-attachments', MeetingAttachmentViewSet, basename='meeting-attachment')
router.register(r'daily-plans', DailyPlanViewSet, basename='daily-plan')

app_name = 'todo'

urlpatterns = [
    path('api/', include(router.urls)),
    path('api/tags/', views.api_tags, name='api_tags'),
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('logout/', views.CustomLogoutView.as_view(), name='logout'),
    path('', views.index, name='index'),
    path('quadrant/<str:quadrant>/', views.quadrant_detail, name='quadrant_detail'),
    path('completed/', views.completed_tasks, name='completed_tasks'),
    path('deadline-wise/', views.deadline_wise_tasks, name='deadline_wise'),
    path('profile/', views.profile_view, name='profile'),
    path('notifications/settings/', views.notification_settings, name='notification_settings'),
    path('daily-plan/', views.daily_plan, name='daily_plan'),
    
    # Cron-job.org integration endpoints (accept both with and without trailing slash)
    path('trigger-reminders/<str:secret_key>/', views_cron.trigger_reminders, name='trigger_reminders'),
    path('trigger-reminders/<str:secret_key>', views_cron.trigger_reminders, name='trigger_reminders_no_slash'),
    path('cron-status/', views_cron.cron_status, name='cron_status'),
    path('cron-status', views_cron.cron_status, name='cron_status_no_slash'),
    path('cron-health/', views_cron.cron_health_check, name='cron_health'),
    path('cron-health', views_cron.cron_health_check, name='cron_health_no_slash'),
    
    # Shared meeting notes (public access)
    path('api/meeting-notes/<uuid:note_id>/share/', views.share_meeting_note_api, name='share_meeting_note_api'),
    path('shared/meeting/<str:token>/', views.shared_meeting_note, name='shared_meeting_note'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
def read_file(file_path):
    """Utility function to read file content"""
    try:
        with open(file_path, 'r', encoding='utf-8') as file:
            return file.read()
    except Exception as e:
        print(f"Error reading file {file_path}: {e}")
        return None