# Phase 8 verification

## External evaluation

The shipped LR-hybrid-1 model scored the English MAPP TEST split with its
existing thresholds. The split contains 737 segments from 12 mobile app
policies. MAPP annotates First Party and Third Party practices. Those were
mapped to the two closest OPP-115 categories. Empty labels count as negatives
for these two categories only. The evaluator uses corpus segments directly.

| Category | Positives | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| First Party Collection/Use | 223 | 0.7401 | 0.5874 | 0.6550 |
| Third Party Sharing/Collection | 101 | 0.5234 | 0.6634 | 0.5852 |
| Macro average | | 0.6318 | 0.6254 | 0.6201 |
| Micro average | | 0.6492 | 0.6111 | 0.6296 |

The MAPP annotation scheme and the mobile app domain differ from OPP-115.
These exploratory scores cover two labels and cannot be compared directly
with the ten-label validation Macro-F1. No retraining or threshold tuning
used MAPP. The downloadable corpus remains local.

Reproduce with `.venv\Scripts\python.exe -m scripts.evaluate_mapp` from the
repository root. Data source and citation are in the [MAPP corpus listing](https://www.usableprivacy.org/data)
and the release README. Cite Arora et al. (2022), *A Tale of Two Regulatory
Regimes*, for publications using the corpus.

## Demo and browser verification

The [demo guide](demo.md) includes an architecture diagram and offline
sample policies. The offline rehearsal used the FastAPI endpoints and a
temporary SQLite database. Saving, report retrieval and the comparison
all passed.

In Chrome, the installed extension saved the Hugging Face privacy policy,
showing 112 clauses and two review prompts. **Open full analysis** opened
the matching saved result in the React app.
