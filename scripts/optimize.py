"""Phase 3.1 experiments on the Phase 1 train and validation files only."""
import gzip
import hashlib
import json
import sys

import numpy as np
import tensorflow as tf
from tensorflow import keras

from scripts.baselines import arrays, read_split
from scripts.bilstm import REPORT, predict, save
from scripts.evaluate import evaluate, tune_thresholds
from scripts.prepare_data import ROOT, LABELS, SEED

OUT = ROOT.parent / "models" / "phase31"
GLOVE = ROOT / "raw" / "glove-wiki-gigaword-50.gz"
VARIANTS = ("attention", "glove", "glove_attention")


def vectors(vocab):
    digest = hashlib.sha256(GLOVE.read_bytes()).hexdigest()
    if digest != "5c55f98957aa9fed8d2ac5fb1dcff57af3b23c5a3ee7af3f7945f8d49198eb24":
        raise ValueError("Unexpected GloVe release checksum")
    lookup = {word: i for i, word in enumerate(vocab) if i > 1}
    matrix = np.random.default_rng(SEED).uniform(-.05, .05, (len(vocab), 50)).astype("float32")
    matrix[0] = 0
    with gzip.open(GLOVE, "rb") as stream:
        if stream.readline().split() != [b"400000", b"50"]:
            raise ValueError("Expected GloVe 6B 50d in word2vec format")
        for line in stream:
            token, values = line.split(b" ", 1)
            idx = lookup.pop(token.decode("utf8"), None)
            if idx is not None:
                matrix[idx] = np.fromstring(values, sep=" ", dtype=np.float32)
    return matrix, len(vocab) - 2 - len(lookup), digest


def train(kind):
    out = OUT / kind
    out.mkdir(parents=True, exist_ok=True)
    keras.backend.clear_session()
    keras.utils.set_random_seed(SEED)
    (x, y), (v, truth) = arrays(read_split("train"), read_split("validation"))
    vec = keras.layers.TextVectorization(max_tokens=15000, output_sequence_length=160)
    vec.adapt(tf.constant(x))
    a, b = vec(tf.constant(x)), vec(tf.constant(v))
    ids = keras.Input((160,), dtype="int64")
    meta = dict(kind=kind, labels=LABELS, seed=SEED, vocabulary=vec.vocabulary_size()-2)
    if "glove" in kind:
        matrix, hits, digest = vectors(vec.get_vocabulary())
        meta.update(matches=hits, glove_sha256=digest)
        print("GloVe matches", hits, meta["vocabulary"])
        emb = keras.layers.Embedding(len(matrix), 50, weights=[matrix])(ids)
    else:
        emb = keras.layers.Embedding(vec.vocabulary_size(), 64)(ids)
    op = keras.ops
    mask = op.not_equal(ids, 0)
    seq = keras.layers.Bidirectional(keras.layers.LSTM(32, return_sequences=True))(emb, mask=mask)
    pooled = keras.layers.GlobalMaxPooling1D()(seq)
    if "attention" in kind:
        scores = keras.layers.Dense(1, use_bias=False)(keras.layers.Dense(32, activation="tanh")(seq))
        alpha = keras.layers.Softmax(axis=1)(scores, mask=op.expand_dims(mask, -1))
        context = op.sum(seq * alpha, axis=1)
        pooled = keras.layers.Concatenate()([pooled, context])
    pred = keras.layers.Dense(10, activation="sigmoid")(keras.layers.Dropout(.2)(pooled))
    model = keras.Model(ids, pred)
    weights = tf.constant(np.sqrt((len(y)-y.sum(0))/y.sum(0)), dtype=tf.float32)

    def loss(target, prob):
        target = tf.cast(target, tf.float32)
        return tf.reduce_mean(op.binary_crossentropy(target, prob) * (1+target*(weights-1)), axis=-1)

    model.compile(optimizer="adam", loss=loss)
    stop = keras.callbacks.EarlyStopping(monitor="val_loss", patience=3, restore_best_weights=True)
    history = model.fit(a, y, validation_data=(b, truth), batch_size=32, epochs=15,
                        callbacks=[stop], verbose=2).history
    prob = model.predict(b, verbose=0)
    thresholds = tune_thresholds(truth, prob)
    raw = keras.Input(shape=(), dtype="string")
    export = keras.Model(raw, model(vec(raw)))
    export.export(str(out / "saved_model"), verbose=False)
    restored = predict(tf.saved_model.load(str(out / "saved_model")), v)
    np.testing.assert_allclose(restored, prob, atol=1e-6)
    np.testing.assert_array_equal(restored >= thresholds, prob >= thresholds)
    meta.update(thresholds=thresholds.tolist(), history=history,
                best_epoch=int(np.argmin(history["val_loss"]))+1)
    save(out / "config.json", meta)
    print(kind, meta["best_epoch"], evaluate(truth, restored, thresholds, LABELS)["macro_f1"])


if __name__ == "__main__":
    for name in sys.argv[1:] or VARIANTS:
        if name not in VARIANTS:
            raise ValueError(name)
        train(name)
