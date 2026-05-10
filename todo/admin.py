from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Task, Tag, Subtask, Attachment, ActivityLog, Notification, NotificationPreference,
    MeetingNote, MeetingTag, MeetingAttachment, MeetingNoteVersion
)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'color_display', 'user', 'created_at']
    list_filter = ['created_at', 'user']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at']

    def color_display(self, obj):
        return format_html(
            '<span style="background-color: {}; padding: 3px 10px; border-radius: 3px; color: white;">{}</span>',
            obj.color,
            obj.color
        )
    color_display.short_description = 'Color'


class SubtaskInline(admin.TabularInline):
    model = Subtask
    extra = 1
    fields = ['title', 'completed', 'order']


class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 1
    fields = ['name', 'file', 'created_at']
    readonly_fields = ['created_at']


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'quadrant_display', 'user', 'due_date', 'completed', 'created_at']
    list_filter = ['quadrant', 'completed', 'archived', 'created_at', 'user']
    search_fields = ['title', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at']
    inlines = [SubtaskInline, AttachmentInline]
    # filter_horizontal = ['tags']
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'title', 'description', 'quadrant')
        }),
        ('Organization', {
            'fields': ('tags', 'order')
        }),
        ('Scheduling', {
            'fields': ('due_date', 'due_time', 'repeat', 'repeat_rule', 'reminder')
        }),
        ('Status', {
            'fields': ('completed', 'completed_at', 'is_read', 'archived')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def quadrant_display(self, obj):
        colors = {
            'IU': '#FDECEC',
            'IN': '#DFF6E9',
            'UI': '#FFF2D9',
            'NN': '#E6EEF0',
        }
        return format_html(
            '<span style="background-color: {}; padding: 3px 10px; border-radius: 3px;">{}</span>',
            colors.get(obj.quadrant, '#ccc'),
            obj.get_quadrant_display()
        )
    quadrant_display.short_description = 'Quadrant'


@admin.register(Subtask)
class SubtaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'task', 'completed', 'order', 'created_at']
    list_filter = ['completed', 'created_at']
    search_fields = ['title', 'task__title']
    readonly_fields = ['id', 'created_at']


@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'task', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'task__title']
    readonly_fields = ['id', 'created_at']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['action', 'user', 'task', 'timestamp']
    list_filter = ['action', 'timestamp', 'user']
    search_fields = ['task__title']
    readonly_fields = ['id', 'timestamp']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at', 'user']
    search_fields = ['title', 'message', 'task__title']
    readonly_fields = ['id', 'created_at']
    
    def has_add_permission(self, request):
        return False


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = ['user', 'email_notifications', 'browser_notifications', 'sound_enabled', 'do_not_disturb', 'updated_at']
    list_filter = ['email_notifications', 'browser_notifications', 'sound_enabled', 'do_not_disturb', 'updated_at']
    search_fields = ['user__username', 'user__email']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('User', {
            'fields': ('user',)
        }),
        ('General Settings', {
            'fields': ('email_notifications', 'browser_notifications', 'sound_enabled')
        }),
        ('Do Not Disturb', {
            'fields': ('do_not_disturb', 'dnd_start_time', 'dnd_end_time')
        }),
        ('Type Preferences', {
            'fields': ('type_preferences',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


from django.contrib import admin
from .models import (
    MeetingNote, MeetingTag, MeetingAttachment, MeetingNoteVersion
)

class MeetingNoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'meeting_date', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['title']
    readonly_fields = ['id', 'created_at', 'updated_at']
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'title')
        }),
        ('Organization', {
            'fields': ('tags', )
        }),
        ('Scheduling', {
            'fields': ('meeting_date', 'meeting_time')
        }),
        ('Status', {
            'fields': ('status')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(MeetingTag)
class MeetingTagAdmin(admin.ModelAdmin):
    list_display = ['name', 'category_display', 'user', 'created_at']
    list_filter = ['created_at', 'user']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at']

    def category_display(self, obj):
        return obj.get_category_display()
    category_display.short_description = 'Category'

@admin.register(MeetingAttachment)
class MeetingAttachmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'meeting_note', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'meeting_note__title']
    readonly_fields = ['id', 'created_at']

@admin.register(MeetingNoteVersion)
class MeetingNoteVersionAdmin(admin.ModelAdmin):
    list_display = ['content', 'changed_by', 'change_summary', 'created_at']
    list_filter = ['created_at']
    search_fields = ['content']
    readonly_fields = ['id', 'created_at']
