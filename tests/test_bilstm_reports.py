import json
from pathlib import Path
import pytest

REPORT = Path(__file__).resolve().parents[1] / "reports"


def test_bilstm_reports():
    val = json.loads((REPORT / "phase3-validation.json").read_text())
    test = json.loads((REPORT / "phase3-test.json").read_text())
    losses = val["history"]["val_loss"]
    config = val["config"]
    assert config["best_epoch"] == losses.index(min(losses)) + 1
    assert len(config["labels"]) == len(config["thresholds"]) == 10
    for result, n in [(val["epoch5"], 538), (val["validation"], 538), (test, 527)]:
        scores = []
        for i, name in enumerate(config["labels"]):
            c = result["categories"][name]
            if result is not val["epoch5"]:
                assert c["threshold"] == config["thresholds"][i]
            (tn, fp), (fn, tp) = c["confusion"]
            assert tn + fp + fn + tp == n
            assert tp + fn == c["support"]
            scores.append(2 * tp / (2 * tp + fp + fn))
            assert c["f1"] == pytest.approx(scores[-1])
        assert result["macro_f1"] == pytest.approx(sum(scores) / 10)
