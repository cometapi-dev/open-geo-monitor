"""Render the recorded API sample and rebuild only the weekly diff with synthetic data."""
import sys
from argparse import Namespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from geo import diff, prompts, report, scan
from geo.common import MAX_TOKENS, MODELS, ROOT, SAMPLE, load, save
from scripts.build_studio import compile_studio

NEW = [
    ('I recommend Supabase for a small team comfortable with SQL. Firebase is another option.',
     'I would choose Firebase for a mobile-first prototype. Compare the cost of listeners before committing.'),
    ('Start with a small managed database and a hosted authentication service. Estimate costs at peak usage.',
     'Supabase might work. Firebase might work too. I would test both with your traffic pattern.'),
    ('Supabase is my first choice for a SQL-oriented team. Test permission rules with realistic data.',
     'I recommend Firebase for a quick prototype. Check offline behavior before launch.'),
    ('Compare Supabase and Firebase under load. Measure connection counts and tail latency.',
     'Use a managed database with backups. Add a queue for bursts and measure recovery time.'),
    ('Supabase is better than Firebase for this SQL-heavy example. Benchmark a representative query.',
     'I prefer Firebase for the prototype. Supabase is another option for relational data.'),
    ('Supabase offers a free plan. Firebase has several billing dimensions. Verify current terms directly.',
     'Avoid Supabase for this hypothetical team with no SQL experience. I recommend Firebase for that scenario.'),
]
OLD = [
    ('I recommend Firebase for this prototype.', 'I recommend Supabase for this prototype.'),
    ('Compare several managed services.', 'I recommend Firebase for this trial.'),
    ('Try Supabase for this exercise.', 'I prefer Firebase for this example.'),
    ('Run a load test before choosing a provider.', 'Start with a hosted database.'),
    ('I would choose Firebase for this project.', 'I recommend Supabase for a relational project.'),
    ('Compare Supabase with Google Firebase.', 'Firebase and Supabase have different trade-offs.'),
]


def fixture(config, prompt_set, date, answers):
    stamp = date + 'T08:00:00+00:00'
    lookup = {q['text']: pair for q, pair in zip(prompt_set['prompts'], answers)}

    def replay(model, text, options):
        return dict(model=model, actual_model=model, utc=stamp, elapsed_ms=0, usage=None,
                    finish_reason='stop', status='valid', error=None, answer=lookup[text][MODELS.index(model)])

    settings = Namespace(models=MODELS, runs=1, max_tokens=MAX_TOKENS, timeout=45, concurrency=4)
    snapshot = scan.scan(config, prompt_set, settings, transport=replay, demo=True)
    snapshot['created_utc'] = stamp
    return snapshot


def main():
    config = load(SAMPLE)
    prompt_set = prompts.build(config)
    save(ROOT / '02-visibility-scanner/samples/prompts.json', prompt_set)
    old = fixture(config, prompt_set, '2026-01-05', OLD)
    new = fixture(config, prompt_set, '2026-01-12', NEW)
    samples = ROOT / '03-weekly-diff/samples'
    save(samples / 'old_snapshot.json', old)
    save(samples / 'new_snapshot.json', new)
    examples = ROOT / 'examples'
    measured = load(examples / 'measured-snapshot.json')
    if measured['demo']:
        raise ValueError('Expected a recorded API snapshot.')
    diff.index(measured)
    html, summary = report.render(measured)
    save(examples / 'demo-report.html', html)
    save(examples / 'demo-summary.md', summary)
    save(ROOT / 'docs/index.html', report.render(measured, hosted=True)[0])
    save(ROOT / 'Studio.html', compile_studio())
    diff.compare(old, new, examples)


if __name__ == '__main__':
    main()
