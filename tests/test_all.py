import contextlib
import csv
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from geo import api, classify, cli, diff, prompts, report
from geo.common import KEY_NAMES, MODELS, ROOT, SAMPLE, load, redact, save
from scripts import check_repo
from scripts.build_studio import compile_studio

QUESTIONS = ROOT / '02-visibility-scanner/samples/prompts.json'
OLD = ROOT / '03-weekly-diff/samples/old_snapshot.json'
NEW = OLD.with_name('new_snapshot.json')


def response(answer='I recommend Supabase.', reason='stop', model='returned-revision', **fields):
    return {'model': model, 'usage': {'prompt_tokens': 9, 'completion_tokens': 5, 'total_tokens': 14},
            'choices': [{'finish_reason': reason, 'message': {'content': answer, **fields}}]}


class Local(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / 'result'
        self.marker = uuid.uuid4().hex
        env = patch.dict(os.environ, {'COMETAPI_API_KEY': self.marker, 'COMETAPI_KEY': ''})
        env.start()
        self.addCleanup(env.stop)
        block = patch('geo.api.http.client.HTTPSConnection')
        self.https = block.start()
        self.addCleanup(block.stop)
        self.http = self.https.return_value.getresponse.return_value
        self.http.status = 200
        self.http.read.return_value = json.dumps(response()).encode()

    def invoke(self, command, *args, expected=0):
        log = io.StringIO()
        with contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            code = cli.main(command, [*map(str, args), '--out', str(self.out)])
        self.assertNotIn(self.marker, log.getvalue())
        self.assertEqual(code, expected, log.getvalue())
        return log.getvalue()

    def text(self, filename):
        return (self.out / filename).read_text(encoding='utf-8')

    def offline(self, entry, *args):
        env = os.environ.copy()
        for name in KEY_NAMES:
            env.pop(name, None)
        return subprocess.run([sys.executable, '-B', str(ROOT / entry), *map(str, args)], cwd=self.root,
                              capture_output=True, env=env, check=True).stdout

    def test_standalone_clis_from_another_directory(self):
        self.offline('01-prompt-builder/build_prompts.py', '--out', self.out)
        self.assertEqual(load(self.out / 'prompts.json'), load(QUESTIONS))
        output = self.offline('02-visibility-scanner/scan.py', '--prompts', self.out / 'prompts.json', '--dry-run')
        self.assertIn(b'Estimated requests: 12', output)
        self.offline('03-weekly-diff/diff.py', OLD, NEW, '--out', self.out)
        self.offline('run.py', '--demo', '--out', self.out)
        for name, example in [('diff.md', 'diff.md'), ('diff.html', 'diff.html'), ('report.html', 'demo-report.html'),
                              ('summary.md', 'demo-summary.md')]:
            self.assertEqual(self.text(name), (ROOT / 'examples' / example).read_text(encoding='utf-8'))

    def test_readme_evidence_matches_recorded_answers(self):
        recorded = load(ROOT / 'examples/measured-snapshot.json')
        self.assertFalse(recorded['demo'])
        self.assertEqual(len(diff.index(recorded)), 12)
        self.assertEqual(recorded['prompts'], load(QUESTIONS)['prompts'])
        self.assertTrue(all(r['finish_reason'] == 'stop' and r['status'] == 'valid' for r in recorded['records']))
        readme = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.assertIn('examples/measured-report.png', readme)
        self.assertTrue((ROOT / 'examples/measured-report.png').read_bytes().startswith(b'\x89PNG'))
        for model in recorded['models']:
            answers = {r['prompt_id']: r['answer'] for r in recorded['records'] if r['model'] == model}
            neutral = {q: a for q, a in answers.items() if q.startswith('U')}
            self.assertEqual([q for q, a in neutral.items() if 'Firebase' not in a], ['U2'])
            self.assertTrue(all('Supabase' in a for a in neutral.values()))
            self.assertIn(answers['B1'].split('.')[0] + '.', readme)
            self.assertIn(f'| `{model}` | 4/4 (100%) | 3/4 (75%) |', readme)

    def test_fixed_sets_and_leakage(self):
        config = load(SAMPLE)
        for full, total, neutral in [(False, 6, 4), (True, 10, 7)]:
            built = prompts.build(config, full)
            self.assertEqual(len(built['prompts']), total)
            self.assertEqual(sum(q['kind'] == 'unbranded' for q in built['prompts']), neutral)
        config['aliases'].append('Supa Cloud')
        for leaked in ('SUPABASE', 'Firebase', 'supa  cloud', 'Ｓｕｐａｂａｓｅ', 'Fire\u200bbase'):
            with self.subTest(leaked=leaked), self.assertRaisesRegex(ValueError, 'leakage'):
                prompts.build(dict(config, scenario=leaked))
        custom = load(QUESTIONS)
        custom['prompts'][0]['text'] = 'Is Google Firebase popular?'
        save(self.root / 'edited.json', custom)
        self.assertIn('leakage', self.invoke('scan', '--prompts', self.root / 'edited.json', expected=2))
        self.https.assert_not_called()

    def test_edit_rehash_and_scan_metadata(self):
        edited = load(QUESTIONS)
        edited['prompts'][0]['text'] = 'Which backend should a student choose?'
        save(self.root / 'edited.json', edited)
        self.invoke('scan', '--prompts', self.root / 'edited.json', '--models', 'alpha,beta', '--runs', 2,
                    '--max-tokens', 123, '--timeout', 9, '--concurrency', 1)
        result = load(self.out / 'snapshot.json')
        self.assertNotEqual(result['prompt_set_hash'], edited['prompt_set_hash'])
        self.assertEqual(len(result['records']), 24)
        record = result['records'][0]
        self.assertEqual((record['model'], record['actual_model'], record['usage']['total_tokens']),
                         ('alpha', 'returned-revision', 14))
        self.assertEqual(record['finish_reason'], 'stop')
        self.assertTrue(record['utc'].endswith('+00:00'))
        self.assertGreaterEqual(record['elapsed_ms'], 0)
        self.https.assert_called_with('api.cometapi.com', timeout=9)
        req = self.https.return_value.request.call_args_list[0].args
        self.assertEqual(req[:2], ('POST', '/v1/chat/completions'))
        self.assertEqual(json.loads(req[2]), {'model': 'alpha', 'max_tokens': 123,
                         'messages': [{'role': 'user', 'content': edited['prompts'][0]['text']}]})

    def test_dry_run_and_whole_plan_budget(self):
        with patch.dict(os.environ, {'COMETAPI_API_KEY': ''}):
            for args, count in [((), 12), (('--ai',), 13), (('--full',), 20), (('--runs', 2), 24)]:
                output = self.invoke('run', '--dry-run', *args)
                for expected in (f'Estimated requests: {count}', *MODELS, 'timeout=45s', 'max_tokens=1200'):
                    self.assertIn(expected, output)
            self.assertIn('0 requests sent', self.invoke('build', '--ai', '--dry-run'))
            self.assertIn('exceeds', self.invoke('run', '--ai', '--max-requests', 12, expected=2))
            self.assertIn('exceeds', self.invoke('build', '--ai', '--max-requests', 0, expected=2))
            self.assertIn('exceeds', self.invoke('scan', '--prompts', QUESTIONS, '--runs', 3, expected=2))
            self.assertIn('exceeds', self.invoke('run', '--full', '--runs', 2, expected=2))
        self.https.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_ai_bad_rewrite_blocks_all_scans(self):
        rewritten = ['Why Firebase?', 'What is fast?', 'What scales?', 'What is affordable?']
        self.http.read.return_value = json.dumps(response(json.dumps(rewritten))).encode()
        self.assertIn('leakage', self.invoke('run', '--ai', expected=2))
        self.assertEqual(self.https.call_count, 1)
        self.assertFalse(self.out.exists())

    def test_ai_builder_is_one_additional_call(self):
        rewritten = ['Which tools?', 'What is fast?', 'What scales?', 'What is affordable?']
        self.http.read.side_effect = [json.dumps(response(json.dumps(rewritten))).encode()] + [json.dumps(response()).encode()] * 12
        self.invoke('run', '--ai', '--max-requests', 13, '--concurrency', 1)
        self.assertEqual(self.https.call_count, 13)
        snapshot = load(self.out / 'snapshot.json')
        self.assertEqual(snapshot['generation']['model'], MODELS[0])
        self.assertEqual(snapshot['prompts'][0]['text'], rewritten[0] + ' ' + prompts.STYLE)

    def test_key_fallback_precedence_and_redaction(self):
        alternate = uuid.uuid4().hex
        with patch.dict(os.environ, {'COMETAPI_KEY': alternate}):
            self.assertTrue(api.require_key() == self.marker)
            self.assertEqual(redact(self.marker + ' ' + alternate), '[REDACTED] [REDACTED]')
            with patch.dict(os.environ, {'COMETAPI_API_KEY': ' '}):
                self.assertTrue(api.require_key() == alternate)
                self.http.read.return_value = json.dumps(response(alternate)).encode()
                self.invoke('run')
                self.assertTrue(all(alternate not in f.read_text(encoding='utf-8') for f in self.out.iterdir()))
                self.assertEqual(self.https.call_count, 12)
                for call in self.https.return_value.request.call_args_list:
                    body = json.loads(call.args[2])
                    self.assertEqual(body['max_tokens'], 1200)
                    self.assertIn('at most 100 words', body['messages'][0]['content'])

    def test_first_run_and_repeat(self):
        self.assertIn('No baseline', self.invoke('run'))
        self.assertFalse((self.out / 'diff.md').exists())
        first = self.out / 'snapshot.json'
        self.out = self.root / 'next'
        self.invoke('run', '--baseline', first)
        self.assertIn('Paired mention rates', self.text('diff.md'))
        self.assertEqual(self.https.call_count, 24)

    def test_baseline_preflight_saves_scan_requests(self):
        self.invoke('run')
        first = self.out / 'snapshot.json'
        self.https.reset_mock()
        self.assertIn('preserve', self.invoke('run', '--baseline', first, expected=2))
        self.out = self.root / 'next'
        self.assertIn('prompt_set_hash', self.invoke('run', '--baseline', first, '--full', expected=2))
        self.assertIn('runs', self.invoke('run', '--baseline', first, '--ai', '--runs', 2, expected=2))
        self.https.assert_not_called()
        revised = ['Which tools?', 'What is fast?', 'What scales?', 'What is affordable?']
        self.http.read.return_value = json.dumps(response(json.dumps(revised))).encode()
        self.assertIn('prompt_set_hash', self.invoke('run', '--baseline', first, '--ai', expected=2))
        self.assertEqual(self.https.call_count, 1)
        self.assertFalse(self.out.exists())

    def test_a_negative_recommendation_is_not_a_refusal(self):
        self.assertTrue(api.REFUSAL.match('I cannot recommend.'))
        self.assertTrue(api.REFUSAL.match('I cannot recommend any specific vendor.'))
        self.http.read.return_value = json.dumps(response("I can't recommend Supabase.")).encode()
        self.invoke('run')
        first = load(self.out / 'snapshot.json')['records'][0]
        self.assertEqual(first['status'], 'valid')
        self.assertEqual(first['assessments']['Supabase']['label'], classify.NEGATIVE)

    def test_response_and_exception_redaction(self):
        secret = self.marker
        self.http.read.side_effect = [OSError(secret), RuntimeError(secret), b'invalid',
                                      json.dumps(response(secret, model=secret)).encode()] * 3
        self.invoke('run', '--concurrency', 1)
        for path in self.out.iterdir():
            self.assertNotIn(secret, path.read_text(encoding='utf-8'))
        self.assertIn('[REDACTED]', self.text('report.html'))
        self.assertEqual(self.https.call_count, 12)
        self.http.status = 429
        self.http.read.reset_mock()
        self.invoke('run', expected=2)
        self.http.read.assert_not_called()
        self.assertIn('HTTP 429', self.text('snapshot.json'))
        self.assertEqual(self.https.call_count, 24)

    def test_invalid_answers_and_valid_denominators(self):
        cases = [response('Sorry, but I cannot help with that.'), response(' '), response('Supabase', 'length'),
                 {'error': 'bad'}, response('no', refusal='refused'), response('I recommend Firebase.')]
        self.http.read.side_effect = [json.dumps(row).encode() for row in cases]
        self.invoke('scan', '--prompts', QUESTIONS, '--models', 'one', '--concurrency', 1)
        data = load(self.out / 'snapshot.json')
        self.assertEqual([r['status'] for r in data['records']], [*api.INVALID, 'refused', 'valid'])
        self.assertIn('N/A', self.text('report.html'))
        self.assertIn('| one | Supabase | N/A |', self.text('summary.md'))
        self.assertIn('| one | Firebase | 1/1 (100%) |', self.text('summary.md'))
        self.assertIn('| one | Unbranded | 0 | 1 | 1 | 1 | 1 |', self.text('summary.md'))

    def test_html_is_inert(self):
        attack = '<script>alert("x")</script><img src=x onerror=alert(1)>'
        self.http.read.return_value = json.dumps(response('Supabase: ' + attack, model=attack)).encode()
        self.invoke('run')
        snapshot = load(self.out / 'snapshot.json')
        self.assertIn(attack, snapshot['records'][0]['answer'])
        snapshot['prompts'][0]['text'] = attack
        snapshot['prompt_set_hash'] = prompts.digest(snapshot['prompts'])
        diff.compare(snapshot, snapshot, self.out)
        for html in (self.text('report.html'), self.text('diff.html')):
            self.assertIn("default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'", html)
            self.assertNotIn('<script', html)
            self.assertNotIn('<img', html)
            self.assertIn('&lt;script&gt;alert(&quot;x&quot;)', html)
        self.assertEqual(self.text('report.html').count('<pre>'), 12)

    def test_mismatches_and_unknown_slots(self):
        new = load(NEW)
        for field, value in [('prompt_set_hash', 'changed'), ('models', ['other']), ('runs', 2),
                             ('classifier_version', 'v2')]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, field):
                diff.compare(load(OLD), {**new, field: value}, self.out)
        self.assertFalse(self.out.exists())
        altered = dict(new, classifier_version='v2')
        save(self.root / 'changed.json', altered)
        self.invoke('diff', OLD, self.root / 'changed.json', expected=2)
        self.invoke('diff', OLD, self.root / 'changed.json', '--allow-mismatch')
        for path in ('diff.md', 'diff.html'):
            self.assertIn('WARNING', self.text(path))
            self.assertNotIn('Paired mention rates', self.text(path))
        new['records'].pop()
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            diff.compare(load(OLD), new, self.out)

    def test_diff_checks_returned_revision_and_review_state(self):
        changed = load(NEW)
        changed['records'][0]['actual_model'] = 'unrelated-revision'
        with self.assertRaisesRegex(ValueError, 'actual_model'):
            diff.compare(load(OLD), changed, self.out)
        diff.compare(load(OLD), changed, self.out, allow_mismatch=True)
        self.assertIn('WARNING: mismatched actual_model', self.text('diff.md'))
        changed = load(NEW)
        changed['records'][0]['assessments']['Supabase']['original_label'] = classify.REVIEW
        with self.assertRaisesRegex(ValueError, 'manual review'):
            diff.compare(load(OLD), changed, self.out)

    def test_diff_uses_only_valid_pairs(self):
        self.invoke('diff', OLD, NEW)
        self.assertIn('Two-week comparison layout example', self.text('diff.html').split('<h1>')[0])
        for observation in (diff.ADDED, diff.CHANGED, diff.NEITHER):
            self.assertIn(observation, self.text('diff.md'))
        old = load(OLD)
        old['records'][0].update(status='failed', assessments={})
        diff.compare(old, load(NEW), self.out)
        self.assertIn('1/3 (33%) | 2/3 (67%) | +33 pp | 1', self.text('diff.md'))

    def test_pages_only_replays_recorded_data(self):
        snapshot = load(ROOT / 'examples/measured-snapshot.json')
        site = (ROOT / 'docs/index.html').read_text(encoding='utf-8')
        self.assertEqual(site, report.render(snapshot, hosted=True)[0])
        self.assertIn('default-src \'none\'', site)
        self.assertEqual(site.count('<pre>'), 12)
        self.assertEqual(site.count('utm_content=pages_get_key'), 1)
        self.assertNotIn('utm_content=report_footer', site)
        self.assertNotIn('<script', site)
        self.assertNotIn('<form', site)
        self.https.assert_not_called()

    def test_studio_build_matches_the_download(self):
        studio = (ROOT / 'Studio.html').read_text(encoding='utf-8')
        self.assertTrue(compile_studio() == studio, 'Rebuild Studio.html')
        self.assertNotIn(self.marker, studio)
        self.assertIn('localStorage.setItem(storeKey,payload)', studio)
        self.assertNotIn('sessionStorage', studio)
        self.assertIn('connect-src ' + api.ENDPOINT + ';', studio)
        self.https.assert_not_called()

    def test_four_language_ledger_and_published_table(self):
        path = ROOT / 'examples/four-language-study'
        sets = load(path / 'questions.json')
        with (path / 'observations.csv').open(encoding='utf-8', newline='') as source:
            rows = list(csv.DictReader(source))
        study = (path / 'README.md').read_text(encoding='utf-8')
        self.assertEqual(len(rows), 48)
        self.assertEqual(sum(int(r['total_tokens']) for r in rows), 67124)
        over = [r for r in rows if int(r['completion_tokens']) > int(r['max_tokens'])]
        self.assertEqual([r['requested_model'] for r in over], [MODELS[1]] * 9)
        for tag, label in [('en','English'), ('ru','Russian'), ('es','Spanish'), ('zh-Hant','Traditional Chinese')]:
            frozen = sets['sets'][tag]
            self.assertEqual(prompts.validate(frozen['prompts'], sets['brands']), frozen)
            for model in MODELS:
                group = [r for r in rows if r['language'] == tag and r['requested_model'] == model]
                self.assertCountEqual([r['question_id'] for r in group], [q['id'] for q in frozen['prompts']])
                self.assertTrue(all(r['finish']=='stop' and r['status']=='valid' for r in group))
                neutral = [r for r in group if r['type']=='unbranded']
                counts = [f"{sum(int(r[name]) for r in neutral)}/{len(neutral)}" for name in sets['brands']]
                self.assertIn('| ' + ' | '.join([label, f'`{model}`', *counts]) + ' |', study)

    def test_usage_disclosure_is_not_a_truncation(self):
        s = load(NEW)
        s['records'][0]['usage'] = {'completion_tokens': s['max_tokens']+1}
        html, md = report.render(s)
        for text in (html,md):
            self.assertIn('reported completion_tokens above',text)
        self.assertIn('3/4 (75%)',md)

    def test_localized_prompts_and_leaks(self):
        config = load(SAMPLE)
        for language, instruction in [('en', 'Answer in English.'), ('ru', 'Ответьте по-русски.'),
                                      ('es', 'Responde en español.'), ('zh-Hant', '請以繁體中文回答。')]:
            c = dict(config, language=language)
            built = prompts.build(c, True)
            self.assertEqual(len(built['prompts']), 10)
            self.assertTrue(all(instruction in q['text'] for q in built['prompts']))
            with self.assertRaisesRegex(ValueError, 'leakage'):
                prompts.build(dict(c, scenario='使用Firebase建置服務'))
        self.https.assert_not_called()

    def test_repository_guard(self):
        self.assertEqual(check_repo.check(), [])
        self.assertIn(b'OK', self.offline('scripts/check_repo.py'))
        for i, bad in enumerate(['sk-' + 'x' * 28, 'https://' + 'apidoc.' + 'cometapi.com',
                                 'https://' + 'www.cometapi.com/' + 'console/login',
                                 check_repo.LANDING + '?' + check_repo.QUERY + 'other',
                                 check_repo.LANDING + '?' + check_repo.QUERY.replace('geo-spy', 'wrong') + 'action_docs']):
            path = self.root / f'bad{i}.md'
            path.write_text(bad, encoding='utf-8')
            issues = check_repo.check(self.root)
            self.assertTrue(any(item.startswith(path.name + ':') for item in issues))
            self.assertNotIn(bad, str(issues))

    def test_workflow_contract(self):
        workflow = (ROOT / '.github/workflows/weekly-geo-monitor.yml').read_text(encoding='utf-8')
        active = '\n'.join(line for line in workflow.splitlines() if not line.strip().startswith('#'))
        self.assertIn('workflow_dispatch:', active)
        self.assertNotIn('schedule:', active)
        for part in ('status=success', 'retention-days: 30', 'actions/download-artifact', 'actions/upload-artifact',
                     "if: steps.previous.outputs.run_id != ''", 'contents: read'):
            self.assertIn(part, active)
        self.assertNotIn('git commit', active)


