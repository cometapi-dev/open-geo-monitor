# Does AI recommend your brand or your competitors?

Track brand mentions across GPT and Grok. Bring your own API key. No software subscription. API usage costs apply.

**Measures API responses, not consumer search rankings.**

[![Get a CometAPI API key](examples/get-key.svg)](https://www.cometapi.com/quickstart/?utm_source=github&utm_medium=oss_owned&utm_campaign=geo-spy&utm_content=readme_top_cta)

**[View 12 real answers online — no key needed](https://cometapi-dev.github.io/open-geo-monitor/)** · **[Download Studio.html](https://github.com/cometapi-dev/open-geo-monitor/releases/download/v0.2.0-beta.1/Studio.html)**

[Read the summary](examples/demo-summary.md) · [Download the offline report](examples/demo-report.html?raw=1) · [See a synthetic comparison](examples/diff.md)

Open GEO Monitor asks the same buyer questions across models. See which tools come up **before you name them**, then open each answer to check the wording yourself. Built by CometAPI. The software is MIT-licensed; new scans use the CometAPI endpoint.

**We tested our own brand.** CometAPI appeared in **0 of 32** answers when we left the four tracked brands out of the questions, and **16 of 16** when we named all four. These were different questions, not a controlled A/B test. One ambiguous gateway question even drew answers about payments. [See the four-language results, prompts and limitations](examples/four-language-study/README.md).

## Studio · No installation required

**English · Русский · Español · 繁體中文** · v0.2 Beta

![Edit buyer questions, choose an intent and preview the request budget in Studio](examples/studio-review.png)

1. [Download Studio](https://github.com/cometapi-dev/open-geo-monitor/releases/download/v0.2.0-beta.1/Studio.html) and open the saved `Studio.html` in a current Chrome or Edge browser. No Python or terminal needed.
2. Choose the interface and question languages separately. Try the recorded English sample or go to **My projects → Try a synthetic comparison**. Both are free. For a new study, choose a preset or fill in your brand, competitors, category and customer task. Use `Brand | Alias, Other brand` for competitor aliases.
3. Preview questions for free. Edit, remove or paste questions, label buyer intent, then **Save project locally** or **Export project**. Pasted questions start as unbranded. Switch named comparisons to the correct type. The product category and task should be in the question language.
4. For a live scan, check the request count, enter a CometAPI key and choose **Start paid scan**. Scans send the displayed questions directly to CometAPI. No proxy or key storage. With one sample per question, quick mode makes 12 calls and full mode makes 20. Increase the 30-request limit explicitly for larger studies, up to 180 per scan. Stopping cancels pending work only; in-flight requests may still incur charges.
5. Inspect competitor-only answers and the evidence behind them. **Save to history** if not already saved. Choose **My projects → Run again** next week. Keep the original questions and sampling settings. Compare two saved reports or import two compatible JSON snapshots. Different languages are independent studies, not geographic rankings.

<details>
<summary>Saving studies, AI options, review rules and exports</summary>

- **Local history is optional.** The project library stores saved questions and answers in the current browser profile and location. It does not sync across devices. Export a backup before moving the file or clearing browser data. If saving fails, download your report and snapshot directly. Treat exports as business data.
- **Optional AI assistance:** drafting a profile from your description, translating a set or proposing content experiments each sends **one additional paid GPT request** when confirmed. Check the displayed data first. A draft does not crawl websites. Suggestions are hypotheses, not facts or automatic scoring. Save the HTML report to preserve generated ideas.
- **Review:** local phrase rules can miss names, inflections or language mismatches. Suspected off-language answers are excluded and identified in the evidence. Check names with multiple meanings. Editing a matched label creates a reviewed copy; export its snapshot separately. Original labels remain available. Small samples show counts instead of headline percentages. The brief counts answer slots, not unique questions or people.
- **Export:** choose interactive offline HTML, CSV, JSON, or Print / PDF. Expand the evidence you want included before printing. Valid answers are paired by prompt ID, requested model and sample index; different returned model revisions block strict comparison. Start a fresh baseline after changing the question set, language, engine or classifier version.

Live browser scans need network access and browser support for cross-origin requests. If your network blocks them, use the Python quickstart. The Python tools use the standard library only (Python 3.10+).

</details>

## Supabase vs Firebase · December 17, 2026

**Both models mentioned Supabase in all four unbranded answers and Firebase in three.** In this separate English example, the difference came down to one question: what should a solo founder use on a tight budget? Both answers named Supabase and omitted Firebase.

[![Recorded report: Supabase and Firebase across GPT and Grok, 12 of 12 valid answers](examples/measured-report.png)](examples/demo-report.html?raw=1)

| API model requested | Unbranded: Supabase | Unbranded: Firebase | Branded: Supabase / Firebase |
| --- | ---: | ---: | ---: |
| `gpt-6.2-sol` | 4/4 (100%) | 3/4 (75%) | 2/2 · 2/2 |
| `grok-4.7` | 4/4 (100%) | 3/4 (75%) | 2/2 · 2/2 |

**A mention is not a recommendation.** In the separate named-choice question (B1), GPT opened with “I’d choose Supabase.” Grok opened with “Choose Supabase.” Those answers are excluded from the unbranded rates above.

One run, 06:42:35–06:43:06 UTC, 12/12 valid responses, no truncations. The API returned `gpt-6.2-sol-2026-11-17` and `grok-4.7`. A single answer moves the unbranded rate by 25 percentage points. Treat this as a small sample, not a trend.

[Inspect all 12 answers and request metadata](examples/measured-snapshot.json) · [Exact questions](02-visibility-scanner/samples/prompts.json) · [Full score tables](examples/demo-summary.md)

**Try it without a key** from the project folder:

```sh
python run.py --demo
```

Open `output/report.html` in your browser. This replays the recorded API answers offline. The separate [two-week comparison example](examples/diff.html?raw=1) uses **synthetic** data to show the layout; it does not measure a real change.

## Quickstart

For marketing teams, start with [Studio](#studio--no-installation-required). For custom prompt files, repeat sampling or automation, use the following Python instructions.

1. Download this repository and open a terminal in the extracted folder. No package install required.
2. Copy [the sample configuration](01-prompt-builder/samples/supabase-vs-firebase.json) to `brand.json`. Use a generic category and describe the job in gerund form, e.g. “running a customer help desk”. Include alternate names and competitors. Keep names out of the category, scenario and language.
3. Preview the request plan: `python run.py --config brand.json --dry-run`. This sends nothing.
4. [Create a CometAPI API key](https://www.cometapi.com/quickstart/?utm_source=github&utm_medium=oss_owned&utm_campaign=geo-spy&utm_content=readme_quickstart) and set `COMETAPI_API_KEY` in the current environment. Already using `COMETAPI_KEY`? That works too. The first nonempty value wins, with `COMETAPI_API_KEY` taking priority. Never put it in a file. For a hidden prompt in Bash, use `read -rs -p 'Key: ' COMETAPI_API_KEY` then `export COMETAPI_API_KEY`. In PowerShell 7, use `$env:COMETAPI_API_KEY = Read-Host -MaskInput 'Key'`.
5. Run the scan (billable):

```sh
python run.py --config brand.json --out week-1
```

Open `week-1/report.html`. Keep `snapshot.json` for comparisons. Next time, use a fresh output folder:

```sh
python run.py --config brand.json --baseline week-1/snapshot.json --out week-2
```

Omit `--config` to run the Supabase example. Each scan request sends a single question to `https://api.cometapi.com/v1/chat/completions`. No search tools, paid judging or automatic retries. The report loads no external assets. Snapshots include prompts and full answers with credential redaction; review them before sharing.

### Request budget

| Mode | Unbranded + branded | Two models, one run | With optional `--ai` |
| --- | --- | ---: | ---: |
| Quick (default) | 4 + 2 | 12 | 13 |
| `--full` | 7 + 3 | 20 | 21 |

`questions × models × --runs` plus one optional builder request must fit `--max-requests` (30 by default). The whole plan is checked before the first call. `--runs 2` doubles sampling, not generation.

Generated prompts request **at most 100 words** (200 characters in Traditional Chinese). `--max-tokens 1200` sets the request parameter. **It is not a guaranteed limit on reported token usage or cost.** In our December 17 browser run, 9 of 24 Grok responses reported more than 1,200 completion tokens. Confirm actual charges in your account. Truncated answers are excluded. `--timeout 45` sets the socket timeout in seconds; `--concurrency 4` limits parallel scans. `--models gpt-6.2-sol grok-4.7` sets the model list. `--dry-run` validates locally without creating output. If every response is invalid, the report still shows `N/A` and the process exits nonzero.

## Three independent tools

| Tool | Start here | Output |
| --- | --- | --- |
| [01 · Prompt builder](01-prompt-builder/) | Create or edit a stable set of buyer questions. Local by default. | `prompts.json` and SHA-256 fingerprint |
| [02 · Visibility scanner](02-visibility-scanner/) | Reuse a frozen set, including edited or AI-written prompts. | `snapshot.json`, `summary.md`, `report.html` |
| [03 · Weekly diff](03-weekly-diff/) | Compare two snapshots offline. | `diff.md`, `diff.html` |

The root command builds a fresh set each time. When a baseline is supplied, known mismatches stop the run before sampling. With `--ai`, comparing the new wording requires the one builder call. For repeat measurements with custom wording, save the builder output once and use the scanner directly.

## How to read the numbers

- **Mention rate** = valid answers with at least one case-insensitive, word-boundary name or alias match / valid answers in the same model and question type. Repeated mentions count once. Negative and ambiguous mentions still count. Zero valid answers means `N/A`.
- **Unbranded** prompts omit all configured names and aliases. **Branded** prompts name the target and a competitor; their rates are shown separately. The scanner checks the question text again after edits and recalculates the hash.
- **Positive/Recommended**, **Mentioned**, **Negative**, **Needs review** and **Not mentioned** are local, rule-based labels. Expand a question to inspect the matched sentences and the full response. An absence has no matching sentence. “Needs manual check” flags potential factual claims, not proven errors. Generated URLs are not verified citations.
- Refusals, empty answers, truncations and failed requests are excluded and counted separately. Local rules recognize common English, Russian, Spanish and Traditional Chinese phrases. Review ambiguous wording, inflections and names embedded in longer Han expressions. Include spelling variants in your aliases. Language selection does not simulate a physical location.
- The recorded sample retains its original classifier (1.0.0). For new comparisons, start a fresh baseline. Studio and Python use separate classifier version IDs to prevent accidental cross-engine comparisons. The CLI, scheduled reports and weekly diff use English report labels.
- **Model responses are random. A single change is not a trend.** Keep prompts fixed, repeat samples and inspect exclusions. Diffs use only pairs valid at both times. The API may return a different model revision; inspect `actual_model` in the snapshot.

## GitHub Action

[Get a key for GitHub Actions](https://www.cometapi.com/quickstart/?utm_source=github&utm_medium=oss_owned&utm_campaign=geo-spy&utm_content=action_docs). Add `COMETAPI_API_KEY` under **Settings → Secrets and variables → Actions**. In your copy of [the workflow](.github/workflows/weekly-geo-monitor.yml), set `config: brand.json` alongside `baseline:` to use your own file. Otherwise it runs the sample. Choose **Actions → Weekly GEO Monitor → Run workflow**. Each run uses the quick billable plan.

The [composite action](action.yml) accepts `config`, `baseline` and `out`. The workflow looks up the previous successful run on the same branch. With no available artifact, it uploads only the scan bundle as a baseline. Later compatible runs include the diff. Download `geo-report` within 30 days. A mismatch stops comparison; start a new baseline on a fresh branch after changing the measurement design. Artifacts contain full answers and follow repository access permissions.

Only manual dispatch is enabled. Uncomment the two schedule lines to opt in to Monday runs at 08:17 UTC. Permissions are read-only; no results are committed.

## Local checks

```sh
python -B -m unittest discover -s tests -v
python -B scripts/check_repo.py
```

Tests use mocks and local fixtures. `python -B scripts/make_demo.py` renders the saved API sample, the [browser preview](docs/index.html), Studio and the synthetic weekly comparison offline. `python -B scripts/build_studio.py` rebuilds Studio alone from `web/` and the shared language templates. The release check scans files for credential patterns and verifies campaign link destinations and placements. Only the static, key-free example belongs in `docs/`. Studio sends no model requests until you start a paid scan or confirm a paid AI action.

[MIT License](LICENSE)
