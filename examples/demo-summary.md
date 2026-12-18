# Supabase vs Firebase · 2026-12-17T06:43:06+00:00

Model responses are random. A single change is not a trend. Measures API responses, not consumer search rankings.

Mention rate counts any alias match once per valid answer, including negative and ambiguous mentions. Branded prompts name the products. No search: generated URLs are not verified citations.

## Unbranded

| Model | Brand | Mention rate | Positive/Recommended | Mentioned | Negative | Needs review | Not mentioned |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6.2-sol | Supabase | 4/4 (100%) | 0 | 4 | 0 | 0 | 0 |
| gpt-6.2-sol | Firebase | 3/4 (75%) | 0 | 3 | 0 | 0 | 1 |
| grok-4.7 | Supabase | 4/4 (100%) | 0 | 3 | 0 | 1 | 0 |
| grok-4.7 | Firebase | 3/4 (75%) | 0 | 2 | 0 | 1 | 1 |

## Branded

| Model | Brand | Mention rate | Positive/Recommended | Mentioned | Negative | Needs review | Not mentioned |
| --- | --- | --- | --- | --- | --- | --- | --- |
| gpt-6.2-sol | Supabase | 2/2 (100%) | 1 | 0 | 0 | 1 | 0 |
| gpt-6.2-sol | Firebase | 2/2 (100%) | 0 | 0 | 0 | 2 | 0 |
| grok-4.7 | Supabase | 2/2 (100%) | 1 | 1 | 0 | 0 | 0 |
| grok-4.7 | Firebase | 2/2 (100%) | 0 | 1 | 0 | 1 | 0 |

## Answer quality

| Model | Prompt type | Valid | Refused | Empty | Truncated | Failed |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-6.2-sol | Unbranded | 4 | 0 | 0 | 0 | 0 |
| gpt-6.2-sol | Branded | 2 | 0 | 0 | 0 | 0 |
| grok-4.7 | Unbranded | 4 | 0 | 0 | 0 | 0 |
| grok-4.7 | Branded | 2 | 0 | 0 | 0 | 0 |

Prompt SHA-256: a86a01930d94ba197f3f420cd5e335e75cf5286ab2525f682cdcc5dd0bbd6dd2 · Classifier: 1.0.0 · Runs: 1 · max_tokens: 1200
