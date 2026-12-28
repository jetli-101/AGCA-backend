import logging
from django.conf import settings

logger = logging.getLogger(__name__)

_at_initialized = False
_sms = None
_voice = None


def _init_at():
    global _at_initialized, _sms, _voice
    if _at_initialized:
        return
    try:
        import africastalking
        africastalking.initialize(settings.AT_USERNAME, settings.AT_API_KEY)
        _sms = africastalking.SMS
        _voice = africastalking.Voice
        _at_initialized = True
        logger.info('Africa\'s Talking initialized')
    except Exception as e:
        logger.error(f'Failed to initialize Africa\'s Talking: {e}')


def send_sms(to: str, message: str) -> dict:
    _init_at()
    if not _sms:
        logger.warning('SMS service not available')
        return {'status': 'error', 'message': 'SMS service not configured'}
    try:
        response = _sms.send(message, [to], sender_id=settings.AT_SENDER_ID)
        logger.info(f'SMS sent to {to}: {response}')
        return {'status': 'success', 'response': str(response)}
    except Exception as e:
        logger.error(f'SMS failed to {to}: {e}')
        return {'status': 'error', 'message': str(e)}


def make_call(to: str, callback_url: str = '') -> dict:
    _init_at()
    if not _voice:
        logger.warning('Voice service not available')
        return {'status': 'error', 'message': 'Voice service not configured'}
    try:
        caller = settings.AT_VOICE_PHONE
        if not caller:
            return {'status': 'error', 'message': 'No voice phone number configured'}
        response = _voice.call(caller, [to])
        logger.info(f'Call initiated to {to}: {response}')
        return {'status': 'success', 'response': str(response)}
    except Exception as e:
        logger.error(f'Call failed to {to}: {e}')
        return {'status': 'error', 'message': str(e)}


def send_email(to: str, subject: str, body: str, html_body: str = '') -> dict:
    from django.core.mail import send_mail, EmailMultiAlternatives
    try:
        if html_body:
            msg = EmailMultiAlternatives(subject, body, settings.DEFAULT_FROM_EMAIL, [to])
            msg.attach_alternative(html_body, 'text/html')
            msg.send()
        else:
            send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [to])
        logger.info(f'Email sent to {to}: {subject}')
        return {'status': 'success'}
    except Exception as e:
        logger.error(f'Email failed to {to}: {e}')
        return {'status': 'error', 'message': str(e)}
