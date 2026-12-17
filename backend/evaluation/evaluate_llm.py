
import time

from evaluation.dataset import EVALUATION_CASES
from evaluation.evaluate_baseline import calculate_metrics
from app.services.extraction import extract_actions
from app.services.llm_extraction import extract_call_actions


def main():
    results = []

    start = time.monotonic()

    for index, case in enumerate(EVALUATION_CASES, start=1):
        text = case["text"]

        baseline = extract_actions(text)
        llm = extract_call_actions(text).model_dump()

        results.append({
            "expected": case,
            "baseline": baseline,
            "llm": llm,
        })

        meeting_correct = (
            llm["meeting_requested"] == case["meeting"]
        )

        complaint_correct = (
            llm["complaint_detected"] == case["complaint"]
        )

        print(
            f"Case {index}: "
            f"meeting={meeting_correct}, "
            f"complaint={complaint_correct}"
        )

    elapsed = time.monotonic() - start

    tasks = [
        ("meeting", "meeting_requested"),
        ("complaint", "complaint_detected"),
    ]

    for label, field in tasks:
        expected = [
            item["expected"][label]
            for item in results
        ]

        baseline_predictions = [
            item["baseline"][field]
            for item in results
        ]

        llm_predictions = [
            item["llm"][field]
            for item in results
        ]

        print(f"\n{label.upper()}")

        print(
            "Baseline:",
            calculate_metrics(
                expected,
                baseline_predictions,
            ),
        )

        print(
            "Qwen3:",
            calculate_metrics(
                expected,
                llm_predictions,
            ),
        )

        for index, (actual, predicted) in enumerate(
            zip(expected, llm_predictions), start=1
        ):
            if actual != predicted:
                print(
                    f"LLM error in case {index}: "
                    f"expected={actual}, "
                    f"predicted={predicted}"
                )

    print(f"\nTotal evaluation time: {elapsed:.2f}s")


if __name__ == "__main__":
    main()
