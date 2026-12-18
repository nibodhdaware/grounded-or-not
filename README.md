# Grounded or Not

Check a support answer against a short policy. The checker runs locally with Python 3.10+ and the standard library. It needs no keys or downloads.

## Run

Run all five fictional store examples from the repository root.

```sh
python checker.py --demo
```

To check your own answer, replace the two UTF-8 text files below. Repeat the optional `--require` flag for each fact the answer should include. Use one policy sentence per flag.

```sh
python checker.py examples/reference.txt examples/answer.txt --require "Customers pay for return shipping."
```

The JSON report lists claims in answer order. In this example, the 30-day return window is supported, the $10 bonus is unsupported, and the shipping requirement is missing. A required fact counts as covered only when a supported claim matches it.

## How to read a verdict

The checker splits both texts at sentence boundaries, semicolons, newlines, and some uses of “and” or “but” followed by a new clause. It normalizes case, spacing, articles, and common negative contractions.

| Verdict | Rule |
| --- | --- |
| SUPPORTED | The normalized words and values match a policy clause in order. |
| CONTRADICTED | Otherwise matching clauses differ by a single numeric token or the word “not”. |
| UNSUPPORTED | No match meets either rule. The claim may still be true. |

Exact matches take priority. For unsupported claims, `evidence` shows the passage with the largest fraction of shared content tokens across both token sets (Jaccard similarity), or `null` for zero overlap. This helps reviewers see why a related sentence failed to establish a claim.

## Tests

Only the test suite needs pytest.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Limits and next change

“Send it back within a month” will miss the 30-day rule. A changed number can also be compatible with a policy, especially with ranges or upper bounds. Clause splitting can separate a condition from its consequence or miss a second claim. The checker assumes a consistent reference.

I would add tests for inclusive deadlines and amounts, then compare bounds and units before labeling numeric changes as contradictions.
