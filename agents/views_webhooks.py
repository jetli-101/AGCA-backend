import logging
from functools import wraps
from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden
from django.utils.crypto import constant_time_compare
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from agents.models import AgentLog

logger = logging.getLogger(__name__)


def require_webhook_token(view):
    """Africa's Talking does not sign callbacks, so the callback URL carries a secret ?token=."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        token = settings.AT_WEBHOOK_TOKEN
        if not token or not constant_time_compare(request.GET.get('token', ''), token):
            return HttpResponseForbidden()
        return view(request, *args, **kwargs)
    return wrapper


@csrf_exempt
@require_POST
@require_webhook_token
def at_voice_callback(request):
    """Africa's Talking voice callback — handles incoming call events."""
    session_id = request.POST.get('sessionId', '')
    caller = request.POST.get('callerNumber', '')
    destination = request.POST.get('destinationNumber', '')
    is_active = request.POST.get('isActive', '0')

    logger.info(f'Voice callback: session={session_id} caller={caller} active={is_active}')

    if is_active == '1':
        response = '<?xml version="1.0" encoding="UTF-8"?>'
        response += '<Response>'
        response += '<Say voice="en-US-Standard-C">'
        response += 'Thank you for calling SmoothSurf Technologies. '
        response += 'We are an AI-powered digital solutions company. '
        response += 'A representative will get back to you shortly. '
        response += 'Goodbye.'
        response += '</Say>'
        response += '</Response>'
    else:
        response = '<?xml version="1.0" encoding="UTF-8"?>'
        response += '<Response><Reject/></Response>'

    logger.info(f'Voice call logged: {caller} -> {destination} (session: {session_id})')

    return HttpResponse(response, content_type='application/xml')


@csrf_exempt
@require_POST
@require_webhook_token
def at_voice_event(request):
    """Africa's Talking voice event notification."""
    session_id = request.POST.get('sessionId', '')
    call_duration = request.POST.get('durationInSeconds', '0')
    call_status = request.POST.get('callSessionState', '')

    logger.info(f'Voice event: session={session_id} status={call_status} duration={call_duration}s')
    return HttpResponse(status=200)


@csrf_exempt
@require_POST
@require_webhook_token
def at_sms_callback(request):
    """Africa's Talking SMS delivery callback."""
    msg_id = request.POST.get('id', '')
    sms_status = request.POST.get('status', '')
    phone = request.POST.get('phoneNumber', '')

    logger.info(f'SMS callback: id={msg_id} status={sms_status} phone={phone}')
    return HttpResponse(status=200)
