
import argparse
import json
import time
from pathlib import Path

from agents.orchestrator import Orchestrator


ROUTES = [
    "conversation",
    "research",
    "document",
    "task",
    "research_then_task"
]

BASE_DIR = Path(__file__).resolve().parent
DATASET_FILE = BASE_DIR / "routing_dataset.json"
REPORT_FILE = BASE_DIR / "routing_evaluation_report.json"


def calculate_metrics(expected, predicted):
    """Calculate accuracy, macro precision, recall, F1 and confusion matrix."""

    if len(expected) != len(predicted):
        raise ValueError("Expected and predicted lengths must match.")

    if not expected:
        raise ValueError("Evaluation data cannot be empty.")

    invalid_route = "__invalid__"

    # Validate expected labels.
    invalid_expected = set(expected) - set(ROUTES)

    if invalid_expected:
        raise ValueError(
            f"Dataset contains unsupported expected routes: "
            f"{sorted(invalid_expected)}"
        )

    # Convert unsupported predictions into a common invalid category.
    normalized_predictions = [
        route if route in ROUTES else invalid_route
        for route in predicted
    ]

    correct = sum(
        actual == prediction
        for actual, prediction in zip(expected, normalized_predictions)
    )

    accuracy = correct / len(expected)

    # Include invalid predictions in the confusion matrix.
    confusion = {
        route: {
            predicted_route: 0
            for predicted_route in ROUTES + [invalid_route]
        }
        for route in ROUTES
    }

    for actual, prediction in zip(expected, normalized_predictions):
        confusion[actual][prediction] += 1

    per_route = {}

    for route in ROUTES:
        true_positive = sum(
            actual == route and prediction == route
            for actual, prediction in zip(
                expected, normalized_predictions
            )
        )

        false_positive = sum(
            actual != route and prediction == route
            for actual, prediction in zip(
                expected, normalized_predictions
            )
        )

        false_negative = sum(
            actual == route and prediction != route
            for actual, prediction in zip(
                expected, normalized_predictions
            )
        )

        precision = (
            true_positive / (true_positive + false_positive)
            if true_positive + false_positive else 0
        )

        recall = (
            true_positive / (true_positive + false_negative)
            if true_positive + false_negative else 0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        per_route[route] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "support": sum(item == route for item in expected)
        }

    # Macro averages across all five supported routes.
    # This keeps the metric definition consistent across datasets.
    macro_precision = sum(
        values["precision"] for values in per_route.values()
    ) / len(ROUTES)

    macro_recall = sum(
        values["recall"] for values in per_route.values()
    ) / len(ROUTES)

    macro_f1 = sum(
        values["f1_score"] for values in per_route.values()
    ) / len(ROUTES)

    return {
        "sample_count": len(expected),
        "correct_predictions": correct,
        "accuracy": round(accuracy, 4),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "macro_f1_score": round(macro_f1, 4),
        "per_route": per_route,
        "confusion_matrix": confusion
    }


def run_evaluation(limit=None, delay=0):
    """Evaluate real Gemini routing against labelled requests."""

    if limit is not None and limit <= 0:
        raise ValueError("Evaluation limit must be greater than zero.")

    if delay < 0:
        raise ValueError("Evaluation delay cannot be negative.")

    with DATASET_FILE.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    if not isinstance(dataset, list) or not dataset:
        raise ValueError("Routing dataset must be a non-empty JSON list.")

    for index, sample in enumerate(dataset):
        if (
            not isinstance(sample, dict)
            or not isinstance(sample.get("request"), str)
            or not sample["request"].strip()
            or sample.get("expected_route") not in ROUTES
        ):
            raise ValueError(
                f"Invalid routing dataset entry at index {index}."
            )

    if limit is not None:
        dataset = dataset[:limit]

    orchestrator = Orchestrator()

    expected = []
    predicted = []
    results = []

    start_time = time.perf_counter()

    print(f"Starting evaluation with {len(dataset)} requests.")

    for index, sample in enumerate(dataset, start=1):
        request = sample["request"]
        expected_route = sample["expected_route"]

        print(f"\n[{index}/{len(dataset)}] Evaluating: {request}")

        request_start = time.perf_counter()

        try:
            predicted_route = orchestrator.classify_intent(request)

        except Exception as error:
            predicted_route = "__invalid__"
            print(f"Routing evaluation failed: {error}")

        duration_ms = (
            time.perf_counter() - request_start
        ) * 1000

        if predicted_route not in ROUTES:
            predicted_route = "__invalid__"

        is_correct = predicted_route == expected_route

        expected.append(expected_route)
        predicted.append(predicted_route)

        results.append({
            "request": request,
            "expected_route": expected_route,
            "predicted_route": predicted_route,
            "correct": is_correct,
            "duration_ms": round(duration_ms, 2)
        })

        print(
            f"Expected: {expected_route} | "
            f"Predicted: {predicted_route} | "
            f"Correct: {is_correct} | "
            f"Time: {duration_ms:.2f} ms"
        )

        if delay and index < len(dataset):
            time.sleep(delay)

    total_duration = (
        time.perf_counter() - start_time
    ) * 1000

    metrics = calculate_metrics(expected, predicted)

    average_routing_time = sum(
        item["duration_ms"] for item in results
    ) / len(results)

    report = {
        "evaluation_type": "live_gemini_routing",
        "timestamp": time.strftime(
            "%Y-%m-%dT%H:%M:%S"
        ),
        "total_duration_ms": round(total_duration, 2),
        "average_routing_time_ms": round(
            average_routing_time, 2
        ),
        "results": results,
        "metrics": metrics
    }

    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4)

    print("\n========== ROUTING EVALUATION ==========")
    print(f"Samples: {metrics['sample_count']}")
    print(f"Correct predictions: {metrics['correct_predictions']}")
    print(f"Accuracy: {metrics['accuracy']:.2%}")
    print(f"Macro precision: {metrics['macro_precision']:.2%}")
    print(f"Macro recall: {metrics['macro_recall']:.2%}")
    print(f"Macro F1: {metrics['macro_f1_score']:.2%}")
    print(f"Average routing time: {average_routing_time:.2f} ms")
    print(f"Total evaluation time: {total_duration:.2f} ms")
    print(f"Report saved to: {REPORT_FILE}")

    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Evaluate AURA's Gemini routing performance."
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Evaluate only the first N requests."
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=0,
        help="Seconds to wait between Gemini requests."
    )

    args = parser.parse_args()

    run_evaluation(
        limit=args.limit,
        delay=args.delay
    )
