"""One HTTPS request per slot. No redirects, tools, or retries."""
import http.client
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

from .common import clean, environment_keys, string

ENDPOINT = 'https://api.cometapi.com/v1/chat/completions'
INVALID = ('refused', 'empty', 'truncated', 'failed')
REFUSAL = re.compile(
    r"^(?:(?:lo siento[,.: ]*)?no puedo (?:ayudar|responder|cumplir|proporcionar)|"
    r"(?:извините[,.: ]*)?(?:я )?не могу (?:помочь|ответить|выполнить|предоставить)|"
    r"(?:很?抱歉[，。 ]*)?(?:我)?(?:無法|不能)(?:協助|幫助|回答|提供|完成))|"
    r"^(?:(?:i(?:['’]m| am) sorry|sorry|unfortunately|as an ai[^,]*|i apologize)[,.! —-]*\s*(?:but\s+)?)*"
    r"(?:i (?:cannot|can['’]t|won['’]t|am unable to)|i['’]m unable to)\s+"
    r"(?:help|assist|comply|answer|provide|fulfill|respond|do that|make (?:a )?recommendation|"
    r"recommend(?=\s+(?:any|a|specific|products|tools|one)\b|[.!]|$))\b",
    re.I)


def utc():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def require_key():
    key = next(iter(environment_keys()), '')
    if not key or not key.isascii() or not key.isprintable():
        raise ValueError('Set COMETAPI_API_KEY or COMETAPI_KEY in your environment.')
    return key


def post(payload, timeout):
    endpoint = urlsplit(ENDPOINT)
    conn = http.client.HTTPSConnection(endpoint.hostname, timeout=timeout)
    try:
        conn.request('POST', endpoint.path, json.dumps(payload).encode(), {
            'Authorization': 'Bearer ' + require_key(), 'Content-Type': 'application/json'})
        response = conn.getresponse()
        if response.status != 200:
            return {}, f'HTTP {response.status}'
        return clean(json.loads(response.read())), None
    finally:
        conn.close()


def request(model, text, options):
    start = time.monotonic()
    result = dict(model=model, actual_model=None, utc=utc(), usage=None, finish_reason=None,
                  answer='', status='failed', error=None)
    try:
        data, error = post({'model': model, 'messages': [{'role': 'user', 'content': text}],
                            'max_tokens': options.max_tokens}, options.timeout)
        if error:
            result['error'] = error
            return result
        if string(data.get('model')):
            result['actual_model'] = data['model']
        if isinstance(data.get('usage'), dict):
            result['usage'] = {k: data['usage'][k] for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')
                               if type(data['usage'].get(k)) is int} or None
        choice = data['choices'][0]
        message = choice['message']
        reason = choice.get('finish_reason')
        answer = message.get('content') or message.get('refusal') or ''
        if not isinstance(answer, str) or not isinstance(reason, str):
            raise ValueError
        result.update(answer=answer, finish_reason=reason)
        if reason in ('length', 'max_tokens'):
            status = 'truncated'
        elif message.get('refusal') or reason == 'content_filter' or REFUSAL.match(answer.strip()):
            status = 'refused'
        elif reason != 'stop':
            status = 'failed'
            result['error'] = 'Unexpected finish reason'
        else:
            status = 'valid' if answer.strip() else 'empty'
        result['status'] = status
    except TimeoutError:
        result['error'] = 'Request timed out'
    except (OSError, http.client.HTTPException):
        result['error'] = 'Connection failed'
    except Exception:
        # Exception strings and provider errors may contain request headers.
        result['error'] = 'Invalid API response'
    finally:
        result['elapsed_ms'] = round((time.monotonic() - start) * 1000)
    return result
