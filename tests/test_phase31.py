from pathlib import Path
import json

import pytest


def test_phase31_validation():
    reports = Path(__file__).resolve().parents[1] / "reports"
    data = json.loads((reports / "phase31-validation.json").read_text())
    scores = data["results"]
    assert len(scores) == 11
    assert scores["bilstm"] == json.loads(
        (reports / "phase3-validation.json").read_text())["validation"]
    for name, config in data["configs"].items():
        if name != "bilstm":
            losses = config["history"]["val_loss"]
            assert config["best_epoch"] == losses.index(min(losses)) + 1
        if "glove" in name:
            assert 0 < config["matches"] <= config["vocabulary"]
        assert "lr+" + name in scores
    for model in scores.values():
        assert len(model["categories"]) == 10
        errors, hits, f1 = 0, 0, []
        for label, metrics in model["categories"].items():
            (tn, fp), (fn, tp) = metrics["confusion"]
            assert tp + fp + tn + fn == 538
            assert tp + fn == scores["logistic"]["categories"][label]["support"]
            errors += fp + fn
            hits += tp
            f1.append(2*tp / (2*tp + fp + fn))
        assert model["macro_f1"] == pytest.approx(sum(f1) / 10)
        assert model["micro_f1"] == pytest.approx(2*hits / (2*hits + errors))
        assert model["hamming_loss"] == pytest.approx(errors / 5380)
