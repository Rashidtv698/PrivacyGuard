"""Render the saved five-fold search without refitting."""
import json

from scripts.linear_cv import REPORT


def render():
    data = json.loads((REPORT / "phase32.json").read_text())
    lines = ["# Phase 3.2 · Linear models", "",
             "## Validation with thresholds learned from training folds", "",
             "Each finalist was refit on 2,702 segments from 80 training policies.",
             "Thresholds maximize per-label F1 on out-of-fold training margins.",
             "Validation uses 538 segments from 17 other policies. The earlier 74.02%",
             "logistic score used validation itself for threshold tuning. Use the",
             "recomputed LR-original-1 row for a consistent comparison here.", "",
             "| Model | Macro-F1 | Micro-F1 | Hamming loss |",
             "|---|---:|---:|---:|"]
    valid = data["validation"]
    for name, m in valid.items():
        lines.append(f"| {name} | {m['macro_f1']:.4f} | {m['micro_f1']:.4f} | {m['hamming_loss']:.4f} |")
    lines += ["", "## Five-fold search", "",
              "Selection used mean fold Macro-F1 with a fixed decision margin of zero.",
              "SD is the population standard deviation across five folds. The winning",
              "configurations are " + " and ".join(data["winners"]) + ".",
              "Search scores can be optimistic because the folds also select the winners.",
              "The final number in each name is C, the inverse regularization strength.", "",
              "| Configuration | Mean | SD | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, m in sorted(data["candidates"].items(), key=lambda item: -item[1]["mean"]):
        values = [m["mean"], m["sd"], *m["fold_macro"]]
        lines.append(f"| {name} | " + " | ".join(f"{n:.4f}" for n in values) + " |")
    lines += ["", "## Validation F1 by category", "",
              "| Category | Positives | " + " | ".join(valid) + " |",
              "|---|---:|" + "---:|"*len(valid)]
    for label in data["labels"]:
        cols = [m["categories"][label] for m in valid.values()]
        lines.append(f"| {label} | {cols[0]['support']} | " +
                     " | ".join(f"{m['f1']:.4f}" for m in cols) + " |")
    lines += ["", "## Limitations", "",
              "Each fold contains 16 policies. Do Not Track has only 4 to 6 positives per",
              "fold and 5 on validation. Near-duplicate text may remain. Validation has",
              "been reused across project phases. No test data entered this experiment.",
              "The original features use word unigrams and bigrams. Words adds trigrams",
              "and removes features present in fewer than two documents. Hybrid adds",
              "character sequences of length 3 to 5 within word boundaries at weight 0.6."]
    (REPORT / "phase32.md").write_text("\n".join(lines)+"\n", encoding="utf8")


if __name__ == "__main__":
    render()
