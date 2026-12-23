"""Compare saved clause sequences using exact and TF-IDF matches."""
from collections import defaultdict, deque

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

SIMILARITY_THRESHOLD = 0.55


def compare_clauses(before, after):
    def normalize(clause):
        return " ".join(clause["text"].casefold().split())

    old_text = [normalize(c) for c in before]
    new_text = [normalize(c) for c in after]
    available = defaultdict(deque)
    for j, text in enumerate(new_text):
        available[text].append(j)
    matches = {}
    used = set()
    for i, text in enumerate(old_text):
        if available[text]:
            j = available[text].popleft()
            matches[i] = (j, "unchanged")
            used.add(j)

    left = [i for i in range(len(before)) if i not in matches]
    right = [j for j in range(len(after)) if j not in used]
    if left and right:
        vectors = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(
            old_text + new_text
        )
        similarity = (vectors[left] @ vectors[len(before) + np.asarray(right)].T).tocoo()
        candidates = sorted(
            (-float(score), left[i], right[j])
            for i, j, score in zip(similarity.row, similarity.col, similarity.data)
            if score >= SIMILARITY_THRESHOLD
        )
        for _, i, j in candidates:
            if i not in matches and j not in used:
                matches[i] = (j, "modified")
                used.add(j)

    changes = []
    for i, clause in enumerate(before):
        if i in matches:
            j, kind = matches[i]
            changes.append(dict(kind=kind, before=clause, after=after[j]))
        else:
            changes.append(dict(kind="removed", before=clause, after=None))
    changes.extend(dict(kind="added", before=None, after=clause)
                   for j, clause in enumerate(after) if j not in used)
    return changes
