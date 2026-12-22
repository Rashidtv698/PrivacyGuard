"""Compare frozen validation runs and fixed 50/50 probability ensembles."""
import json

import joblib
import numpy as np
import tensorflow as tf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import make_pipeline

from scripts.baselines import arrays, read_split
from scripts.bilstm import OUT as ORIGINAL, REPORT, predict, save
from scripts.evaluate import evaluate, tune_thresholds
from scripts.optimize import OUT, VARIANTS
from scripts.prepare_data import LABELS, ROOT, SEED


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def blend(lr, neural):
    return .5 * lr + .5 * neural


def classify(name, texts):
    """Run a saved local ensemble on a nonempty batch of clauses."""
    config = read(OUT / "ensembles.json")
    thresholds = np.asarray(config["thresholds"][name])
    directory = ORIGINAL if name == "bilstm" else OUT / name
    model = tf.saved_model.load(str(directory / "saved_model"))
    lr = joblib.load(OUT / "logistic.joblib")
    scores = blend(lr.predict_proba(texts), predict(model, texts))
    return [[label for label, keep in zip(config["labels"], row) if keep]
            for row in scores >= thresholds]


def compare():
    if read(ROOT / "processed/manifest.json")["labels"] != LABELS:
        raise ValueError("Mismatched labels")
    (x, y), (v, truth) = arrays(read_split("train"), read_split("validation"))
    scores = read(REPORT / "phase2-metrics.json")["results"]
    scores["bilstm"] = read(REPORT / "phase3-validation.json")["validation"]
    model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                          OneVsRestClassifier(LogisticRegression(
                              class_weight="balanced", max_iter=500, random_state=SEED)))
    lr = model.fit(x, y).predict_proba(v)
    if evaluate(truth, lr, tune_thresholds(truth, lr), LABELS) != scores["logistic"]:
        raise ValueError("Logistic baseline changed")
    joblib.dump(model, OUT / "logistic.joblib")
    np.testing.assert_allclose(joblib.load(OUT / "logistic.joblib").predict_proba(v), lr)
    configs, ensembles = {}, {}
    for name in ("bilstm", *VARIANTS):
        directory = ORIGINAL if name == "bilstm" else OUT / name
        cfg = configs[name] = read(directory / "config.json")
        if cfg["labels"] != LABELS:
            raise ValueError(name)
        neural = predict(tf.saved_model.load(str(directory / "saved_model")), v)
        metrics = evaluate(truth, neural, np.array(cfg["thresholds"]), LABELS)
        if name == "bilstm" and metrics != scores[name]:
            raise ValueError("Original BiLSTM results changed")
        scores[name] = metrics
        mixed = blend(lr, neural)
        thresholds = tune_thresholds(truth, mixed)
        ensembles[name] = thresholds.tolist()
        scores["lr+"+name] = evaluate(truth, mixed, thresholds, LABELS)
    save(OUT / "ensembles.json", dict(labels=LABELS, logistic_weight=.5, thresholds=ensembles))
    save(REPORT / "phase31-validation.json", dict(configs=configs, results=scores))
    table = ["# Phase 3.1 validation comparison", "",
             "All runs use 80 training policies and 17 validation policies. Scores use",
             "the same 538 validation segments that set the thresholds. They may be optimistic.",
             "No Phase 3.1 model was evaluated on the held-out test split.", "",
             "Each neural variant uses a BiLSTM. Attention adds a learned weighted mean",
             "to max pooling. GloVe uses 50 trainable dimensions instead of 64 random ones.",
             "LR+ denotes equal averaging with logistic regression before thresholding.",
             "Simple RNN and LSTM are historical five-epoch runs. BiLSTMs use early stopping.",
             "", "| Model | Macro-F1 | Micro-F1 | Hamming loss |", "|---|---:|---:|---:|"]
    for name, m in sorted(scores.items(), key=lambda pair: -pair[1]["macro_f1"]):
        table.append(f"| {name} | {m['macro_f1']:.4f} | {m['micro_f1']:.4f} | {m['hamming_loss']:.4f} |")
    table += ["", "## Per-category F1", "", "| Category | Positives | " + " | ".join(scores) + " |",
              "|---|---:|" + "---:|" * len(scores)]
    for label in LABELS:
        cols = [s["categories"][label] for s in scores.values()]
        table.append(f"| {label} | {cols[0]['support']} | " +
                     " | ".join(f"{c['f1']:.3f}" for c in cols) + " |")
    (REPORT / "phase31.md").write_text("\n".join(table)+"\n", encoding="utf8")
    print(*table[14:25], sep="\n")


if __name__ == "__main__":
    compare()
