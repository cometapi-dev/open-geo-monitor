# 03 · Weekly diff

From the repository root, compare two synthetic snapshots for free:

```sh
python 03-weekly-diff/diff.py 03-weekly-diff/samples/old_snapshot.json 03-weekly-diff/samples/new_snapshot.json --out output/weekly
```

Compare `output/weekly/diff.md` and `diff.html` with the [expected Markdown](../examples/diff.md) and [offline HTML](../examples/diff.html?raw=1). In U1 the synthetic GPT answer newly mentions the target. The Grok example stops mentioning it and newly mentions a competitor. U2 has a pair with neither brand in the new answer. These are textual observations, not evidence of displacement.

Strict mode requires matching question hashes, requested model lists, runs, classifier versions, brand definitions, target, token caps and demo status. It also checks the language and review status where available, and requires matching returned model IDs for valid pairs. It checks the stored question hash and rejects missing or duplicate slots. Only pairs valid at both times enter rates. Run indices align independent samples, not deterministic seeds. Change is shown in percentage points. `--allow-mismatch` shows a warning and separate tables without change claims; it does not repair corrupt data.

See the [manual workflow](../.github/workflows/weekly-geo-monitor.yml) and [setup instructions](../README.md#github-action). On first run, the workflow stores a baseline artifact without running the diff. The workflow does not push to the repository.
