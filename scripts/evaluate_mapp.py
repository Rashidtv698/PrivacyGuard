"""Evaluate the shipped classifier on the English MAPP TEST policies."""
import ast
import csv
from pathlib import Path

import numpy as np
from sklearn.metrics import classification_report

from backend.analysis import classify

ROOT = Path("data/raw/MAPP-English")
MAPPING = {
    "First Party": "First Party Collection/Use",
    "Third Party": "Third Party Sharing/Collection",
}


def main():
    texts, labels, policies = [], [], set()
    for path in sorted((ROOT / "English_consolidation").glob("*.csv")):
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
        segments = [line.strip() for line in
                    (ROOT / "English_sanitized_policies" / (path.stem + ".txt"))
                    .read_text(encoding="utf-8-sig").splitlines() if line.strip()]
        if len(rows) != len(segments):
            raise ValueError(f"Mismatched segments in {path.name}")
        for index, (row, text) in enumerate(zip(rows, segments), 1):
            if int(row["segment_id"]) != index:
                raise ValueError(f"Mismatched segment ID in {path.name}")
            if row["policy_type"] != "TEST":
                continue
            categories = set(ast.literal_eval(row["category name"]))
            if categories - MAPPING.keys():
                raise ValueError(f"Unexpected labels in {path.name}")
            policies.add(row["policy id"])
            texts.append(text)
            labels.append([name in categories for name in MAPPING])
    if not texts:
        raise ValueError("No English MAPP TEST segments found")
    predicted = classify(texts)
    flags = np.array([[name in categories for name in MAPPING.values()]
                      for categories in predicted])
    print(f"{len(policies)} policies, {len(texts)} segments")
    print(classification_report(np.array(labels), flags, target_names=list(MAPPING.values()),
                                digits=4, zero_division=0))


if __name__ == "__main__":
    main()
