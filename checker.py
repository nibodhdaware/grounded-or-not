"""Conservative, sentence-based checks for short policy answers."""

import argparse
import json
import re
from pathlib import Path

EXAMPLES = Path(__file__).parent / "examples"
# Split conjunctions only when the next clause appears to have its own verb.
BOUNDARY = re.compile(
    r"[.!?]+(?=\s|$)|[;\n]+|,?\s+(?:and|but)\s+"
    r"(?=(?:[\w'-]+\s+){1,4}(?:are|is|can|must|will|take|include|receive|pay)\b)",
    re.I,
)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
TOKEN = re.compile(r"\d+(?:[.,]\d+)*|\w+|[^\w\s,]", re.UNICODE)
COMMON = set("a an the is are be can must will not to for of in within and".split())


def claims(text):
    return [part.strip() for part in BOUNDARY.split(text) if part.strip()]


def tokens(text):
    text = text.strip().rstrip(".!?;").casefold().replace("’", "'")
    text = text.replace("can't", "can not").replace("won't", "will not")
    text = text.replace("n't", " not").replace("cannot", "can not")
    return [t for t in TOKEN.findall(text) if t not in {"a", "an", "the"}]


def conflict(left, right):
    """Recognize one changed detail in otherwise identical wording."""
    if len(left) == len(right):
        changes = [(a, b) for a, b in zip(left, right) if a != b]
        if len(changes) == 1 and all(NUMBER.fullmatch(t) for t in changes[0]):
            return "Different numeric value"
    if left.count("not") + right.count("not") == 1:
        if [t for t in left if t != "not"] == [t for t in right if t != "not"]:
            return "Opposite negation"
    return None


def judge(claim, passages):
    words = tokens(claim)
    terms = set(words) - COMMON
    best_score, closest = 0, None
    contradiction = None
    for passage, other in passages:
        if words and words == other:
            return "SUPPORTED", passage, "Matching wording"
        if reason := conflict(words, other):
            contradiction = ("CONTRADICTED", passage, reason)
        candidates = set(other) - COMMON
        overlap = terms & candidates
        if overlap:
            score = len(overlap) / len(terms | candidates)
            if score > best_score:
                best_score, closest = score, passage

    if contradiction:
        return contradiction
    reason = "Only partial overlap" if closest else "No relevant match"
    return "UNSUPPORTED", closest, reason


def check(reference, answer, required=()):
    """Return per-claim decisions and any required facts lacking support in the answer."""
    passages = [(p, tokens(p)) for p in claims(reference)]
    results = []
    covered = set()
    for claim in claims(answer):
        verdict, evidence, reason = judge(claim, passages)
        results.append(dict(claim=claim, verdict=verdict, evidence=evidence, reason=reason))
        if verdict == "SUPPORTED":
            covered.add(tuple(tokens(claim)))
    missing = [fact for fact in required if tuple(tokens(fact)) not in covered]
    return {"claims": results, "missing": missing}


def read(path):
    text = path.read_text(encoding="utf-8")
    if not claims(text):
        raise ValueError(f"{path} contains no text")
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, nargs="?")
    parser.add_argument("answer", type=Path, nargs="?")
    parser.add_argument("--demo", action="store_true", help="run the five examples")
    parser.add_argument("--require", action="append", default=[], help="one required fact (repeatable)")
    args = parser.parse_args()
    try:
        if args.demo:
            if args.reference or args.answer or args.require:
                parser.error("use --demo alone")
            reference = read(EXAMPLES / "reference.txt")
            cases = json.loads(read(EXAMPLES / "cases.json"))
            report = {case["name"]: check(reference, case["answer"]) for case in cases}
        else:
            if not args.reference or not args.answer:
                parser.error("provide reference and answer files or use --demo")
            report = check(read(args.reference), read(args.answer), args.require)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
