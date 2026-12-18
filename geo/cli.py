import argparse
import math
import sys
from pathlib import Path

from . import api, diff, prompts, report, scan
from .common import MAX_TOKENS, MODELS, ROOT, SAMPLE, load, redact, save


class SafeParser(argparse.ArgumentParser):
    def error(self, message):
        super().error(redact(message))


def parser_for(command):
    parser = SafeParser(allow_abbrev=False)
    parser.add_argument('--out', type=Path, default=Path('output'), help='output directory')
    if command == 'diff':
        parser.add_argument('old', type=Path)
        parser.add_argument('new', type=Path)
        parser.add_argument('--allow-mismatch', action='store_true')
        return parser
    parser.add_argument('--config', type=Path, default=SAMPLE)
    parser.add_argument('--max-requests', type=int, default=30)
    parser.add_argument('--max-tokens', type=int, default=MAX_TOKENS)
    parser.add_argument('--timeout', type=float, default=45, help='socket timeout in seconds')
    parser.add_argument('--dry-run', action='store_true', help='validate and estimate only')
    if command == 'scan':
        parser.add_argument('--prompts', type=Path, required=True)
    else:
        parser.add_argument('--full', action='store_true', help='build ten questions instead of six')
        parser.add_argument('--ai', action='store_true', help='one GPT call to rewrite unbranded prompts')
    if command != 'build':
        parser.add_argument('--models', nargs='+', default=list(MODELS), help='space- or comma-separated model IDs')
        parser.add_argument('--runs', type=int, default=1)
        parser.add_argument('--concurrency', type=int, default=4)
    if command == 'run':
        parser.add_argument('--baseline', type=Path, help='optional previous snapshot for a strict diff')
        parser.add_argument('--demo', action='store_true', help='replay the recorded API sample offline')
    return parser


def plan(options, count, scanning):
    if options.max_requests < 0 or options.max_tokens < 1 or not math.isfinite(options.timeout) or options.timeout <= 0:
        raise ValueError('Check request limit, token cap and timeout.')
    scans = 0
    if scanning:
        models = [m.strip() for part in options.models for m in part.split(',')]
        if (not all(models) or any(redact(m) != m for m in models) or len(set(models)) != len(models)
                or options.runs < 1 or options.concurrency < 1):
            raise ValueError('Provide distinct models and positive runs and concurrency.')
        options.models = models
        scans = count * len(models) * options.runs
    ai = int(getattr(options, 'ai', False))
    total = scans + ai
    print(redact(f"Estimated requests: {total} ({scans} scan + {ai} AI builder); prompts={count}; "
                 f"models={', '.join(options.models) if scanning else 'none'}; builder={MODELS[0] if ai else 'local'}; "
                 f"timeout={options.timeout:g}s; max_tokens={options.max_tokens}; max_requests={options.max_requests}"))
    if total > options.max_requests:
        raise ValueError('Plan exceeds --max-requests. No requests sent.')
    if options.dry_run:
        print('Dry run: 0 requests sent.')
    return total


def execute(command, args):
    if command == 'diff':
        diff.compare(load(args.old), load(args.new), args.out, args.allow_mismatch)
        print('Wrote diff.md and diff.html.')
        return
    if getattr(args, 'demo', False):
        if args.ai or args.full or args.baseline or args.config != SAMPLE or args.runs != 1 or args.models != list(MODELS):
            raise ValueError('--demo uses the fixed quick sample. Remove custom scan settings.')
        print('Recorded API sample: 0 new requests. Models: ' + ', '.join(MODELS) + '; timeout and max_tokens: N/A (offline).')
        if not args.dry_run:
            report.write_scan(args.out, load(ROOT / 'examples/measured-snapshot.json'))
        return
    config = load(args.config)
    if command == 'scan':
        prompt_set = prompts.validate(load(args.prompts)['prompts'], prompts.brands(config))
    else:
        prompt_set = prompts.build(config, args.full)
    baseline = load(args.baseline) if getattr(args, 'baseline', None) else None
    total = plan(args, len(prompt_set['prompts']), command != 'build')
    if baseline is not None:
        if args.baseline.resolve() == (args.out / 'snapshot.json').resolve():
            raise ValueError('Choose a different --out directory to preserve the baseline.')
        diff.check_design(baseline, scan.design(config, prompt_set, args), pending_ai=args.ai)
        diff.index(baseline)
    if args.dry_run:
        return
    if total:
        api.require_key()
    if getattr(args, 'ai', False):
        prompt_set = prompts.rewrite(prompt_set, config, args)
        if baseline is not None:
            diff.check_design(baseline, scan.design(config, prompt_set, args))
    if command != 'scan':
        save(args.out / 'prompts.json', prompt_set)
        print('Wrote prompts.json.')
    if command == 'build':
        return
    snapshot = scan.scan(config, prompt_set, args)
    report.write_scan(args.out, snapshot)
    print('Wrote snapshot.json, summary.md and report.html.')
    if not any(r['status'] == 'valid' for r in snapshot['records']):
        raise ValueError('No valid answers. Inspect the report; do not promote this baseline.')
    if baseline is not None:
        diff.compare(baseline, snapshot, args.out)
        print('Wrote diff.md and diff.html.')
    elif command == 'run':
        print('No baseline supplied. Baseline snapshot only; no diff generated.')


def main(command='run', argv=None):
    parser = parser_for(command)
    args = parser.parse_args(argv)
    try:
        execute(command, args)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        message = str(exc) if type(exc) is ValueError else 'Check input schema, file paths and output permissions.'
        print('Error:', redact(message), file=sys.stderr)
        return 2
    return 0
