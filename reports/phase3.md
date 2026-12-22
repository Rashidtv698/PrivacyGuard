# Phase 3 model comparison

## Validation on 538 segments from 17 policies

All models trained on 2,702 segments from 80 policies. The two BiLSTM rows
come from one run. Epoch 5 matches the other neural models' epoch budget.
The selected checkpoint minimized validation loss. All thresholds were tuned
on these validation rows, so validation performance may be optimistic.

| Model | Macro-F1 | Micro-F1 | Hamming loss |
|---|---:|---:|---:|
| TF-IDF + logistic regression | 0.7402 | 0.7524 | 0.0851 |
| Simple RNN | 0.4191 | 0.4157 | 0.3831 |
| LSTM | 0.5100 | 0.5522 | 0.2119 |
| BiLSTM (epoch 5) | 0.5896 | 0.6045 | 0.1647 |
| BiLSTM (selected epoch 12) | 0.6721 | 0.6848 | 0.1204 |

## Validation F1 by category

| Category | Support | Logistic | RNN | LSTM | BiLSTM 5 | Selected BiLSTM |
|---|---:|---:|---:|---:|---:|---:|
| First Party Collection/Use | 245 | 0.8098 | 0.6667 | 0.7324 | 0.7565 | 0.7681 |
| Third Party Sharing/Collection | 163 | 0.7723 | 0.4730 | 0.5153 | 0.6376 | 0.6686 |
| User Choice/Control | 87 | 0.5979 | 0.2806 | 0.3731 | 0.4583 | 0.4914 |
| User Access/Edit/Deletion | 37 | 0.7733 | 0.1505 | 0.3810 | 0.5349 | 0.6582 |
| Data Retention | 25 | 0.3810 | 0.1468 | 0.1346 | 0.1076 | 0.3000 |
| Data Security | 59 | 0.6923 | 0.2048 | 0.4242 | 0.5814 | 0.5983 |
| Policy Change | 26 | 0.7547 | 0.3590 | 0.5532 | 0.7556 | 0.7600 |
| Do Not Track | 5 | 1.0000 | 0.7500 | 0.7500 | 0.7273 | 1.0000 |
| International and Specific Audiences | 50 | 0.8632 | 0.5161 | 0.5833 | 0.6750 | 0.7835 |
| Other | 241 | 0.7574 | 0.6436 | 0.6530 | 0.6620 | 0.6928 |

## Selected BiLSTM on 527 held-out segments from 17 policies

Macro-F1 0.6503, micro-F1 0.6961, Hamming loss 0.1163.
Only the selected BiLSTM was tested. Compare model rankings on validation only.
Do Not Track had five validation and four test positives. One test example
changes its recall by 25 percentage points. Results cover one seed and the
114-policy SafeAgree derivative. No external policies were evaluated.
