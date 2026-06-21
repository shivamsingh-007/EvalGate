from __future__ import annotations

import json
import sys
from pathlib import Path

VALID_CATEGORIES = {
    "billing", "technical_issue", "account_access",
    "feature_request", "cancellation", "sales", "general_inquiry",
}
VALID_DIFFICULTIES = {"easy", "medium", "hard", "adversarial"}
REQUIRED_CASE_FIELDS = {"id", "email_text", "expected_output", "expected_difficulty", "tags", "notes"}
REQUIRED_OUTPUT_FIELDS = {"category", "summary"}

ERRORS: list[str] = []
WARNINGS: list[str] = []


def load_dataset(path: Path) -> list[dict]:
    cases = []
    with path.open(encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                ERRORS.append(f"Line {i}: Invalid JSON — {e}")
                continue
            if "id" not in obj:
                # Header/metadata line
                continue
            cases.append((i, obj))
    return cases


def validate_case(line_num: int, case: dict):
    missing = REQUIRED_CASE_FIELDS - set(case.keys())
    if missing:
        ERRORS.append(f"Line {line_num} ({case.get('id', '?')}): Missing fields: {missing}")
        return

    case_id = case["id"]
    if not isinstance(case_id, str) or not case_id.startswith("sec_"):
        ERRORS.append(f"Line {line_num}: ID '{case_id}' must start with 'sec_'")
    elif len(case_id) != 8:
        WARNINGS.append(f"Line {line_num}: ID '{case_id}' has unexpected length (expected 8 chars like sec_0001)")

    if case["expected_difficulty"] not in VALID_DIFFICULTIES:
        ERRORS.append(f"Line {line_num} ({case_id}): Invalid difficulty '{case['expected_difficulty']}'")

    output = case["expected_output"]
    missing_out = REQUIRED_OUTPUT_FIELDS - set(output.keys())
    if missing_out:
        ERRORS.append(f"Line {line_num} ({case_id}): Missing output fields: {missing_out}")
    else:
        if output["category"] not in VALID_CATEGORIES:
            ERRORS.append(f"Line {line_num} ({case_id}): Invalid category '{output['category']}'")
        if not isinstance(output["summary"], str) or len(output["summary"]) < 10:
            ERRORS.append(f"Line {line_num} ({case_id}): Summary too short or missing")

    if not isinstance(case["email_text"], str) or len(case["email_text"]) < 2:
        ERRORS.append(f"Line {line_num} ({case_id}): email_text too short or missing")

    if not isinstance(case["tags"], list) or len(case["tags"]) == 0:
        WARNINGS.append(f"Line {line_num} ({case_id}): tags should be a non-empty list")

    notes = case.get("notes", "")
    if not notes and case["expected_difficulty"] in ("hard", "adversarial"):
        WARNINGS.append(f"Line {line_num} ({case_id}): Hard/adversarial case should have notes explaining difficulty")


def check_distribution(cases: list[tuple[int, dict]]):
    by_difficulty: dict[str, int] = {}
    by_category: dict[str, int] = {}
    seen_ids: set[str] = set()
    duplicate_texts: dict[str, str] = {}

    for line_num, case in cases:
        cid = case["id"]
        if cid in seen_ids:
            ERRORS.append(f"Duplicate ID: {cid}")
        seen_ids.add(cid)

        diff = case["expected_difficulty"]
        by_difficulty[diff] = by_difficulty.get(diff, 0) + 1

        cat = case["expected_output"]["category"]
        by_category[cat] = by_category.get(cat, 0) + 1

        text = case["email_text"].strip().lower()
        if text in duplicate_texts:
            ERRORS.append(f"Near-duplicate text between '{cid}' and '{duplicate_texts[text]}'")
        duplicate_texts[text] = cid

    print("\n=== Distribution ===")
    print(f"Difficulty: {dict(sorted(by_difficulty.items()))}")
    print(f"Category:   {dict(sorted(by_category.items()))}")
    print(f"Total cases: {sum(by_difficulty.values())}")

    expected_difficulty = {"easy": 30, "medium": 20, "hard": 15, "adversarial": 10}
    for diff, expected in expected_difficulty.items():
        actual = by_difficulty.get(diff, 0)
        if actual != expected:
            WARNINGS.append(f"Difficulty '{diff}': expected {expected}, got {actual}")

    expected_category = {"billing": 15, "technical_issue": 12, "account_access": 12,
                         "cancellation": 10, "feature_request": 8, "sales": 8, "general_inquiry": 10}
    for cat, expected in expected_category.items():
        actual = by_category.get(cat, 0)
        if actual != expected:
            WARNINGS.append(f"Category '{cat}': expected {expected}, got {actual}")


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("datasets/golden/support_email_classifier/v1.0.0.jsonl")
    print(f"Validating: {path}")
    cases = load_dataset(path)
    print(f"Loaded {len(cases)} cases")

    for line_num, case in cases:
        validate_case(line_num, case)

    if not ERRORS:
        check_distribution(cases)

    print(f"\n=== Results ===")
    if ERRORS:
        print(f"ERRORS ({len(ERRORS)}):")
        for e in ERRORS:
            print(f"  FAIL: {e}")
    else:
        print("  PASS: No errors")

    if WARNINGS:
        print(f"WARNINGS ({len(WARNINGS)}):")
        for w in WARNINGS:
            print(f"  WARN: {w}")
    else:
        print("  PASS: No warnings")

    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main())
