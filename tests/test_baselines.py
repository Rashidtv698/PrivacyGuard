import numpy as np
import pytest

from scripts.baselines import arrays, fixture
from scripts.evaluate import evaluate, tune_thresholds


def test_thresholds_and_metrics():
    y = np.array([[1, 0], [0, 1], [1, 0], [0, 1]])
    p = np.array([[.31, .6], [.12, .8], [.35, .55], [.1, .9]])
    thresholds = tune_thresholds(y, p)
    assert thresholds[0] < .5 < thresholds[1]
    assert evaluate(y, p, thresholds, ["a", "b"])["macro_f1"] == 1
    scores = evaluate(y, p, np.array([.5, .5]), ["a", "b"])
    assert scores["categories"]["a"]["confusion"] == [[2, 0], [2, 0]]
    assert scores["categories"]["b"]["confusion"] == [[0, 2], [0, 2]]
    assert scores["hamming_loss"] == .5


@pytest.mark.parametrize("key", ["policy_id", "text"])
def test_overlap(key):
    train, valid = fixture(20, "a"), fixture(10, "b")
    valid[0][key] = train[0][key].upper() + " "
    with pytest.raises(ValueError, match="Overlapping"):
        list(arrays(train, valid))
