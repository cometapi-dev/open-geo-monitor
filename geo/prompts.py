import hashlib
import json
import re
import unicodedata

from . import api
from .common import KINDS, MODELS, string
from .languages import TEMPLATES, code

STYLE = TEMPLATES['en']['style']


def brands(config):
    for field in ('brand', 'industry', 'scenario', 'language'):
        if not string(config.get(field)):
            raise ValueError(f'Missing or empty config field: {field}')
    rivals = config.get('competitors')
    if not isinstance(rivals, list) or not rivals:
        raise ValueError('Provide at least one competitor.')
    entries = [{'name': config['brand'], 'aliases': config.get('aliases', [])}, *rivals]
    result, used = {}, set()
    for item in entries:
        if isinstance(item, str):
            item = {'name': item}
        if not isinstance(item, dict) or not isinstance(item.get('aliases', []), list):
            raise ValueError('Expected a name and a list of aliases.')
        names = [item.get('name'), *item.get('aliases', [])]
        if not all(string(name) and name == name.strip() for name in names):
            raise ValueError('Check names and aliases for empty values or extra spaces.')
        normalized = {normalize(name) for name in names}
        if used & normalized or '' in normalized:
            raise ValueError('Each alias must uniquely identify one brand.')
        used.update(normalized)
        result[names[0]] = names
    return result


def normalize(text):
    text = unicodedata.normalize('NFKC', text).casefold()
    return ''.join(ch for ch in text if unicodedata.category(ch) != 'Cf')


def alias_pattern(names):
    terms = sorted(set(names), key=len, reverse=True)
    # Han text has no spaces between words. Treat adjacent Han characters as
    # potential boundaries, while still rejecting e.g. AcmePlus for Acme.
    word = r'[^\W\u3400-\u9fff\uf900-\ufaff]'
    return re.compile(f'(?<!{word})(?:' + '|'.join(re.escape(n).replace(r'\ ', r'\s+') for n in terms)
                      + f')(?!{word})', re.I)


def digest(prompts):
    raw = json.dumps(prompts, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def validate(prompts, names):
    if not isinstance(prompts, list) or not prompts:
        raise ValueError('Expected a non-empty prompts list.')
    patterns = [alias_pattern([normalize(a) for a in aliases]) for aliases in names.values()]
    ids, questions = set(), set()
    for p in prompts:
        if not isinstance(p, dict) or not string(p.get('id')) or p.get('kind') not in KINDS or not string(p.get('text')):
            raise ValueError('Every prompt needs id, kind (unbranded or branded) and text.')
        text = normalize(p['text'].strip())
        if p['id'] in ids or text in questions:
            raise ValueError('Duplicate prompt ID or question.')
        ids.add(p['id'])
        questions.add(text)
        hits = [pattern.search(text) for pattern in patterns]
        if p['kind'] == 'unbranded' and any(hits):
            raise ValueError('Brand leakage in an unbranded prompt. Check names, aliases and competitors.')
        if p['kind'] == 'branded' and not (hits[0] and any(hits[1:])):
            raise ValueError('A branded comparison must name the target and a competitor.')
    # Always recompute after edits; never trust a hash supplied by the editor.
    return {'prompt_set_hash': digest(prompts), 'prompts': prompts}


def build(config, full=False):
    names = brands(config)
    field, task = config['industry'], config['scenario']
    comparison = ' vs '.join(names)
    lang = code(config['language'])
    templates = TEMPLATES.get(lang, TEMPLATES['en'])
    answer = templates['answer'] if lang in TEMPLATES else f"Answer in {config['language']}."
    prompts = []
    for kind, quick in zip(KINDS, (4, 2)):
        for i, template in enumerate(templates[kind][:None if full else quick], 1):
            question = template.format(field=field, task=task, comparison=comparison)
            prompts.append({'id': f'{kind[0].upper()}{i}', 'kind': kind,
                            'text': f"{question} {answer} {templates['style']}"})
    return validate(prompts, names)


def rewrite(prompt_set, config, options):
    prompts = prompt_set['prompts']
    style = TEMPLATES.get(code(config['language']), TEMPLATES['en'])['style']
    originals = [p['text'].removesuffix(' ' + style) for p in prompts if p['kind'] == 'unbranded']
    instruction = ('Rewrite each buyer question naturally in the requested language. Preserve the intent and '
                   'answer language. Do not name brands, vendors or products. Return only a JSON array '
                   'of strings in order, with no markdown. Input: ' + json.dumps(originals, ensure_ascii=False))
    result = api.request(MODELS[0], instruction, options)
    if result['status'] != 'valid':
        raise ValueError('Prompt generation failed: ' + (result['error'] or result['status']))
    answers = json.loads(result['answer'])
    if not isinstance(answers, list) or len(answers) != len(originals) or not all(map(string, answers)):
        raise ValueError('AI returned the wrong number of questions.')
    replacements = (text.strip() + ' ' + style for text in answers)
    revised = [dict(p, text=next(replacements)) if p['kind'] == 'unbranded' else p for p in prompts]
    checked = validate(revised, brands(config))
    checked['generation'] = {k: v for k, v in result.items() if k != 'answer'}
    return checked
