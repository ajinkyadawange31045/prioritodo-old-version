from django.views.decorators.http import require_POST
from django.contrib.sites.shortcuts import get_current_site
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.http import JsonResponse

@login_required
@require_POST
def share_meeting_note_api(request, note_id):
    """Generate or retrieve a share token for a meeting note."""
    from .models import MeetingNote, MeetingNoteShareToken

    note = get_object_or_404(MeetingNote, id=note_id, user=request.user)
    
    if not note.allow_sharing:
        return JsonResponse({'error': 'Sharing is disabled for this note'}, status=403)

    # Get active token or generate new one
    token_obj = note.share_tokens.filter(is_active=True, expires_at__isnull=True).first()
    
    if not token_obj:
        token = MeetingNoteShareToken.generate_token()
        token_obj = MeetingNoteShareToken.objects.create(
            meeting_note=note,
            token=token,
            created_by=request.user
        )
    
    # Build absolute URL
    from django.urls import reverse
    
    relative_url = reverse('todo:shared_meeting_note', args=[token_obj.token])
    share_url = request.build_absolute_uri(relative_url)
    
    return JsonResponse({
        'token': token_obj.token,
        'share_url': share_url
    })
