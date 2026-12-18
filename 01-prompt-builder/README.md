# 01 · Prompt builder

From the repository root, with Python 3.10+:

```sh
python 01-prompt-builder/build_prompts.py --config 01-prompt-builder/samples/supabase-vs-firebase.json --out output/questions
```

The [input](samples/supabase-vs-firebase.json) has a brand, aliases, industry, scenario, competitors (strings or objects with `name` and `aliases`) and language. Set `language` to `en`, `ru`, `es` or `zh-Hant` to use English, Russian, Spanish or Traditional Chinese templates. The original names `English`, `Russian`, `Spanish` and `Traditional Chinese` also work. Other languages use English templates with an answer-language instruction. Write `industry` and `scenario` in the requested language with no product names. Free text is inserted verbatim.

Compare `output/questions/prompts.json` with [the expected output](../02-visibility-scanner/samples/prompts.json). Quick mode produces four unbranded and two branded questions. `--full` produces seven and three. Local generation makes zero requests.

`--ai` uses one billable `gpt-6.2-sol` request to rewrite the unbranded questions. Set `COMETAPI_API_KEY` (or its fallback `COMETAPI_KEY`) in your environment first. Preview with `--ai --dry-run`. The builder enforces `--max-requests`, `--max-tokens` and `--timeout`. Malformed, truncated, duplicate or brand-leaking rewrites stop the build. There is no retry. Both template and AI questions ask for at most 100 words (200 characters in Traditional Chinese). The instruction is part of the hashed prompt text.

Edit `text` if needed. Keep each `id` unique and each `kind` either `unbranded` or `branded`. The scanner rechecks the text and hashes the ordered prompt objects using compact, sorted-key UTF-8 JSON and SHA-256. Save the set for subsequent scans. The builder and scanner share the repository's `geo/` library.