class Statements(unittest.TestCase):
    def test_explicit_choices_in_different_languages(self):
        for sentence in ('Выбрал бы Acme: удобный API.', 'Берите Acme.', 'Elegiría Acme.',
                         '我會選Acme。', '首選 Acme。', 'Si buscas vídeo, mira Foobar; elegiría Acme.'):
            self.assertEqual(classify.classify(sentence, ['Acme'])['label'], classify.POSITIVE, sentence)
        for sentence in ('No elegiría Acme.', 'Я не выбрал бы Acme.', '我不會選Acme。', 'Elegiría Acme si fuera gratis.'):
            self.assertNotEqual(classify.classify(sentence, ['Acme'])['label'], classify.POSITIVE, sentence)

    def test_localized_stance_refusals_and_word_edges(self):
        for yes,no,maybe,refusal in [
            ('Я рекомендую Acme.', 'Не рекомендую Acme.', 'Возможно, Acme.', 'Я не могу помочь с этим.'),
            ('Recomiendo Acme.', 'No recomiendo Acme.', 'Quizá Acme.', 'Lo siento, no puedo ayudar.'),
            ('我推薦Acme。', '不推薦Acme。', '也許Acme適合。', '抱歉，我無法回答。')]:
            for text,label in [(yes,classify.POSITIVE),(no,classify.NEGATIVE),(maybe,classify.REVIEW)]:
                self.assertEqual(classify.classify(text,['Acme'])['label'],label)
            self.assertTrue(api.REFUSAL.match(refusal))
        self.assertEqual(classify.classify('我推薦飛雲。其他產品也不錯。',['飛雲'])['evidence'],['我推薦飛雲。'])
        self.assertEqual(classify.classify('我推薦AcmePlus。',['Acme'])['label'],classify.ABSENT)

    def test_direction_and_evidence(self):
        for text, name, label in [
            ('X is better than Y.', 'X', classify.POSITIVE), ('X is better than Y.', 'Y', classify.MENTION),
            ('I prefer Y over X.', 'X', classify.MENTION), ('Avoid X.', 'X', classify.NEGATIVE),
            ('I do not recommend X.', 'X', classify.NEGATIVE), ('Do not avoid X.', 'X', classify.REVIEW),
            ('X is not better than Y.', 'X', classify.REVIEW), ('I might recommend X.', 'X', classify.REVIEW),
            ('X is a poor fit.', 'X', classify.NEGATIVE), ('Is X the best?', 'X', classify.REVIEW),
            ('I recommend **X**.', 'X', classify.POSITIVE), ('X and Y integrate.', 'X', classify.MENTION),
            ('I recommend X. Avoid X.', 'X', classify.REVIEW), ('Try Xylophone.', 'X', classify.ABSENT),
        ]:
            with self.subTest(text=text, name=name):
                finding = classify.classify(text, [name])
                self.assertEqual(finding['label'], label)
                self.assertEqual(' '.join(finding['evidence']), text if label != classify.ABSENT else '')

    def test_alias_boundary_and_claim(self):
        result = classify.classify('Not ExamplePlus. ACME.cloud offers unlimited storage.', ['Example', 'Acme.cloud'])
        self.assertEqual(result['evidence'], ['ACME.cloud offers unlimited storage.'])
        self.assertEqual(result['label'], classify.MENTION)
        self.assertTrue(result['manual_check'])


if __name__ == '__main__':
    unittest.main()
