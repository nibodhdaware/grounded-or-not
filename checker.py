"""Conservative, sentence-based checks for short policy answers."""

import argparse
import json
import re
from decimal import Decimal
from pathlib import Path

EXAMPLES = Path(__file__).parent / "examples"
SENTENCE = re.compile(r"[.!?]+(?=\s|$)|\n\s*\n")
CONDITION = re.compile(r"\b(?:if|unless|only|when|except|provided|subject to)\b", re.I)
# Look for a new subject and a common policy verb after a conjunction.
CLAUSE = re.compile(
    r"[;\n]+|,?\s+(?:and|but)\s+(?=(?:[\w'-]+\s+){1,4}"
    r"(?:are|is|can|must|will|takes?|includes?|receives?|pays?|costs?|ships?|applies|apply)\b)",
    re.I,
)
NUMBER = re.compile(r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
TOKEN = re.compile(NUMBER.pattern + r"|\w+|[^\w\s,]")
SMALL = (
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
NUMBER_WORDS = {word: str(i) for i, word in enumerate(SMALL)}
NUMBER_WORDS.update({word: str(i * 10) for i, word in enumerate(TENS, 2)})
COMMON = set("a an the is are be can must will not to for of in within and".split())


def claims(text):
    result = []
    for sentence in SENTENCE.split(text):
        # Splitting a conditional can turn a limited benefit into a blanket promise.
        parts = [sentence] if CONDITION.search(sentence) else CLAUSE.split(sentence)
        result.extend(part.strip() for part in parts if part.strip())
    return result


def normalize_number(token):
    if not NUMBER.fullmatch(token):
        return NUMBER_WORDS.get(token, token)
    value = format(Decimal(token.replace(",", "")), "f")
    return value.rstrip("0").rstrip(".") if "." in value else value


def tokens(text):
    text = text.strip().rstrip(".!?;").casefold().replace("’", "'")
    text = text.replace("can't", "can not").replace("won't", "will not")
    text = text.replace("n't", " not").replace("cannot", "can not")
    return [normalize_number(t) for t in TOKEN.findall(text) if t not in {"a", "an", "the"}]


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
    for passage, reference_tokens in passages:
        if words and words == reference_tokens:
            return "SUPPORTED", passage, "Matching normalized wording"
        if reason := conflict(words, reference_tokens):
            contradiction = ("CONTRADICTED", passage, reason)
        candidates = set(reference_tokens) - COMMON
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
    missing = [
        fact for fact in required
        if any(tuple(tokens(part)) not in covered for part in claims(fact))
    ]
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
    parser.add_argument("--demo", action="store_true", help="run the examples")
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
