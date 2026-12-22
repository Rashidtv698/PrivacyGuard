"""Build policy-disjoint JSONL splits from SafeAgree-OPP115."""
import hashlib
import json
from pathlib import Path

import duckdb
import numpy as np
from scipy.cluster.hierarchy import DisjointSet

ROOT = Path(__file__).resolve().parents[1] / "data"
LABELS = ["First Party Collection/Use", "Third Party Sharing/Collection",
          "User Choice/Control", "User Access/Edit/Deletion", "Data Retention",
          "Data Security", "Policy Change", "Do Not Track",
          "International and Specific Audiences", "Other"]
NAMES = ("train", "validation", "test")
SEED = 42


def load():
    records = {}
    hashes = {}
    for name in NAMES:
        path = ROOT / "raw" / f"{name}-00000-of-00001.parquet"
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        table = duckdb.read_parquet(str(path))
        for p, s, text, target in table.project(
                "policy_id,segment_id,input_text,target_json_string").fetchall():
            text = " ".join(text.split())
            cats = json.loads(target)["Categories"]
            if not isinstance(cats, dict) or not cats or not text or None in (p, s):
                raise ValueError(f"Invalid segment {p}/{s}")
            labels = {"User Access/Edit/Deletion" if c == "User Access, Edit and Deletion"
                      else c for c in cats}
            if labels.difference(LABELS) or (p, s) in records:
                raise ValueError(f"Unknown label or duplicate key at {p}/{s}: {labels}")
            records[p, s] = dict(policy_id=p, segment_id=s, text=text,
                                 labels=[int(c in labels) for c in LABELS])
    return [records[k] for k in sorted(records)], hashes


def partition(rows):
    ids = sorted({r["policy_id"] for r in rows})
    groups = DisjointSet(ids)
    first = {}
    totals = {p: np.zeros(11, dtype=int) for p in ids}
    for r in rows:
        p = r["policy_id"]
        groups.merge(p, first.setdefault(r["text"].casefold(), p))
        totals[p] += [1, *r["labels"]]
    blocks = sorted(sorted(block) for block in groups.subsets())
    matrix = np.array([sum(totals[p] for p in block) for block in blocks])
    sizes = np.array(list(map(len, blocks)))
    goals = np.array([.70, .15, .15])[:, None]
    cuts = np.rint(len(ids) * goals.cumsum()[:2]).astype(int)
    rng = np.random.default_rng(SEED)
    best = float("inf")
    winner = None
    # Pick a grouped partition close to the target share for every label.
    for _ in range(10000):
        order = rng.permutation(len(blocks))
        ends = sizes[order].cumsum()
        a, b = ends.searchsorted(cuts)
        if ends[a] != cuts[0] or ends[b] != cuts[1]:
            continue
        parts = (order[:a+1], order[a+1:b+1], order[b+1:])
        counts = np.array([matrix[i].sum(axis=0) for i in parts])
        if counts.min() == 0:
            continue
        score = np.square(counts / counts.sum(axis=0) - goals).sum()
        if score < best:
            best = score
            winner = {p: name for name, part in zip(NAMES, parts)
                      for i in part for p in blocks[i]}
    if winner is None:
        raise ValueError("No complete split with the required group sizes")
    return {name: [r for r in rows if winner[r["policy_id"]] == name] for name in NAMES}


def main():
    rows, hashes = load()
    splits = partition(rows)
    out = ROOT / "processed"
    out.mkdir(exist_ok=True)
    report = dict(seed=SEED, labels=LABELS, sha256=hashes, splits={})
    for name, data in {"merged": rows, **splits}.items():
        counts = np.sum([r["labels"] for r in data], axis=0)
        stats = dict(policies=len({r["policy_id"] for r in data}), segments=len(data),
                     positives=counts.tolist())
        report["splits"][name] = stats
        print(name, stats)
        if name == "train":
            report["positive_weights"] = np.sqrt((len(data)-counts)/counts).tolist()
        with (out / f"{name}.jsonl").open("w", encoding="utf8", newline="\n") as f:
            for row in data:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    (out / "manifest.json").write_text(json.dumps(report, indent=2), encoding="utf8")
    lengths = np.array([len(r["text"].split()) for r in rows])
    bins = [0, 11, 26, 51, 101, 201, np.inf]
    bars = []
    for names, values in [(LABELS, report["splits"]["merged"]["positives"]),
                          (["1-10", "11-25", "26-50", "51-100", "101-200", "201+"],
                           np.histogram(lengths, bins)[0])]:
        for label, value in zip(names, values):
            bars.append(f"{label:38} {value:4}  " + "#" * round(50*value/max(values)))
        bars.append("")
    (out / "counts.txt").write_text("Segments per category, then per word-count range\n"
                                    + "\n".join(bars), encoding="utf8")


if __name__ == "__main__":
    main()
