from collections import Counter

from .api import INVALID
from .classify import ABSENT, LABELS
from .common import KINDS, save
from .prompts import digest, validate
from .report import CAUTION, h, md, md_table, page, rate, scores, table

FIELDS = ('prompt_set_hash', 'models', 'runs', 'classifier_version', 'brands', 'target', 'max_tokens', 'demo')
ADDED = 'Target newly mentioned'
CHANGED = 'Target no longer mentioned; competitor newly mentioned'
NEITHER = 'Neither mentioned in the new answer'
DEMO_DIFF = 'Two-week comparison layout example · Synthetic data only · Not measured changes'


def index(snapshot):
    prompts = snapshot['prompts']
    if digest(prompts) != snapshot['prompt_set_hash']:
        raise ValueError('Snapshot prompt_set_hash does not match its questions.')
    validate(prompts, snapshot['brands'])
    kinds = {p['id']: p['kind'] for p in prompts}
    rows = {}
    for record in snapshot['records']:
        key = record['prompt_id'], record['model'], record['run']
        if (key in rows or kinds.get(key[0]) != record['kind'] or key[1] not in snapshot['models']
                or not 1 <= key[2] <= snapshot['runs'] or record['status'] not in ('valid', *INVALID)):
            raise ValueError('Invalid snapshot record or duplicate sampling slot.')
        if record['status'] == 'valid':
            for name in snapshot['brands']:
                if record['assessments'][name]['label'] not in LABELS:
                    raise ValueError('Unknown assessment label.')
        rows[key] = record
    if len(rows) != len(prompts) * len(snapshot['models']) * snapshot['runs']:
        raise ValueError('Incomplete snapshot. Missing sampling slots.')
    return rows


def present(record):
    return {name for name, item in record['assessments'].items() if item['label'] != ABSENT}


def movement(before, after, target):
    if target in after - before:
        return ADDED
    if not after:
        return NEITHER
    if target in before - after:
        return CHANGED if after - before else 'Target no longer mentioned; competitor already present'
    return 'Target still mentioned' if target in after else 'Competitor only in the new answer'


def paired(old, new):
    previous, current = index(old), index(new)
    counts, changes, removed = Counter(), [], Counter()
    for key, now in current.items():
        then = previous[key]
        group = now['kind'], now['model']
        if then['status'] != 'valid' or now['status'] != 'valid':
            removed[group] += 1
            continue
        before, after = present(then), present(now)
        counts[group] += 1
        for name in new['brands']:
            counts[group, name, 'old'] += name in before
            counts[group, name, 'new'] += name in after
        changes.append([now['kind'].title(), key[0], key[1], key[2], ', '.join(sorted(before)) or '—',
                        ', '.join(sorted(after)) or '—', movement(before, after, new['target'])])
    rows = []
    for kind in KINDS:
        for model in new['models']:
            group = kind, model
            n = counts[group]
            for name in new['brands']:
                a, b = counts[group, name, 'old'], counts[group, name, 'new']
                rows.append([kind.title(), model, name, rate(a, n), rate(b, n),
                             f'{(b-a)*100/n:+.0f} pp' if n else 'N/A', removed[group]])
    yield ('Paired mention rates', ['Type', 'Model', 'Brand', 'Old', 'New', 'Change', 'Excluded pairs'], rows)
    yield ('Answer pairs', ['Type', 'ID', 'Model', 'Run', 'Old mentions', 'New mentions', 'Observation'], changes)
    yield ('Question key', ['ID', 'Question'], [[p['id'], p['text']] for p in new['prompts']])


def check_design(old, new, allow_mismatch=False, pending_ai=False):
    mismatch = [f for f in FIELDS if not (pending_ai and f == 'prompt_set_hash') and old[f] != new[f]]
    if 'records' in new and not mismatch:
        old_rows = index(old)
        new_rows = index(new)
        if any(not row.get('actual_model') or row['actual_model'] != old_rows[key].get('actual_model')
               for key, row in new_rows.items() if row['status'] == old_rows[key]['status'] == 'valid'):
            mismatch.append('actual_model')
        if old.get('language', 'en') != new.get('language', 'en'):
            mismatch.append('language')
        def reviewed(snapshot):
            return any('original_label' in item for record in snapshot['records']
                       for item in record['assessments'].values())
        if reviewed(old) != reviewed(new):
            mismatch.append('manual review')
    if mismatch and not allow_mismatch:
        raise ValueError('Incompatible snapshots: ' + ', '.join(mismatch) + '. No trend comparison.')
    return mismatch


def compare(old, new, directory, allow_mismatch=False):
    mismatch = check_design(old, new, allow_mismatch)
    demo = old['demo'] or new['demo']
    stamp = f"{old['created_utc']} → {new['created_utc']}"
    if mismatch:
        title = 'Non-strict comparison'
        note = 'WARNING: mismatched ' + ', '.join(mismatch) + '. Independent samples only. No trend comparison.'
        sections = []
        for period, snapshot in [('Old', old), ('New', new)]:
            index(snapshot)
            for kind in KINDS:
                sections.append((period + ' · ' + kind.title(), ['Model', 'Brand', 'Mention rate'],
                                 [row[:3] for row in scores(snapshot, kind)]))
    else:
        title = f"{new['target']} · Weekly visibility"
        note = ('Only pairs valid in both snapshots count. Matched by question, requested model and run number. '
                'Changes are percentage points (pp), not evidence of causation.')
        sections = paired(old, new)
    html = f'<p class="demo">{h(note)}</p>'
    markdown = [f'# {md(title)}', md(stamp), '**' + md(note) + '**', CAUTION]
    if demo:
        markdown.insert(1, '**' + DEMO_DIFF + '**')
    for heading, headers, rows in sections:
        html += '<h2>' + h(heading) + '</h2>' + table(headers, rows)
        markdown.extend(['## ' + md(heading), md_table(headers, rows)])
    save(directory / 'diff.md', '\n\n'.join(markdown) + '\n')
    save(directory / 'diff.html', page(title, stamp, html, demo, DEMO_DIFF))
