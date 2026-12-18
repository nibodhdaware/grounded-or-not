# Grounded or Not

Check a support answer against a short policy. The checker runs locally with Python 3.10+ and the standard library. It needs no keys or downloads.

[Try the live Streamlit demo](https://nibodhdaware.github.io/grounded-or-not/)

Choose an example or edit either text box, then click outside the box to refresh the verdicts. Expand **Required facts** to check for omissions. GitHub Pages serves the app using Stlite, which downloads Python on the first visit and runs the checker in your browser.

## Run the CLI

Run all six fictional store examples from the repository root.

```sh
python checker.py --demo
```

To check your own answer, pass the paths to your policy and answer as UTF-8 text files. Repeat the optional `--require` flag for each fact the answer should include. Use one policy sentence per flag.

```sh
python checker.py examples/reference.txt examples/answer.txt --require "Customers pay for return shipping."
```

The report keeps the claims in answer order. The policy mentions refunds but gives no evidence for the bonus.

```json
{
  "claims": [
    {
      "claim": "Returns are accepted within 30 days",
      "verdict": "SUPPORTED",
      "evidence": "Returns are accepted within 30 days",
      "reason": "Matching normalized wording"
    },
    {
      "claim": "refunds include a $10 bonus",
      "verdict": "UNSUPPORTED",
      "evidence": "Refunds take 5 business days",
      "reason": "Only partial overlap"
    }
  ],
  "missing": [
    "Customers pay for return shipping."
  ]
}
```

## Design decisions

- **Prefer a missed match to a false promise.** A customer might pay for shipping expecting reimbursement. A reviewer can check a flagged claim, but a false approval may reach the customer unchecked.
- **Use overlap to find evidence.** Jaccard similarity divides the number of shared content terms by the number of distinct terms across both passages. “Gift cards are refundable” and “Gift cards are not refundable” share every content term. The verdict therefore checks word order, negation and values separately from retrieval.
- **Keep conditions attached.** The checker splits sentences at punctuation and blank lines. Within a sentence it recognizes semicolons, line breaks and some independent clauses joined by “and” or “but”. It skips this second split when it spots qualifiers such as “if”, “unless” or “only”. That keeps a prepaid label for defective products from becoming a promise to everyone.
- **Specify required facts explicitly.** The answer alone cannot tell us which policy details the customer needs. Each requirement uses the same splitting and normalization as the answer. If any part lacks a supported match, the original requirement appears in `missing`.

## How to read a verdict

The checker normalizes case, spacing, articles, common negative contractions, single-word numbers from zero to nineteen and multiples of ten through ninety. It uses decimal arithmetic for US-formatted values, so $5 and $5.00 match. Currency signs and units still matter.

| Verdict | Rule |
| --- | --- |
| SUPPORTED | The normalized words and values match a policy clause in order. |
| CONTRADICTED | Otherwise matching clauses differ by a single numeric token or the word “not”. |
| UNSUPPORTED | No match meets either rule. The claim may still be true. |

Exact matches take priority. For unsupported claims, `evidence` shows the passage with the largest fraction of shared content tokens across both token sets (Jaccard similarity), or `null` for zero overlap. This helps reviewers see why a related sentence failed to establish a claim.

## Run the optional Streamlit app locally

```sh
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

## Tests

Install the optional Streamlit dependency above to include the UI tests. The CLI tests need only pytest.

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

## Limits and next change

“Send it back within a month” will miss the 30-day rule. A changed number can be compatible with a range or upper bound. The clause rules can miss a second claim or an unfamiliar condition. The checker assumes a consistent policy and cannot combine evidence from separate sentences.

I would add tests for inclusive deadlines and amounts, then compare bounds and units before labeling numeric changes as contradictions.
