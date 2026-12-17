
from evaluation.dataset import EVALUATION_CASES
from app.services.extraction import extract_actions


def calculate_metrics(y_true, y_pred):
    tp = sum(
        actual and predicted
        for actual, predicted in zip(y_true, y_pred)
    )

    fp = sum(
        not actual and predicted
        for actual, predicted in zip(y_true, y_pred)
    )

    fn = sum(
        actual and not predicted
        for actual, predicted in zip(y_true, y_pred)
    )

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall
        else 0.0
    )

    return {
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
    }


def main():
    predictions = [
        extract_actions(case["text"])
        for case in EVALUATION_CASES
    ]

    for label, output_field in [
        ("meeting", "meeting_requested"),
        ("complaint", "complaint_detected"),
    ]:
        expected = [
            case[label] for case in EVALUATION_CASES
        ]

        predicted = [
            result[output_field] for result in predictions
        ]

        metrics = calculate_metrics(expected, predicted)

        print(f"\n{label.upper()}")
        print(metrics)

        for index, (actual, prediction) in enumerate(
            zip(expected, predicted), start=1
        ):
            if actual != prediction:
                print(
                    f"  Case {index}: "
                    f"expected={actual}, predicted={prediction}"
                )


if __name__ == "__main__":
    main()
