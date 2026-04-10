import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.analyzer import analyze_transcript  # noqa: E402
from app.services.cleaner import clean_transcript  # noqa: E402
from app.services.llm_insights import generate_insights  # noqa: E402


def run_test(name: str, condition: bool) -> None:
    if not condition:
        raise AssertionError(f"Test failed: {name}")


def test_refund_not_escalation() -> None:
    transcript = "Hello, billing issue. Refund processed. Thank you for calling."
    analysis = analyze_transcript(clean_transcript(transcript))
    run_test("refund_not_escalation", analysis.get("escalation_detected") is False)


def test_supervisor_escalation() -> None:
    transcript = "I want to speak to a supervisor about this issue."
    analysis = analyze_transcript(clean_transcript(transcript))
    run_test("supervisor_escalation", analysis.get("escalation_detected") is True)


def test_positive_billing_low_risk() -> None:
    transcript = "Hello, billing issue resolved. Refund processed. Have a great day."
    analysis = analyze_transcript(clean_transcript(transcript))
    insights = generate_insights(clean_transcript(transcript), analysis, score=75)
    run_test("positive_billing_low_risk", insights["risk_flag"]["level"] == "low")


def test_negative_escalated_high_risk() -> None:
    transcript = "I am angry. Escalate this to a supervisor. Issue not resolved."
    analysis = analyze_transcript(clean_transcript(transcript))
    insights = generate_insights(clean_transcript(transcript), analysis, score=35)
    run_test("negative_escalated_high_risk", insights["risk_flag"]["level"] == "high")


def main() -> int:
    tests = [
        test_refund_not_escalation,
        test_supervisor_escalation,
        test_positive_billing_low_risk,
        test_negative_escalated_high_risk,
    ]

    for test in tests:
        test()
        print(f"PASS {test.__name__}")

    print("All tests passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
