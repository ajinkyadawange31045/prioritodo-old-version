"""
Cron-job.org Integration Views
Handles external cron service requests to trigger reminder checks
"""
import hashlib
import hmac
import logging
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.core.management import call_command
from io import StringIO

logger = logging.getLogger(__name__)


def generate_secret_hash(secret_key):
    """Generate a hash for the secret key to use in cron-job.org"""
    return hashlib.sha256(secret_key.encode()).hexdigest()


@csrf_exempt
@require_http_methods(["POST", "GET"])
def trigger_reminders(request, secret_key):
    """
    External endpoint for cron-job.org to trigger reminder checks
    
    URL: https://prioritodo.pythonanywhere.com/trigger-reminders/<secret-key>/
    
    Args:
        secret_key: A secret key passed in the URL for authentication
        
    Returns:
        JSON response with status and number of notifications created
    """
    
    # Get the expected secret key from settings
    CRON_SECRET = getattr(settings, 'CRON_SECRET_KEY', None)
    
    # If secret key not configured, log and return error
    if not CRON_SECRET:
        logger.error("CRON_SECRET_KEY not configured in settings or environment!")
        return JsonResponse({
            'status': 'error',
            'message': 'Server error: CRON_SECRET_KEY not configured'
        }, status=500)
    
    # Simple string comparison (constant time would be better in production)
    if secret_key != CRON_SECRET:
        logger.warning(f"Unauthorized cron attempt with invalid secret: {secret_key} (expected: {CRON_SECRET[:10]}...)")
        return JsonResponse({
            'status': 'error',
            'message': 'Unauthorized: Invalid secret key'
        }, status=401)
    
    try:
        # Capture output from management command
        output = StringIO()
        
        # Run the check_reminders management command
        call_command('check_reminders', stdout=output)
        
        command_output = output.getvalue()
        logger.info(f"Cron job executed successfully. Output: {command_output}")
        
        return JsonResponse({
            'status': 'success',
            'message': 'Reminder check completed',
            'output': command_output,
            'timestamp': __import__('django.utils.timezone', fromlist=['now']).now().isoformat()
        }, status=200)
        
    except Exception as e:
        logger.error(f"Error executing cron job: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': f'Error executing reminder check: {str(e)}'
        }, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def cron_status(request):
    """
    Status endpoint to check if cron is properly configured
    Useful for testing without triggering the full check_reminders
    """
    return JsonResponse({
        'status': 'ok',
        'service': 'prioritodo-cron',
        'version': '1.0',
        'endpoints': {
            'trigger': '/trigger-reminders/<secret-key>/',
            'status': '/cron-status/'
        }
    }, status=200)


@csrf_exempt
@require_http_methods(["GET"])
def cron_health_check(request):
    """
    Simple health check endpoint for monitoring
    Returns 200 if service is running
    """
    return JsonResponse({'status': 'healthy'}, status=200)
