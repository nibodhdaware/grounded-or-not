import json
import subprocess
import sys
from pathlib import Path

import pytest

from checker import EXAMPLES, check

REFERENCE = (EXAMPLES / "reference.txt").read_text(encoding="utf-8")
CASES = json.loads((EXAMPLES / "cases.json").read_text(encoding="utf-8"))
CLI = [sys.executable, str(Path(__file__).resolve().parents[1] / "checker.py")]


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_examples(case):
    results = check(REFERENCE, case["answer"])["claims"]
    assert [item["verdict"] for item in results] == case["expected"]
    for item in results:
        if item["evidence"]:
            assert item["evidence"] in REFERENCE


def test_related_passage_is_not_proof():
    result = check(REFERENCE, "Returns are accepted within 30 days without a receipt.")
    claim = result["claims"][0]
    assert claim["verdict"] == "UNSUPPORTED"
    assert claim["evidence"] == "Returns are accepted within 30 days"


def test_no_evidence():
    assert check(REFERENCE, "Dogs bark.")["claims"][0]["evidence"] is None


def test_contraction_and_decimal():
    result = check("Shipping isn't free. It costs $2.50.", "Shipping is free. It costs $2.75.")
    assert [c["reason"] for c in result["claims"]] == [
        "Opposite negation", "Different numeric value"
    ]


def test_cli_required_facts(tmp_path):
    answer = tmp_path / "answer.txt"
    answer.write_text("REFUNDS take   5 business days. Gift cards are refundable.")
    missing = "Gift cards are not refundable."
    output = subprocess.check_output(
        CLI + [EXAMPLES / "reference.txt", answer, "--require", missing,
               "--require", "Refunds take 5 business days."],
        text=True,
    )
    assert json.loads(output)["missing"] == [missing]


def test_demo_from_another_directory(tmp_path):
    report = json.loads(subprocess.check_output(CLI + ["--demo"], cwd=tmp_path))
    assert list(report) == [case["name"] for case in CASES]


def test_empty_file(tmp_path):
    empty = tmp_path / "empty.txt"
    empty.write_text(" ")
    result = subprocess.run(CLI + [EXAMPLES / "reference.txt", empty], capture_output=True)
    assert result.returncode == 2
    assert b"contains no text" in result.stderr


@pytest.mark.parametrize("policy, claim", [
    ("If a product is defective, returns are free and customers receive a prepaid label.",
     "Customers receive a prepaid label."),
    ("Returns are free and shipping costs $5 unless you are a member.",
     "Returns are free."),
    ("Returns are accepted within 30 days\nonly for unopened products.",
     "Returns are accepted within 30 days."),
    ("Returns are free and shipping is free only when the item is damaged.",
     "Shipping is free."),
])
def test_conditions_stay_with_evidence(policy, claim):
    result = check(policy, claim)["claims"][0]
    assert result["verdict"] == "UNSUPPORTED"
    assert result["evidence"] == policy.rstrip(".")
    assert check(policy, policy)["claims"][0]["verdict"] == "SUPPORTED"


@pytest.mark.parametrize("policy, answer", [
    ("Refunds take 5 business days.", "Refunds take five business days."),
    ("Shipping costs $5.00.", "Shipping costs $5."),
    ("Returns are accepted within 30 days.", "Returns are accepted within thirty days."),
    ("Fees total $1,200.50.", "Fees total $1200.5."),
])
def test_equivalent_numbers(policy, answer):
    assert check(policy, answer)["claims"][0]["verdict"] == "SUPPORTED"


@pytest.mark.parametrize("answer, expected", [
    ("Shipping costs $5.01.", "CONTRADICTED"),
    ("Shipping costs €5.", "UNSUPPORTED"),
    ("Shipping costs $5 per item.", "UNSUPPORTED"),
])
def test_amount_details(answer, expected):
    assert check("Shipping costs $5.", answer)["claims"][0]["verdict"] == expected


def test_mixed_claims_with_cost():
    answer = "Returns are accepted within 30 days and shipping costs $5."
    results = check(REFERENCE, answer)["claims"]
    assert [(c["claim"], c["verdict"]) for c in results] == [
        ("Returns are accepted within 30 days", "SUPPORTED"),
        ("shipping costs $5", "UNSUPPORTED"),
    ]


def test_compound_requirement():
    fact = "Returns are accepted within 30 days and refunds take 5 business days."
    answer = "Returns are accepted within 30 days. Refunds take five business days."
    assert check(fact, answer, [fact])["missing"] == []
    assert check(fact, "Refunds take 5 business days.", [fact])["missing"] == [fact]
