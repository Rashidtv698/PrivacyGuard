"""Train and export a BiLSTM. Test scoring requires an explicit separate invocation."""
import argparse
import json

import numpy as np
import tensorflow as tf
from tensorflow import keras

from scripts.baselines import arrays, read_split
from scripts.evaluate import evaluate, tune_thresholds
from scripts.prepare_data import ROOT, LABELS, SEED

OUT = ROOT.parent / "models" / "bilstm"
REPORT = ROOT.parent / "reports"


def save(path, value):
    path.write_text(json.dumps(value, indent=2), encoding="utf8")


def train():
    if (OUT / "config.json").exists():
        raise FileExistsError("Preserve the existing run before retraining")
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((ROOT / "processed/manifest.json").read_text())
    if manifest["labels"] != LABELS:
        raise ValueError("Unexpected label order")
    keras.utils.set_random_seed(SEED)
    (x, y), (v, truth) = arrays(read_split("train"), read_split("validation"))
    vec = keras.layers.TextVectorization(max_tokens=15000, output_sequence_length=160)
    vec.adapt(tf.constant(x))
    a, b = vec(tf.constant(x)), vec(tf.constant(v))
    ids = keras.Input((160,), dtype="int64")
    embedded = keras.layers.Embedding(vec.vocabulary_size(), 64)(ids)
    seq = keras.layers.Bidirectional(keras.layers.LSTM(32, return_sequences=True))(
        embedded, mask=keras.ops.not_equal(ids, 0))
    pooled = keras.layers.GlobalMaxPooling1D()(seq)
    outputs = keras.layers.Dense(10, activation="sigmoid")(keras.layers.Dropout(.2)(pooled))
    model = keras.Model(ids, outputs)
    weights = tf.constant(np.sqrt((len(y)-y.sum(0))/y.sum(0)), dtype=tf.float32)

    def weighted_loss(target, pred):
        target = tf.cast(target, tf.float32)
        return tf.reduce_mean(keras.ops.binary_crossentropy(target, pred)
                              * (1 + target * (weights - 1)), axis=-1)

    model.compile(optimizer="adam", loss=weighted_loss)

    class FiveEpochs(keras.callbacks.Callback):
        def on_epoch_end(self, epoch, logs=None):
            if epoch == 4:
                self.prob = self.model.predict(b, verbose=0)

    fifth = FiveEpochs()
    stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=3,
                                         restore_best_weights=True)
    hist = model.fit(a, y, validation_data=(b, truth), epochs=15, batch_size=32,
                     callbacks=[fifth, stop], verbose=2)
    prob = model.predict(b, verbose=0)
    thresholds = tune_thresholds(truth, prob)
    raw = keras.Input(shape=(), dtype="string")
    export = keras.Model(raw, model(vec(raw)))
    export.export(str(OUT / "saved_model"))
    loaded = tf.saved_model.load(str(OUT / "saved_model"))
    restored = predict(loaded, v)
    np.testing.assert_allclose(restored, prob, atol=1e-6)
    np.testing.assert_array_equal(restored >= thresholds, prob >= thresholds)
    config = dict(labels=LABELS, thresholds=thresholds.tolist(), seed=SEED,
                  best_epoch=int(np.argmin(hist.history["val_loss"]))+1)
    save(OUT / "config.json", config)
    results = dict(history=hist.history, config=config,
                   epoch5=evaluate(truth, fifth.prob, tune_thresholds(truth, fifth.prob), LABELS),
                   validation=evaluate(truth, restored, thresholds, LABELS))
    save(REPORT / "phase3-validation.json", results)
    print(config, results["validation"]["macro_f1"])


def predict(model, texts):
    return np.concatenate([model.serve(tf.constant(texts[i:i+32])).numpy()
                           for i in range(0, len(texts), 32)])


def load_predictor():
    config = json.loads((OUT / "config.json").read_text())
    if config["labels"] != LABELS or len(config["thresholds"]) != len(LABELS):
        raise ValueError("Unexpected model configuration")
    return tf.saved_model.load(str(OUT / "saved_model")), config


def score_test():
    path = REPORT / "phase3-test.json"
    if path.exists():
        raise FileExistsError("Test results already recorded")
    model, config = load_predictor()
    validation = json.loads((REPORT / "phase3-validation.json").read_text())
    if validation["config"] != config:
        raise ValueError("Configuration differs from validation")
    rows = read_split("test")
    for split in ("train", "validation"):
        list(arrays(read_split(split), rows))
    prob = predict(model, [r["text"] for r in rows])
    result = evaluate(np.array([r["labels"] for r in rows]), prob,
                      np.asarray(config["thresholds"]), LABELS)
    with path.open("x", encoding="utf8") as f:
        json.dump(result, f, indent=2)
    print("Test macro F1", result["macro_f1"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test", action="store_true")
    if parser.parse_args().test:
        score_test()
    else:
        train()
