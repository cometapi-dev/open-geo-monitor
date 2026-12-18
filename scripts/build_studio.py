"""Compile a standalone, offline-capable Studio with no client libraries."""
import base64
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo import api, classify, diff, report
from geo.common import MAX_TOKENS, MODELS, ROOT, load, save
from geo.languages import LANGUAGES, TEMPLATES


def compile_studio():
    web = ROOT / 'web'
    copy = load(web / 'copy.json')
    copy.update(load(web / 'workspace.json'))
    if any(len(values) != len(LANGUAGES) for values in copy.values()):
        raise ValueError('Every UI message needs all four languages.')
    recorded = load(ROOT / 'examples/measured-snapshot.json')
    diff.index(recorded)
    rules = {name: getattr(classify, name).pattern for name in (
        'CLAIM', 'UNCERTAIN', 'NEG_BEFORE', 'NEG_AFTER', 'POS_BEFORE', 'POS_AFTER')}
    rules['REFUSAL'] = api.REFUSAL.pattern
    # JavaScript's \b only understands ASCII. Expand it to a Unicode word edge.
    word = r'[\p{L}\p{N}_]'
    edge = f'(?:(?<!{word})(?={word})|(?<={word})(?!{word}))'
    styles = report.CSS + (web / 'report.css').read_text(encoding='utf-8')
    samples = ROOT / '03-weekly-diff/samples'
    presets = load(web / 'preset.json')
    for language in presets.values():
        # The recorded December study used the original, ambiguous gateway wording.
        language['unbranded'][3] = language.pop('reliability')
    data = dict(copy=copy, languages=LANGUAGES, templates=TEMPLATES, example=recorded,
                preset=presets, pair=[load(samples / f'{k}_snapshot.json') for k in ('old','new')],
                styles=styles, models=MODELS, maxTokens=MAX_TOKENS, endpoint=api.ENDPOINT,
                version='studio-2.0.1', labels=classify.LABELS,
                rules={k: v.replace(r'\b', edge) for k, v in rules.items()})
    embedded = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', r'\u003c')
    script = (web / 'studio.js').read_text(encoding='utf-8')
    for name in ('workspace', 'insights'):
        script = script.replace(f'/* {name} */', (web / f'{name}.js').read_text(encoding='utf-8'))
    script = script.replace('__DATA__', embedded)
    checksum = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    return ((web / 'studio.html').read_text(encoding='utf-8').replace('__HASH__', checksum)
            .replace('__REPORT_CSS__', styles).replace('__SCRIPT__', script))


if __name__ == '__main__':
    save(ROOT / 'Studio.html', compile_studio())
