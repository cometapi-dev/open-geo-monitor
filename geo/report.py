from collections import Counter
from html import escape

from .api import INVALID
from .classify import ABSENT, LABELS
from .common import KINDS, save

FOOTER = 'https://www.cometapi.com/quickstart/?utm_source=github&utm_medium=oss_owned&utm_campaign=geo-spy&utm_content=report_footer'
PAGES_KEY = 'https://www.cometapi.com/quickstart/?utm_source=github&utm_medium=oss_owned&utm_campaign=geo-spy&utm_content=pages_get_key'
REPO = 'https://github.com/cometapi-dev/open-geo-monitor'
CAUTION = 'Model responses are random. A single change is not a trend. Measures API responses, not consumer search rankings.'
DEMO = 'Illustrative demo · Synthetic answers and metadata · No API measurements'
CSS = '''
*{box-sizing:border-box}body{margin:0;background:#f5f5f7;color:#17191e;font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;overflow-wrap:anywhere}
main,footer{width:min(1120px,92%);margin:auto}header,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header,footer{padding:30px 0;color:#555961;font-weight:600}header b{letter-spacing:.16em;font-size:12px;color:#1762cb}
h1,h2,h3,p{margin:0 0 12px}h1{font-size:clamp(38px,6vw,76px);letter-spacing:-.055em;line-height:1.06;margin:28px 0 16px}
h2{letter-spacing:-.035em;font-size:27px;margin:36px 0 14px}h3{font-size:17px}small,.muted,footer{font-size:14px;color:#585e68}
.notice,.demo{padding:14px 18px;border-radius:16px;background:#e5efff;color:#154987;margin:18px 0}.demo{background:#fff0cd;color:#744600;font-weight:600}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:16px}
article,details,.sheet{background:white;border-radius:22px;box-shadow:0 4px 18px #20376b07;border:1px solid #e8e9ed}
article{padding:24px}article strong{font-size:48px;letter-spacing:-.05em;line-height:1.2}article h3{color:#1557ae}
details{margin-bottom:12px;padding:18px 22px}.metric{margin-top:16px}.metric .row{gap:6px}.metric strong{font-size:25px;letter-spacing:-.035em}
.metric b{margin-right:auto}.metric small{margin-right:8px}.metric progress{display:block;border:0;width:100%;height:8px;margin-top:9px;border-radius:10px;overflow:hidden;background:#e9edf3;accent-color:var(--ink)}
.metric{--ink:#2268d7}.metric.rival{--ink:#7790af}progress::-webkit-progress-bar{background:#e9edf3}progress::-webkit-progress-value{background:var(--ink);border-radius:10px}progress::-moz-progress-bar{background:var(--ink)}
details[open] summary{padding-bottom:16px}summary{font-weight:600;cursor:pointer}summary small{margin-right:10px;color:#1258b4}
details article{background:#f8f9fb;box-shadow:none;padding:18px}blockquote{margin:8px 0 16px;padding-left:12px;border-left:3px solid #93b7ed;font-size:15px;white-space:pre-wrap}
.sheet{overflow:auto}table{width:100%;border-collapse:collapse;font-size:14px;text-align:left;font-variant-numeric:tabular-nums}
td,th{padding:15px 14px;min-width:76px;border-bottom:1px solid #eee}th{font-size:12px;color:#585e68}td:first-child{min-width:140px;font-weight:600}
td:nth-child(3){color:#1456ae;font-weight:600;min-width:120px}tr:last-child td{border:none}.tag{display:inline-block;font-size:12px;font-weight:600;padding:3px 9px;border-radius:20px;background:#e9edf3}
.c0{background:#daf6e8;color:#116344}.c2{background:#ffe3df;color:#922d25}.c3{background:#ffedc7;color:#754801}
pre{font:inherit;white-space:pre-wrap;margin:12px 0 0;border-top:1px solid #ddd;padding-top:14px}a{color:#075fc4}
@media(max-width:600px){article,details{padding:14px}header,footer{padding:20px 0}}@media print{body{background:white}.sheet{overflow:visible}td,th{padding:4px;min-width:0}table{font-size:10px}}
'''


