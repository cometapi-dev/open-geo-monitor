import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / '01-prompt-builder/samples/supabase-vs-firebase.json'
MODELS = ('gpt-6.2-sol', 'grok-4.7')
MAX_TOKENS = 1200
KEY_NAMES = ('COMETAPI_API_KEY', 'COMETAPI_KEY')
KINDS = ('unbranded', 'branded')
KEY_PATTERN = re.compile(r'(?i)\b(?:sk-[\w-]{10,}|(?:gh[pousr]_|github_pat_)[\w-]{12,}|AIza[\w-]{30,})')


def environment_keys():
    return [value for name in KEY_NAMES if (value := os.environ.get(name, '').strip())]


def redact(text):
    for key in sorted(environment_keys(), key=len, reverse=True):
        text = text.replace(key, '[REDACTED]')
    text = KEY_PATTERN.sub('[REDACTED]', text)
    return re.sub(r'(?i)\bbearer\s+[^\s"\'<>]+', 'Bearer [REDACTED]', text)


def clean(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {redact(k): clean(v) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(item) for item in value]
    return value


def load(path):
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError('Expected a JSON object.')
    if clean(data) != data:
        raise ValueError('Remove credentials from the input file.')
    return data


def save(path, data):
    path = Path(path)
    if not isinstance(data, str):
        data = json.dumps(clean(data), indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(redact(data), encoding='utf-8', newline='\n')


def string(value):
    return isinstance(value, str) and bool(value.strip())
