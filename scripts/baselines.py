"""Run from the repository root with python -m scripts.baselines."""
import argparse
import json

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import make_pipeline

from scripts.evaluate import evaluate, tune_thresholds
from scripts.prepare_data import LABELS, ROOT, SEED


def fixture(n, prefix):
    rows = []
    for i in range(n):
        labels = [int(j in (i % 10, (i + 3) % 10)) for j in range(10)]
        words = " ".join(f"feature{j}" for j, flag in enumerate(labels) if flag)
        rows.append(dict(policy_id=f"{prefix}{i}", text=f"{words} example {prefix}{i}",
                         labels=labels))
    return rows


def read_split(name):
    path = ROOT / "processed" / f"{name}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


def arrays(train, valid):
    for key in ("policy_id", "text"):
        def norm(row):
            return " ".join(str(row[key]).casefold().split())
        if {norm(r) for r in train}.intersection(norm(r) for r in valid):
            raise ValueError(f"Overlapping {key}")
    for rows in (train, valid):
        y = np.asarray([r["labels"] for r in rows])
        if (y.shape != (len(rows), len(LABELS)) or not np.isin(y, [0, 1]).all()
                or np.any(y.sum(0) == 0) or np.any(y.sum(0) == len(rows))):
            raise ValueError("Expected ten binary labels with both classes present")
        yield [r["text"] for r in rows], y


def recurrent(kind, x, y, valid, epochs, smoke):
    import tensorflow as tf
    keras = tf.keras
    keras.backend.clear_session()
    keras.utils.set_random_seed(SEED)
    vectorize = keras.layers.TextVectorization(max_tokens=15000,
                                               output_sequence_length=8 if smoke else 160)
    vectorize.adapt(tf.constant(x))
    encoded = vectorize(tf.constant(x))
    layer = keras.layers.SimpleRNN if kind == "rnn" else keras.layers.LSTM
    tokens = keras.Input((encoded.shape[1],), dtype="int64")
    embedded = keras.layers.Embedding(vectorize.vocabulary_size(), 64)(tokens)
    state = layer(32)(embedded, mask=keras.ops.not_equal(tokens, 0))
    output = keras.layers.Dense(len(LABELS), activation="sigmoid")(keras.layers.Dropout(.2)(state))
    model = keras.Model(tokens, output)
    weights = tf.constant(np.sqrt((len(y) - y.sum(0)) / y.sum(0)), dtype=tf.float32)

    def weighted_loss(target, pred):
        target = tf.cast(target, tf.float32)
        loss = keras.ops.binary_crossentropy(target, pred)
        return tf.reduce_mean(loss * (1 + target * (weights - 1)), axis=-1)

    model.compile(optimizer="adam", loss=weighted_loss)
    model.fit(encoded, y, epochs=epochs, batch_size=32, verbose=2)
    return model.predict(vectorize(tf.constant(valid)), verbose=0)


def run(smoke, epochs):
    if smoke:
        train, valid = fixture(60, "train"), fixture(20, "valid")
    else:
        manifest = json.loads((ROOT / "processed" / "manifest.json").read_text())
        if manifest["labels"] != LABELS:
            raise ValueError("Unexpected category order")
        train, valid = read_split("train"), read_split("validation")
    (x, y), (v, truth) = arrays(train, valid)
    mode = "synthetic" if smoke else "validation"
    out = ROOT.parent / "models" / "baselines" / mode
    out.mkdir(parents=True, exist_ok=True)
    table = ["# " + mode.title() + " results (thresholds tuned on these rows)", "",
             "| Model | Macro-F1 | Micro-F1 | Hamming loss |",
             "|---|---:|---:|---:|"]
    results = {}
    for kind in ("logistic", "rnn", "lstm"):
        if kind == "logistic":
            model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                                  OneVsRestClassifier(LogisticRegression(
                                      class_weight="balanced", max_iter=500, random_state=SEED)))
            prob = model.fit(x, y).predict_proba(v)
        else:
            prob = recurrent(kind, x, y, v, epochs, smoke)
        metrics = evaluate(truth, prob, tune_thresholds(truth, prob), LABELS)
        results[kind] = metrics
        table.append(f"| {kind} | {metrics['macro_f1']:.4f} | {metrics['micro_f1']:.4f} | "
                     f"{metrics['hamming_loss']:.4f} |")
    (out / "metrics.json").write_text(json.dumps(dict(mode=mode, seed=SEED, epochs=epochs,
        results=results), indent=2), encoding="utf8")
    (out / "comparison.md").write_text("\n".join(table), encoding="utf8")
    print("\n".join(table))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--processed", action="store_true", help="Use local Phase 1 data")
    parser.add_argument("--epochs", type=int, default=5)
    args = parser.parse_args()
    if args.epochs < 1:
        parser.error("Epochs must be positive")
    run(not args.processed, args.epochs if args.processed else 1)
