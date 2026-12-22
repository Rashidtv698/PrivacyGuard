# Phase 3.1 validation comparison

All runs use 80 training policies and 17 validation policies. Scores use
the same 538 validation segments that set the thresholds. They may be optimistic.
No Phase 3.1 model was evaluated on the held-out test split.

Each neural variant uses a BiLSTM. Attention adds a learned weighted mean
to max pooling. GloVe uses 50 trainable dimensions instead of 64 random ones.
LR+ denotes equal averaging with logistic regression before thresholding.
Simple RNN and LSTM are historical five-epoch runs. BiLSTMs use early stopping.

| Model | Macro-F1 | Micro-F1 | Hamming loss |
|---|---:|---:|---:|
| logistic | 0.7402 | 0.7524 | 0.0851 |
| lr+attention | 0.7202 | 0.7250 | 0.1033 |
| lr+glove | 0.7168 | 0.7425 | 0.0942 |
| lr+glove_attention | 0.7154 | 0.7328 | 0.0972 |
| lr+bilstm | 0.7151 | 0.7327 | 0.0968 |
| glove_attention | 0.6750 | 0.6881 | 0.1136 |
| bilstm | 0.6721 | 0.6848 | 0.1204 |
| attention | 0.6682 | 0.6778 | 0.1286 |
| glove | 0.6579 | 0.6933 | 0.1156 |
| lstm | 0.5100 | 0.5522 | 0.2119 |
| rnn | 0.4191 | 0.4157 | 0.3831 |

## Per-category F1

| Category | Positives | logistic | rnn | lstm | bilstm | lr+bilstm | attention | lr+attention | glove | lr+glove | glove_attention | lr+glove_attention |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| First Party Collection/Use | 245 | 0.810 | 0.667 | 0.732 | 0.768 | 0.811 | 0.766 | 0.799 | 0.793 | 0.815 | 0.788 | 0.814 |
| Third Party Sharing/Collection | 163 | 0.772 | 0.473 | 0.515 | 0.669 | 0.731 | 0.669 | 0.740 | 0.761 | 0.770 | 0.740 | 0.769 |
| User Choice/Control | 87 | 0.598 | 0.281 | 0.373 | 0.491 | 0.566 | 0.470 | 0.563 | 0.529 | 0.584 | 0.467 | 0.556 |
| User Access/Edit/Deletion | 37 | 0.773 | 0.151 | 0.381 | 0.658 | 0.754 | 0.564 | 0.682 | 0.558 | 0.676 | 0.721 | 0.759 |
| Data Retention | 25 | 0.381 | 0.147 | 0.135 | 0.300 | 0.333 | 0.267 | 0.340 | 0.174 | 0.293 | 0.204 | 0.312 |
| Data Security | 59 | 0.692 | 0.205 | 0.424 | 0.598 | 0.653 | 0.712 | 0.748 | 0.648 | 0.680 | 0.630 | 0.674 |
| Policy Change | 26 | 0.755 | 0.359 | 0.553 | 0.760 | 0.760 | 0.745 | 0.760 | 0.745 | 0.778 | 0.756 | 0.750 |
| Do Not Track | 5 | 1.000 | 0.750 | 0.750 | 1.000 | 1.000 | 1.000 | 1.000 | 0.889 | 1.000 | 1.000 | 1.000 |
| International and Specific Audiences | 50 | 0.863 | 0.516 | 0.583 | 0.784 | 0.819 | 0.800 | 0.851 | 0.782 | 0.822 | 0.776 | 0.791 |
| Other | 241 | 0.757 | 0.644 | 0.653 | 0.693 | 0.723 | 0.690 | 0.719 | 0.699 | 0.750 | 0.668 | 0.730 |
