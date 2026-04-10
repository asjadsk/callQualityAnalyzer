import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.analyzer import analyze_transcript  # noqa: E402
from app.services.cleaner import clean_transcript  # noqa: E402
from app.services.scorer import score_call  # noqa: E402


def load_cases(path: Path) -> list[dict]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def evaluate_case(case: dict) -> tuple[bool, list[str]]:
    transcript = case["transcript"]
    expected = case["expected"]

    cleaned = clean_transcript(transcript)
    analysis = analyze_transcript(cleaned)
    scoring = score_call(cleaned, analysis)
    score = scoring["score"]

    mismatches: list[str] = []

    for key, expected_value in expected.items():
        if key == "score_range":
            min_score, max_score = expected_value
            if not (min_score <= score <= max_score):
                mismatches.append(
                    f"score_range expected {min_score}-{max_score}, got {score}"
                )
            continue

        actual_value = analysis.get(key)
        if actual_value != expected_value:
            mismatches.append(
                f"{key} expected {expected_value!r}, got {actual_value!r}"
            )

    return len(mismatches) == 0, mismatches


def main() -> int:
    cases_path = ROOT / "data" / "eval_cases.json"
    cases = load_cases(cases_path)

    passed = 0
    failed = 0

    for case in cases:
        ok, mismatches = evaluate_case(case)
        case_id = case.get("id", "unknown")
        if ok:
            print(f"PASS {case_id}")
            passed += 1
        else:
            print(f"FAIL {case_id}")
            for mismatch in mismatches:
                print(f"  - {mismatch}")
            failed += 1

    total = passed + failed
    print(f"\nSummary: {passed}/{total} passed, {failed} failed")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
