# 02 · Visibility scanner

From the repository root, validate the [fixed questions](samples/prompts.json) and [brand configuration](../01-prompt-builder/samples/supabase-vs-firebase.json) without a key:

```sh
python 02-visibility-scanner/scan.py --config 01-prompt-builder/samples/supabase-vs-firebase.json --prompts 02-visibility-scanner/samples/prompts.json --dry-run
```

Expect 12 planned requests and zero sent. For a live run, set `COMETAPI_API_KEY` (or its fallback `COMETAPI_KEY`) in your environment, remove `--dry-run` and add `--out output/scan`. Default settings: `--models gpt-6.2-sol grok-4.7 --runs 1 --concurrency 4 --max-tokens 1200 --timeout 45 --max-requests 30`. Only scan calls count in this standalone invocation. To include an AI builder call in the same budget use `python run.py --ai` instead.

Inspect `report.html` locally. Each question expands to show full answers, matching sentences, response metadata and exclusions. `summary.md` separates unbranded and branded rates. `snapshot.json` contains all sampling slots; `model` is the requested ID, `actual_model` and `usage` are null when unreported. UTC timestamps mark request start. Missing evidence indicates no alias match; excluded answers have no assessments.

Recorded on December 17, 2026 (UTC): [API snapshot](../examples/measured-snapshot.json), [summary](../examples/demo-summary.md), [interactive report](../examples/demo-report.html?raw=1). Run `python run.py --demo` to replay the recorded data with no new API calls. The two-week comparison in `03-weekly-diff` uses separate synthetic samples.
