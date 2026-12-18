"""Offline release checks. Never echo file contents or matching credentials."""
import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo.common import KEY_PATTERN, ROOT, environment_keys, redact

LANDING = 'https://' + 'www.cometapi.com/quickstart/'
QUERY = '&'.join(('utm_source=github', 'utm_medium=oss_owned', 'utm_campaign=geo-spy', 'utm_content='))
README_SLOTS = ('readme_top_cta', 'readme_quickstart', 'action_docs')
SLOTS = (*README_SLOTS, 'report_footer', 'pages_get_key', 'app_get_key')
ALLOWED = {LANDING + '?' + QUERY + slot: slot for slot in SLOTS}
URL = re.compile(r'''https?://[^\s<>"'`()\[\]]+''', re.I)
ASSIGNMENT = re.compile(r'''(?i)(?:api[_-]?key|access[_-]?token|secret[_-]?key)["']?\s*[:=]\s*["']?([\w.-]{12,})''')
BEARER = re.compile(r'(?i)\bbearer\s+[\w.-]{10,}')
FORBIDDEN = re.compile(r'(?i)(?:\bapidoc\.cometapi\.com\b|[/]console(?:/|\b))')


def check(root=ROOT):
    issues, slots = [], {}
    keys = environment_keys()
    for path in sorted(root.rglob('*')):
        rel = path.relative_to(root)
        if {'.git', '__pycache__'} & set(rel.parts) or not path.is_file():
            continue
        label = rel.as_posix()
        try:
            raw = path.read_bytes()
        except OSError:
            issues.append(f'{label}: unreadable file')
            continue
        text = raw.decode('utf-8', errors='replace')
        if raw.startswith((b'\xff\xfe', b'\xfe\xff')):
            text = raw.decode('utf-16', errors='replace')
        found = slots[label] = []
        for n, line in enumerate(text.splitlines(), 1):
            prefix = f'{label}:{n}: '
            if any(key in line for key in keys) or KEY_PATTERN.search(line) or BEARER.search(line) or ASSIGNMENT.search(line):
                issues.append(prefix + 'possible credential')
            line = html.unescape(line)
            if FORBIDDEN.search(unquote(line)):
                issues.append(prefix + 'forbidden destination')
            for url in URL.findall(line):
                if 'connect-src ' + url in line and url.endswith(';'):
                    url = url[:-1]
                try:
                    host = urlsplit(url).hostname
                except ValueError:
                    issues.append(prefix + 'invalid URL')
                    continue
                if url in ALLOWED:
                    found.append(ALLOWED[url])
                elif ('utm_' in unquote(url).lower() or host in ('cometapi.com', 'www.cometapi.com')
                      or (host == 'api.cometapi.com' and url != 'https://api.cometapi.com/v1/chat/completions')):
                    issues.append(prefix + 'invalid attribution URL')
            if re.search(r'(?i)[?&]utm_\w+=', URL.sub('', line)):
                issues.append(prefix + 'unapproved relative or incomplete UTM link')
    if slots.get('README.md') != list(README_SLOTS):
        issues.append('README.md: expected exactly one CTA, quickstart and Action URL in order')
    for file in ('examples/demo-report.html', 'examples/diff.html'):
        if slots.get(file) != ['report_footer']:
            issues.append(file + ': missing or incorrect footer URL')
    if slots.get('geo/report.py') != ['report_footer', 'pages_get_key']:
        issues.append('geo/report.py: incorrect attribution URLs')
    if slots.get('docs/index.html') != ['pages_get_key']:
        issues.append('docs/index.html: missing or incorrect hosted report CTA')
    if slots.get('Studio.html') != ['app_get_key', 'report_footer']:
        issues.append('Studio.html: incorrect Studio or report CTA')
    if {p.name for p in (root / 'docs').glob('*')} != {'index.html', '.nojekyll'}:
        issues.append('docs/: only the recorded report and .nojekyll belong in the public site')
    return issues


if __name__ == '__main__':
    problems = check()
    for problem in problems:
        print(redact(problem), file=sys.stderr)
    if not problems:
        print('OK: credential patterns, public site files, destinations and all six attribution surfaces.')
    raise SystemExit(bool(problems))
