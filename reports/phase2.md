# Phase 2 validation comparison

Training covered 2,702 segments from 80 policies. Validation covered 538 segments from 17 separate policies. Both neural models ran for five epochs. All three models used seed 42. Thresholds were selected on these same validation rows, so scores can be optimistic. No test data was used.

| Model | Macro-F1 | Micro-F1 | Hamming loss |
|---|---:|---:|---:|
| logistic | 0.7402 | 0.7524 | 0.0851 |
| rnn | 0.4191 | 0.4157 | 0.3831 |
| lstm | 0.5100 | 0.5522 | 0.2119 |

## F1 by category

| Category | Validation positives | Logistic regression | Simple RNN | LSTM |
|---|---:|---:|---:|---:|
| First Party Collection/Use | 245 | 0.8098 | 0.6667 | 0.7324 |
| Third Party Sharing/Collection | 163 | 0.7723 | 0.4730 | 0.5153 |
| User Choice/Control | 87 | 0.5979 | 0.2806 | 0.3731 |
| User Access/Edit/Deletion | 37 | 0.7733 | 0.1505 | 0.3810 |
| Data Retention | 25 | 0.3810 | 0.1468 | 0.1346 |
| Data Security | 59 | 0.6923 | 0.2048 | 0.4242 |
| Policy Change | 26 | 0.7547 | 0.3590 | 0.5532 |
| Do Not Track | 5 | 1.0000 | 0.7500 | 0.7500 |
| International and Specific Audiences | 50 | 0.8632 | 0.5161 | 0.5833 |
| Other | 241 | 0.7574 | 0.6436 | 0.6530 |

Logistic regression led all ten categories in this run. Its macro-F1 exceeded
the LSTM by 0.2302. Data Retention was the weakest category for all three.
Logistic regression detected all five Do Not Track positives without false
positives. Both recurrent models detected three of five without false positives.
One example changes recall by 20 percentage points. The comparison covers
one seed and one training configuration per model.

[Detailed metrics and confusion matrices](phase2-metrics.json)
