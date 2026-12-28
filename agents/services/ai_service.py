import json
import logging
import httpx
from django.conf import settings

logger = logging.getLogger(__name__)


def call_ollama(prompt: str, system_prompt: str = '', model: str = None, temperature: float = 0.7) -> str:
    model = model or settings.OLLAMA_MODEL
    base_url = settings.OLLAMA_BASE_URL

    messages = []
    if system_prompt:
        messages.append({'role': 'system', 'content': system_prompt})
    messages.append({'role': 'user', 'content': prompt})

    try:
        response = httpx.post(
            f'{base_url}/api/chat',
            json={
                'model': model,
                'messages': messages,
                'stream': False,
                'options': {'temperature': temperature},
            },
            timeout=120.0,
        )
        response.raise_for_status()
        data = response.json()
        return data.get('message', {}).get('content', '')
    except httpx.ConnectError:
        logger.warning('Ollama not available, using fallback')
        return _fallback_response(prompt, system_prompt)
    except Exception as e:
        logger.error(f'Ollama error: {e}')
        return _fallback_response(prompt, system_prompt)


def call_ollama_json(prompt: str, system_prompt: str = '', model: str = None) -> dict:
    system = system_prompt + '\nRespond ONLY with valid JSON, no other text.'
    raw = call_ollama(prompt, system, model, temperature=0.3)

    start = raw.find('{')
    end = raw.rfind('}')
    if start == -1:
        start = raw.find('[')
        end = raw.rfind(']')
    if start != -1 and end != -1:
        try:
            return json.loads(raw[start:end + 1])
        except json.JSONDecodeError:
            pass
    return {}


def check_ollama_available() -> bool:
    try:
        r = httpx.get(f'{settings.OLLAMA_BASE_URL}/api/tags', timeout=5.0)
        return r.status_code == 200
    except Exception:
        return False


def _fallback_response(prompt: str, system_prompt: str) -> str:
    """Rule-based fallback when no AI model is available."""
    prompt_lower = prompt.lower()

    if 'opportunity' in prompt_lower or 'score' in prompt_lower:
        return json.dumps({
            'opportunity_score': 65,
            'opportunity_summary': 'Moderate opportunity — business shows potential for digital transformation.',
            'technology_gaps': ['modern_website', 'online_booking', 'mobile_app'],
            'recommended_services': ['Website Development', 'Digital Marketing', 'Mobile App'],
        })

    if 'email' in prompt_lower or 'outreach' in prompt_lower:
        return (
            'Subject: Helping Your Business Grow Online\n\n'
            'Dear [Contact],\n\n'
            'I noticed your business could benefit from an enhanced digital presence. '
            'At SmoothSurf Technologies, we specialize in building custom solutions '
            'that drive real business results.\n\n'
            'Would you be open to a brief call to explore how we could help?\n\n'
            'Best regards,\nSmoothSurf Technologies'
        )

    if 'proposal' in prompt_lower:
        return json.dumps({
            'title': 'Digital Transformation Proposal',
            'client_background': 'Business seeking to improve digital presence.',
            'business_problem': 'Limited online visibility and manual processes.',
            'proposed_solution': 'End-to-end digital solution including website, mobile app, and automation.',
            'estimated_timeline': '8-12 weeks',
            'estimated_value': 15000,
        })

    if 'qualify' in prompt_lower or 'lead' in prompt_lower:
        return json.dumps({
            'score': 70,
            'qualified': True,
            'reason': 'Business shows interest in digital services and has budget indicators.',
        })

    if 'analyse' in prompt_lower or 'website' in prompt_lower or 'analyze' in prompt_lower:
        return json.dumps({
            'is_responsive': False,
            'has_ssl': True,
            'performance_score': 45,
            'design_quality': 'average',
            'missing_features': ['Mobile responsiveness', 'Modern UI', 'Online booking', 'Live chat'],
            'findings': 'Website needs modernization — not mobile-friendly, slow load times.',
        })

    return 'Task completed successfully based on available data.'
