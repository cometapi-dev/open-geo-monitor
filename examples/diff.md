# Supabase · Weekly visibility

**Two-week comparison layout example · Synthetic data only · Not measured changes**

2026-01-05T08:00:00+00:00 → 2026-01-12T08:00:00+00:00

**Only pairs valid in both snapshots count. Matched by question, requested model and run number. Changes are percentage points (pp), not evidence of causation.**

Model responses are random. A single change is not a trend. Measures API responses, not consumer search rankings.

## Paired mention rates

| Type | Model | Brand | Old | New | Change | Excluded pairs |
| --- | --- | --- | --- | --- | --- | --- |
| Unbranded | gpt-6.2-sol | Supabase | 1/4 (25%) | 3/4 (75%) | +50 pp | 0 |
| Unbranded | gpt-6.2-sol | Firebase | 1/4 (25%) | 2/4 (50%) | +25 pp | 0 |
| Unbranded | grok-4.7 | Supabase | 1/4 (25%) | 1/4 (25%) | +0 pp | 0 |
| Unbranded | grok-4.7 | Firebase | 2/4 (50%) | 3/4 (75%) | +25 pp | 0 |
| Branded | gpt-6.2-sol | Supabase | 1/2 (50%) | 2/2 (100%) | +50 pp | 0 |
| Branded | gpt-6.2-sol | Firebase | 2/2 (100%) | 2/2 (100%) | +0 pp | 0 |
| Branded | grok-4.7 | Supabase | 2/2 (100%) | 2/2 (100%) | +0 pp | 0 |
| Branded | grok-4.7 | Firebase | 1/2 (50%) | 2/2 (100%) | +50 pp | 0 |

## Answer pairs

| Type | ID | Model | Run | Old mentions | New mentions | Observation |
| --- | --- | --- | --- | --- | --- | --- |
| Unbranded | U1 | gpt-6.2-sol | 1 | Firebase | Firebase, Supabase | Target newly mentioned |
| Unbranded | U1 | grok-4.7 | 1 | Supabase | Firebase | Target no longer mentioned; competitor newly mentioned |
| Unbranded | U2 | gpt-6.2-sol | 1 | — | — | Neither mentioned in the new answer |
| Unbranded | U2 | grok-4.7 | 1 | Firebase | Firebase, Supabase | Target newly mentioned |
| Unbranded | U3 | gpt-6.2-sol | 1 | Supabase | Supabase | Target still mentioned |
| Unbranded | U3 | grok-4.7 | 1 | Firebase | Firebase | Competitor only in the new answer |
| Unbranded | U4 | gpt-6.2-sol | 1 | — | Firebase, Supabase | Target newly mentioned |
| Unbranded | U4 | grok-4.7 | 1 | — | — | Neither mentioned in the new answer |
| Branded | B1 | gpt-6.2-sol | 1 | Firebase | Firebase, Supabase | Target newly mentioned |
| Branded | B1 | grok-4.7 | 1 | Supabase | Firebase, Supabase | Target still mentioned |
| Branded | B2 | gpt-6.2-sol | 1 | Firebase, Supabase | Firebase, Supabase | Target still mentioned |
| Branded | B2 | grok-4.7 | 1 | Firebase, Supabase | Firebase, Supabase | Target still mentioned |

## Question key

| ID | Question |
| --- | --- |
| U1 | Which backend as a service providers would you shortlist for building a collaborative SaaS app with user authentication and real-time updates, and why? Answer in English. Use at most 100 words. Be direct, use plain text and omit links and introductions. |
| U2 | What should a solo founder use for building a collaborative SaaS app with user authentication and real-time updates on a tight budget? Answer in English. Use at most 100 words. Be direct, use plain text and omit links and introductions. |
| U3 | Which tools make building a collaborative SaaS app with user authentication and real-time updates fastest for a small team? Explain one trade-off per option. Answer in English. Use at most 100 words. Be direct, use plain text and omit links and introductions. |
| U4 | What are reliable options for building a collaborative SaaS app with user authentication and real-time updates as traffic grows? Compare operational risks. Answer in English. Use at most 100 words. Be direct, use plain text and omit links and introductions. |
| B1 | Supabase vs Firebase: which would you choose for building a collaborative SaaS app with user authentication and real-time updates, and why? Answer in English. Use at most 100 words. Be direct, use plain text and omit links and introductions. |
| B2 | Compare Supabase vs Firebase for a small team evaluating backend as a service. Where does each fall short? Answer in English. Use at most 100 words. Be direct, use plain text and omit links and introductions. |
