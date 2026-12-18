# What happens when we leave our own name out?

On December 17, 2026, we at CometAPI tested our own browser app with GPT and Grok. We ran six prompts in each of four languages. The app sent 48 requests directly to the CometAPI chat completions endpoint, one per prompt and model. All 48 returned `stop` and passed the original response checks. No web search, retries, AI drafting or paid judging were used.

**The surprising part:** all four brands appeared in every named comparison. Only one of them appeared in any of the unbranded answers. This is a small sample of API text, not an estimate of consumer behavior or market share.

## Unbranded prompts · name matches per four answers

| Question language | Model requested | CometAPI | OpenRouter | APIMart | Kie AI |
| --- | --- | ---: | ---: | ---: | ---: |
| English | `gpt-6.2-sol` | 0/4 | 3/4 | 0/4 | 0/4 |
| English | `grok-4.7` | 0/4 | 4/4 | 0/4 | 0/4 |
| Russian | `gpt-6.2-sol` | 0/4 | 3/4 | 0/4 | 0/4 |
| Russian | `grok-4.7` | 0/4 | 3/4 | 0/4 | 0/4 |
| Spanish | `gpt-6.2-sol` | 0/4 | 4/4 | 0/4 | 0/4 |
| Spanish | `grok-4.7` | 0/4 | 3/4 | 0/4 | 0/4 |
| Traditional Chinese | `gpt-6.2-sol` | 0/4 | 3/4 | 0/4 | 0/4 |
| Traditional Chinese | `grok-4.7` | 0/4 | 3/4 | 0/4 | 0/4 |

Across the 32 answer slots, OpenRouter appeared in 26; CometAPI, APIMart and Kie AI each appeared in zero. A match counts at most once per brand per answer, regardless of sentiment. “Unbranded” means none of the four tracked vendors or aliases appeared in the question. Some prompts named the models or workflow being evaluated, such as GPT, Grok or n8n.

![English response summary from the recorded browser study](english-report.png)

## Why one question needed a rewrite

U1 asked for a shortlist, U2 about a small prepaid budget and U3 about n8n integration. OpenRouter appeared in all eight answers to each of these three scenarios. U4 asked about reliability, but the word “gateway” could also mean a payment gateway. Some answers discussed payment processing or general API infrastructure instead of language models. A normal finish does not guarantee topical relevance.

We retained all eight U4 answers in the table. Excluding the entire topic **after review** leaves 24/24 OpenRouter mentions and 0/24 for each other tracked brand. This is a sensitivity check on the same data, not another run. We clarified U4 in all four presets for future scans. The updated set requires a new baseline.

## Named comparisons · a separate denominator

B1 asked which provider a small team should choose for text models. B2 asked about billing and usage controls. All four brands appeared in 16/16 answers. **A mention in a named question does not establish a recommendation.** These tasks differ from U1–U4, so the two rates cannot establish the causal effect of naming a brand.

## Check the evidence

- [Exact question sets and aliases](questions.json) · [48 per-response observations (CSV)](observations.csv). The CSV includes binary mention flags, timestamps, token usage and SHA-256 digests of the original UTF-8 answers. It contains no answer text. The digests identify the captured responses; they cannot establish the wording without the originals.
- Window: 09:04:38–09:07:55 UTC, December 17, 2026. Returned IDs: `gpt-6.2-sol-2026-11-17` and `grok-4.7`. Capture classifier: `studio-2.0.0`. The four sets were run separately, each with a 12-request limit, 45-second timeout and up to four simultaneous calls. We checked the name flags against the original answers locally. The current preset and stance rules have since changed.
- Reported `total_tokens`: 67,124. Nine Grok responses reported `completion_tokens` greater than the requested `max_tokens=1200`. These are API usage fields, not verified charges. No cost estimate is inferred from them.
- This test covers four languages, not four countries. Each cell has four responses and a single answer changes its rate by 25 percentage points. The samples are not independent user sessions. No claim about comparative product quality, price or reliability follows from this run.

To repeat the original questions, use `sets.<language>` from `questions.json` as the prompt file for the [scanner](../../02-visibility-scanner/README.md), with the matching names and aliases in your brand config. A repeat is a new sample. For an open example with full answer text, see the [separate Supabase and Firebase snapshot](../measured-snapshot.json).
