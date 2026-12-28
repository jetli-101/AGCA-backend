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


