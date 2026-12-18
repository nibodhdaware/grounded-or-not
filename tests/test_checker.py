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
