# Remote Eligibility

A small Python tool for job boards and personal job trackers. It answers one question: **do this listing's stated location rules allow someone based in my country?** A remote job can still be country-restricted.

## Try it

Requires Python 3.10+. No dependencies, accounts, or network access.

```sh
python -m remote_eligibility --country IN examples/jobs.jsonl
python -m unittest -v
```

On Windows, try `py -3` in place of `python`. Omit the filename to read newline-delimited JSON (JSONL) from standard input. Each output line contains the input `id`, a `status`, and a machine-readable `reason`.

## Input fields

| Field | Meaning |
| --- | --- |
| `id` | Optional job identifier, echoed in the result. |
| `work_mode` | `remote`, `hybrid`, `onsite`, or `unknown`. |
| `allowed_countries` | Explicit allowlist of two-letter country codes. An omitted or empty list does not imply worldwide eligibility. |
| `excluded_countries` | Explicit denylist. An exclusion overrides an inclusion. |
| `worldwide` | Set to `true` only when the posting explicitly permits applicants worldwide. It never overrides a country restriction. |
| `needs_review` | Set to `true` if additional conditions need checking, such as a time-zone rule or ambiguous work-authorization wording. |

The command returns exit code 0 on a clean read, 1 if any rows are malformed (valid rows still produce output), and 2 for argument or file errors.

## Using it as a library

```python
from remote_eligibility import classify

decision = classify("IN", {"work_mode": "remote", "allowed_countries": ["US"]})
print(decision.status)  # ineligible
```

## Limits

The checker does not scrape websites, parse job descriptions, verify whether a vacancy is still open, or decide visa or employment eligibility. It evaluates the structured rules you provide, not employer intent. Use the review status for incomplete records and check the original listing before applying. Examples are synthetic.

## Contributing

For a new eligibility edge case, add a synthetic test and describe the expected outcome. Please don't include private job-feed data or credentials.

MIT licensed; see [LICENSE](LICENSE).
