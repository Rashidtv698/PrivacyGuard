import json
from collections import defaultdict

import numpy as np
import pytest

from scripts.baselines import read_split
from scripts.linear_cv import REPORT, ROOT, folds, thresholds


def test_thresholds_on_signed_margins():
    y = np.array([[1, 0], [0, 1], [1, 0], [0, 1]])
    margins = np.array([[-1, 1], [-2, 2], [-.8, .1], [-3, 3]])
    np.testing.assert_array_equal(margins >= thresholds(y, margins), y)


@pytest.mark.skipif(not (ROOT / "processed/train.jsonl").exists(), reason="Requires local Phase 1")
def test_disjoint_folds():
    rows = read_split("train")
    split = folds(rows)
    np.testing.assert_array_equal(split, folds(rows))
    assert set(split) == set(range(5))
    for key in ("policy_id", "text"):
        seen = defaultdict(set)
        for r, f in zip(rows, split):
            seen[" ".join(str(r[key]).casefold().split())].add(f)
        assert all(len(s) == 1 for s in seen.values())
    y = np.array([r["labels"] for r in rows])
    for f in range(5):
        assert (y[split == f].sum(axis=0) > 0).all()


def test_summary():
    data = json.loads((REPORT / "phase32.json").read_text())
    ids = [p for group in data["folds"] for p in group["policies"]]
    assert len(ids) == len(set(ids)) == 80
    assert sum(group["segments"] for group in data["folds"]) == 2702
    cv = data["candidates"]
    assert len(cv) == 18
    for result in cv.values():
        assert len(result["fold_macro"]) == 5
        assert result["mean"] == pytest.approx(np.mean(result["fold_macro"]))
        assert result["sd"] == pytest.approx(np.std(result["fold_macro"]))
    for prefix, winner in zip(("LR-", "SVM-"), data["winners"]):
        assert winner.startswith(prefix)
        assert cv[winner]["mean"] == max(d["mean"] for k, d in cv.items() if k.startswith(prefix))
        for c in data["validation"][winner]["categories"].values():
            assert np.sum(c["confusion"]) == 538


def test_saved_validation_predictions():
    import joblib
    from scripts.evaluate import evaluate
    from scripts.linear_cv import OUT

    if not (ROOT / "processed/validation.jsonl").exists() or not OUT.exists():
        pytest.skip("Requires local validation and model files")
    rows = read_split("validation")
    x = [r["text"] for r in rows]
    y = np.array([r["labels"] for r in rows])
    data = json.loads((REPORT / "phase32.json").read_text())
    for name, metrics in data["validation"].items():
        bundle = joblib.load(OUT / (name + ".joblib"))
        assert bundle["labels"] == data["labels"]
        margins = bundle["model"].decision_function(x)
        assert evaluate(y, margins, bundle["thresholds"], bundle["labels"]) == metrics