def h(value):
    return escape(str(value), quote=True)


def page(title, stamp, body, demo=False, banner=DEMO, *, hosted=False):
    footer = (f'Open GEO Monitor · By CometAPI <a href="{REPO}#quickstart">Run your own scan on GitHub ↗</a>'
              if hosted else f'Open GEO Monitor · Offline report<a href="{h(FOOTER)}">Get a CometAPI API key ↗</a>')
    description = ('<meta name="description" content="Compare GPT and Grok answers about SaaS backends. '
                   'Read every prompt and response in this recorded Supabase vs Firebase experiment.">'
                   if hosted else '')
    heading = f'{title} | Open GEO Monitor' if hosted else title
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">{description}<title>{h(heading)}</title>
<style>{CSS}</style></head><body><main>
<header><b>● OPEN GEO MONITOR</b><small>{h(stamp)}</small></header>
{f'<div class="demo">{h(banner)}</div>' if demo else ''}
<h1>{h(title)}</h1><p class="notice">{h(CAUTION)}</p>
{body}</main><footer>{footer}</footer></body></html>'''


def table(headers, rows):
    head = ''.join(f'<th>{h(v)}</th>' for v in headers)
    body = ''.join('<tr>' + ''.join(f'<td>{h(v)}</td>' for v in row) + '</tr>' for row in rows)
    return f'<div class="sheet"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def md(text):
    return h(text).replace('|', '&#124;').replace('\n', ' ').replace('\r', ' ')


def md_table(headers, rows):
    lines = [headers, ['---'] * len(headers), *rows]
    return '\n'.join('| ' + ' | '.join(md(v) for v in row) + ' |' for row in lines)


def rate(hits, valid):
    return f'{hits}/{valid} ({hits / valid:.0%})' if valid else 'N/A'


def scores(snapshot, kind):
    for model in snapshot['models']:
        records = [r for r in snapshot['records'] if r['model'] == model and r['kind'] == kind]
        for name in snapshot['brands']:
            counts = Counter(r['assessments'][name]['label'] for r in records if r['status'] == 'valid')
            valid = counts.total()
            yield [model, name, rate(valid - counts[ABSENT], valid), *(counts[label] for label in LABELS)]


def exclusions(snapshot):
    for model in snapshot['models']:
        for kind in KINDS:
            counts = Counter(r['status'] for r in snapshot['records'] if r['model'] == model and r['kind'] == kind)
            yield [model, kind.title(), counts['valid'], *(counts[reason] for reason in INVALID)]


def detail(record):
    meta = (f"Returned: {record['actual_model'] or 'not reported'} · {record['utc']} · "
            f"{record['elapsed_ms']} ms · Finish: {record['finish_reason'] or 'N/A'} · "
            f"Tokens: {(record['usage'] or {}).get('total_tokens', 'N/A')}")
    html = (f"<article><h3>{h(record['model'])} · Run {h(record['run'])}</h3>"
            f"<p class=\"muted\">{h(meta)}</p>")
    if record['status'] != 'valid':
        html += f"<p>Excluded: {h(record['status'])} {h(record['error'] or '')}</p>"
    for name, result in record['assessments'].items():
        label = result['label']
        html += f'<b>{h(name)}</b> <span class="tag c{LABELS.index(label)}">{h(label)}</span> '
        if result['manual_check']:
            html += '<span class="tag c3">Needs manual check</span>'
        html += ''.join(f'<blockquote>{h(s)}</blockquote>' for s in result['evidence']) or '<p>No alias matched.</p>'
    return html + f"<pre>{h(record['answer'])}</pre></article>"


def render(snapshot, *, hosted=False):
    target = snapshot['target']
    title = f'{target} vs ' + ' · '.join(name for name in snapshot['brands'] if name != target)
    stamp = snapshot['created_utc']
    notes = ('Mention rate counts any alias match once per valid answer, including negative and ambiguous mentions. '
             'Branded prompts name the products. No search: generated URLs are not verified citations.')
    summary = [f'# {md(title)} · {md(stamp)}', CAUTION, notes]
    if snapshot['demo']:
        summary.insert(1, '**' + DEMO + '**')
    valid = sum(r['status'] == 'valid' for r in snapshot['records'])
    over = sum((r.get('usage') or {}).get('completion_tokens', 0) > snapshot['max_tokens'] for r in snapshot['records'])
    source = 'Synthetic example' if snapshot['demo'] else 'API snapshot'
    intro = ''
    if over:
        warning = f'{over} responses reported completion_tokens above the requested max_tokens. Check billing separately.'
        intro = f'<p class="demo">{h(warning)}</p>'
        summary.append(warning)
    if hosted:
        intro += (f'<p><b>Recorded experiment by CometAPI.</b> Read the full answers without a key. '
                 f'<a href="#answers">Inspect the questions ↓</a> · <a href="{REPO}">View source ↗</a></p>')
    html = intro + (f'<p>{source} · <b>{valid} of {len(snapshot["records"])} valid answers</b> · '
            f'{len(snapshot["prompts"])} questions · {len(snapshot["models"])} models · No web search</p>'
            '<h2>Unbranded mention rate</h2><div class="grid">')
    unbranded = list(scores(snapshot, 'unbranded'))
    for model in snapshot['models']:
        html += f'<article><h3>{h(model)}</h3>'
        for requested, name, _, *counts in unbranded:
            if requested != model:
                continue
            total = sum(counts)
            hits = total - counts[-1]
            meter = f'<progress value="{hits}" max="{total}"></progress>' if total else ''
            percent = f'{hits/total:.0%}' if total else 'N/A'
            count = f'{hits} of {total}' if total else 'No valid answers'
            role = 'target' if name == target else 'rival'
            html += (f'<div class="metric {role}"><div class="row"><b>{h(name)}</b>'
                     f'<small>{count}</small><strong>{percent}</strong></div>{meter}</div>')
        html += '</article>'
    html += f'</div><p class="muted" style="margin-top:16px">{h(notes)}</p>'
    if hosted:
        html += (f'<article><h3>What would the models say about your product?</h3>'
                 f'<p>Run a scan in your browser with one CometAPI key. No installation required. '
                 f'No software subscription. API usage costs apply to new scans.</p>'
                 f'<div class="row"><a href="{REPO}#quickstart">Get the offline app →</a>'
                 f'<a style="background:#165bc1;color:white;padding:10px 18px;border-radius:25px;text-decoration:none" '
                 f'href="{h(PAGES_KEY)}">Get a CometAPI API key ↗</a></div></article>')
    sections = [(kind.title(), ['Model', 'Brand', 'Mention rate', *LABELS], list(scores(snapshot, kind))) for kind in KINDS]
    sections.append(('Answer quality', ['Model', 'Prompt type', 'Valid', *(s.title() for s in INVALID)], list(exclusions(snapshot))))
    for heading, headers, rows in sections:
        html += f'<h2>{heading}</h2>' + table(headers, rows)
        summary.extend(['## ' + heading, md_table(headers, rows)])
    html += '<h2 id="answers">Evidence &amp; full answers</h2><p class="muted">Open a question to inspect the exact wording. Product claims flagged for review have not been fact-checked.</p>'
    for question in snapshot['prompts']:
        cards = ''.join(detail(r) for r in snapshot['records'] if r['prompt_id'] == question['id'])
        opened = ' open' if hosted and question['id'] == 'U2' else ''
        html += (f'<details{opened}><summary><small>{h(question["id"])} · {h(question["kind"].title())}</small>'
                 f'{h(question["text"])}</summary><div class="grid">{cards}</div></details>')
    fingerprint = f"Prompt SHA-256: {snapshot['prompt_set_hash']} · Classifier: {snapshot['classifier_version']} · Runs: {snapshot['runs']} · max_tokens: {snapshot['max_tokens']}"
    summary.append(md(fingerprint))
    return page(title, stamp, html + f'<small>{h(fingerprint)}</small>', snapshot['demo'], hosted=hosted), '\n\n'.join(summary) + '\n'


def write_scan(directory, snapshot):
    html, markdown = render(snapshot)
    save(directory / 'snapshot.json', snapshot)
    save(directory / 'summary.md', markdown)
    save(directory / 'report.html', html)
