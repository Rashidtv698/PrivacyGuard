"""Shared multilabel validation metrics. Never fits on test data."""
import numpy as np
from sklearn.metrics import (f1_score, hamming_loss, multilabel_confusion_matrix,
                             precision_recall_fscore_support)


def tune_thresholds(y, probabilities):
    grid = np.arange(1, 20) / 20
    scores = np.array([f1_score(y, probabilities >= t, average=None, zero_division=0)
                       for t in grid])
    # Break ties toward 0.5.
    distance = np.where(scores == scores.max(axis=0), abs(grid[:, None] - .5), np.inf)
    return grid[distance.argmin(axis=0)]


def evaluate(y, probabilities, thresholds, labels):
    if probabilities.shape != y.shape or y.shape[1] != len(labels):
        raise ValueError("Inconsistent label dimensions")
    if not np.isfinite(probabilities).all():
        raise ValueError("Non-finite probabilities")
    pred = probabilities >= thresholds
    precision, recall, f1, support = precision_recall_fscore_support(
        y, pred, average=None, zero_division=0)
    matrices = multilabel_confusion_matrix(y, pred)
    return dict(macro_f1=float(f1.mean()), micro_f1=float(f1_score(
        y, pred, average="micro", zero_division=0)), hamming_loss=float(hamming_loss(y, pred)),
        categories={label: dict(precision=float(precision[i]), recall=float(recall[i]),
                                f1=float(f1[i]), support=int(support[i]),
                                threshold=float(thresholds[i]), confusion=matrices[i].tolist())
                    for i, label in enumerate(labels)})
