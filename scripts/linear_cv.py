"""Grouped model selection on train; independent validation with frozen thresholds."""
import json
from pathlib import Path

import joblib
import numpy as np
from scipy.cluster.hierarchy import DisjointSet
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_recall_curve
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC
from threadpoolctl import threadpool_limits

from scripts.baselines import arrays, read_split
from scripts.evaluate import evaluate
from scripts.prepare_data import LABELS, ROOT, SEED

OUT = ROOT.parent / "models" / "phase32"
REPORT = ROOT.parent / "reports"
FEATURES = ("original", "words", "hybrid")
BASE = "LR-original-1"


def folds(rows):
    ids = np.array([r["policy_id"] for r in rows])
    groups = DisjointSet(sorted(set(ids)))
    seen = {}
    for r in rows:
        key = " ".join(r["text"].casefold().split())
        groups.merge(r["policy_id"], seen.setdefault(key, r["policy_id"]))
    blocks = sorted(sorted(g) for g in groups.subsets())
    which = {p: i for i, group in enumerate(blocks) for p in group}
    idx = np.array([which[p] for p in ids])
    counts = np.zeros((len(blocks), 11), dtype=int)
    np.add.at(counts, idx, [[1, *r["labels"]] for r in rows])
    rng = np.random.default_rng(SEED)
    best, chosen = np.inf, None
    sizes = np.array(list(map(len, blocks)))
    # Greedily balance policy counts, then choose by segment and label balance only.
    for _ in range(1500):
        order = np.argsort(-sizes + rng.random(len(sizes)))
        loads = np.zeros(5, dtype=int)
        assignment = np.empty(len(blocks), dtype=int)
        for i in order:
            f = loads.argmin()
            assignment[i] = f
            loads[f] += sizes[i]
        totals = np.zeros((5, 11), dtype=int)
        np.add.at(totals, assignment, counts)
        if totals.min() == 0:
            continue
        cost = np.square(totals / totals.sum(axis=0) - .2).sum()
        if cost < best:
            best, chosen = cost, assignment[idx]
    if chosen is None:
        raise ValueError("No five-fold partition covering all labels")
    return chosen


def features(kind):
    if kind == "original":
        return TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    word = TfidfVectorizer(ngram_range=(1, 3), min_df=2, sublinear_tf=True)
    if kind == "words":
        return word
    char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5),
                           min_df=3, max_features=30000, sublinear_tf=True)
    return FeatureUnion([("words", word), ("chars", char)], transformer_weights={"chars": .6})


def classifier(kind, c):
    params = dict(C=c, class_weight="balanced", max_iter=2000, random_state=SEED)
    return OneVsRestClassifier(LogisticRegression(**params) if kind == "LR"
                               else LinearSVC(dual=True, **params))


def thresholds(y, scores):
    result = []
    for col, margins in zip(y.T, scores.T):
        p, r, t = precision_recall_curve(col, margins)
        f = 2*p[:-1]*r[:-1] / np.maximum(p[:-1]+r[:-1], 1e-12)
        result.append(t[np.argmax(f)])
    return np.array(result)


def run():
    OUT.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((ROOT / "processed/manifest.json").read_text())
    if manifest["labels"] != LABELS:
        raise ValueError("Unexpected category order")
    rows = read_split("train")
    x = np.array([r["text"] for r in rows])
    y = np.array([r["labels"] for r in rows])
    fold = folds(rows)
    save = dict(seed=SEED, labels=LABELS, folds=[], candidates={}, validation={})
    for f in range(5):
        held = fold == f
        policies = sorted({r["policy_id"] for r, flag in zip(rows, held) if flag})
        save["folds"].append(dict(policies=policies, segments=int(held.sum()),
                                  positives=y[held].sum(0).tolist()))
    zero = np.zeros(len(LABELS))
    configs, oof = {}, {}
    for kind in FEATURES:
        for f in range(5):
            held = fold == f
            vec = features(kind)
            a = vec.fit_transform(x[~held])
            b = vec.transform(x[held])
            for family in ("LR", "SVM"):
                for c in (.25, 1, 4):
                    name = f"{family}-{kind}-{c}"
                    configs[name] = (kind, family, c)
                    if name not in oof:
                        oof[name] = np.full(y.shape, np.nan)
                    model = classifier(family, c).fit(a, y[~held])
                    oof[name][held] = model.decision_function(b)
            print(kind, "fold", f+1, flush=True)
    for name, scores in oof.items():
        per_fold = [evaluate(y[fold == f], scores[fold == f], zero, LABELS) for f in range(5)]
        vals = [m["macro_f1"] for m in per_fold]
        save["candidates"][name] = dict(mean=float(np.mean(vals)), sd=float(np.std(vals)),
            fold_macro=vals, pooled=evaluate(y, scores, zero, LABELS))
    cv = save["candidates"]
    winners = [max((n for n in cv if n.startswith(family)), key=lambda n: cv[n]["mean"])
               for family in ("LR-", "SVM-")]
    save["winners"] = winners
    print("CV winners", winners, flush=True)
    cutoffs = {n: thresholds(y, oof[n]) for n in set([BASE]+winners)}
    (_, _), (v, truth) = arrays(rows, read_split("validation"))
    for name in dict.fromkeys([BASE]+winners):
        kind, family, c = configs[name]
        pipe = Pipeline([("features", features(kind)), ("classifier", classifier(family, c))])
        scores = pipe.fit(x, y).decision_function(v)
        path = OUT / (name + ".joblib")
        joblib.dump(dict(model=pipe, labels=LABELS, thresholds=cutoffs[name]), path)
        loaded = joblib.load(path)
        np.testing.assert_allclose(loaded["model"].decision_function(v), scores)
        metrics = evaluate(truth, scores, cutoffs[name], LABELS)
        save["validation"][name] = metrics
        print(name, cv[name]["mean"], metrics["macro_f1"], flush=True)
    (REPORT / "phase32.json").write_text(json.dumps(save, indent=2), encoding="utf8")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
