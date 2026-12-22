import json
from itertools import combinations

import numpy as np
import pytest

from scripts.prepare_data import ROOT, LABELS, NAMES, partition


@pytest.mark.skipif(not list((ROOT / "raw").glob("*.parquet")), reason="Local corpus required")
def test_corpus(tmp_path, monkeypatch):
    import scripts.prepare_data as prep
    original = prep.load()
    monkeypatch.setattr(prep, "ROOT", tmp_path)
    monkeypatch.setattr(prep, "load", lambda: original)
    prep.main()
    rows, hashes = original
    assert len(rows) == 3767
    out = tmp_path / "processed"
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["labels"] == LABELS and manifest["sha256"] == hashes
    splits = partition(rows)
    assert sum(map(len, splits.values())) == len(rows)
    for name, size in zip(NAMES, [80, 17, 17]):
        data = splits[name]
        assert len({r["policy_id"] for r in data}) == size
        assert data == [json.loads(line) for line in
                        (out / f"{name}.jsonl").read_text(encoding="utf8").splitlines()]
        counts = np.sum([r["labels"] for r in data], axis=0)
        assert counts.shape == (10,) and counts.min() > 0
        if name == "train":
            np.testing.assert_allclose(manifest["positive_weights"],
                                       np.sqrt((len(data)-counts)/counts))
    for a, b in combinations(splits.values(), 2):
        assert {r["policy_id"] for r in a}.isdisjoint(r["policy_id"] for r in b)
        assert {r["text"].casefold() for r in a}.isdisjoint(r["text"].casefold() for r in b)
