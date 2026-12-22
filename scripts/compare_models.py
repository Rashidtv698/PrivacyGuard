"""Build the Phase 3 comparison from saved aggregate scores."""
import json
from pathlib import Path

REPORT = Path(__file__).resolve().parents[1] / "reports"


def build():
    phase2 = json.loads((REPORT / "phase2-metrics.json").read_text())
    phase3 = json.loads((REPORT / "phase3-validation.json").read_text())
    test = json.loads((REPORT / "phase3-test.json").read_text())
    best = phase3["config"]["best_epoch"]
    models = dict(zip(["TF-IDF + logistic regression", "Simple RNN", "LSTM"],
                      [phase2["results"][k] for k in ("logistic", "rnn", "lstm")]))
    models["BiLSTM (epoch 5)"] = phase3["epoch5"]
    models[f"BiLSTM (selected epoch {best})"] = phase3["validation"]
    lines = ["# Phase 3 model comparison", "", "## Validation on 538 segments from 17 policies", "",
             "All models trained on 2,702 segments from 80 policies. The two BiLSTM rows",
             "come from one run. Epoch 5 matches the other neural models' epoch budget.",
             "The selected checkpoint minimized validation loss. All thresholds were tuned",
             "on these validation rows, so validation performance may be optimistic.", "",
             "| Model | Macro-F1 | Micro-F1 | Hamming loss |", "|---|---:|---:|---:|"]
    for name, m in models.items():
        lines.append(f"| {name} | {m['macro_f1']:.4f} | {m['micro_f1']:.4f} | {m['hamming_loss']:.4f} |")
    lines += ["", "## Validation F1 by category", "",
              "| Category | Support | Logistic | RNN | LSTM | BiLSTM 5 | Selected BiLSTM |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for name, c in phase3["validation"]["categories"].items():
        values = [m["categories"][name] for m in models.values()]
        assert all(v["support"] == c["support"] for v in values)
        lines.append(f"| {name} | {c['support']} | " +
                     " | ".join(f"{v['f1']:.4f}" for v in values) + " |")
    lines += ["", "## Selected BiLSTM on 527 held-out segments from 17 policies", "",
              f"Macro-F1 {test['macro_f1']:.4f}, micro-F1 {test['micro_f1']:.4f}, "
              f"Hamming loss {test['hamming_loss']:.4f}.",
              "Only the selected BiLSTM was tested. Compare model rankings on validation only.",
              "Do Not Track had five validation and four test positives. One test example",
              "changes its recall by 25 percentage points. Results cover one seed and the",
              "114-policy SafeAgree derivative. No external policies were evaluated."]
    (REPORT / "phase3.md").write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    build()
