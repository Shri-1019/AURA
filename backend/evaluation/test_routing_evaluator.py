
import pytest

from evaluation.routing_evaluator import calculate_metrics


def test_perfect_routing_predictions():
    expected = ["conversation", "research", "task"]
    predicted = ["conversation", "research", "task"]

    result = calculate_metrics(expected, predicted)

    assert result["accuracy"] == 1.0
    assert result["macro_precision"] == 0.6
    assert result["macro_recall"] == 0.6
    assert result["macro_f1_score"] == 0.6


def test_incorrect_routing_predictions():
    expected = ["conversation", "research", "task"]
    predicted = ["research", "research", "conversation"]

    result = calculate_metrics(expected, predicted)

    assert result["accuracy"] == 0.3333
    assert result["confusion_matrix"]["conversation"]["research"] == 1
    assert result["confusion_matrix"]["research"]["research"] == 1
    assert result["confusion_matrix"]["task"]["conversation"] == 1


def test_empty_evaluation_is_rejected():
    with pytest.raises(ValueError):
        calculate_metrics([], [])


def test_mismatched_lengths_are_rejected():
    with pytest.raises(ValueError):
        calculate_metrics(["task"], [])
