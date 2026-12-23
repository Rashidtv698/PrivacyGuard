# Phase 3.2 · Linear models

## Validation with thresholds learned from training folds

Each finalist was refit on 2,702 segments from 80 training policies.
Thresholds maximize per-label F1 on out-of-fold training margins.
Validation uses 538 segments from 17 other policies. The earlier 74.02%
logistic score used validation itself for threshold tuning. Use the
recomputed LR-original-1 row for a consistent comparison here.

| Model | Macro-F1 | Micro-F1 | Hamming loss |
|---|---:|---:|---:|
| LR-original-1 | 0.7304 | 0.7395 | 0.0944 |
| LR-hybrid-1 | 0.7420 | 0.7469 | 0.0887 |
| SVM-hybrid-0.25 | 0.7416 | 0.7409 | 0.0913 |

## Five-fold search

Selection used mean fold Macro-F1 with a fixed decision margin of zero.
SD is the population standard deviation across five folds. The winning
configurations are LR-hybrid-1 and SVM-hybrid-0.25.
Search scores can be optimistic because the folds also select the winners.
The final number in each name is C, the inverse regularization strength.

| Configuration | Mean | SD | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
|---|---:|---:|---:|---:|---:|---:|---:|
| LR-hybrid-1 | 0.7119 | 0.0204 | 0.7220 | 0.7128 | 0.6798 | 0.7415 | 0.7034 |
| LR-hybrid-4 | 0.7111 | 0.0140 | 0.7190 | 0.7125 | 0.6937 | 0.7323 | 0.6981 |
| SVM-hybrid-0.25 | 0.7067 | 0.0180 | 0.7234 | 0.7055 | 0.6876 | 0.7305 | 0.6863 |
| LR-hybrid-0.25 | 0.7018 | 0.0198 | 0.7087 | 0.7086 | 0.6743 | 0.7313 | 0.6862 |
| LR-original-1 | 0.7006 | 0.0203 | 0.7167 | 0.7027 | 0.6640 | 0.7216 | 0.6980 |
| LR-words-1 | 0.6989 | 0.0189 | 0.7195 | 0.7002 | 0.6691 | 0.7177 | 0.6880 |
| LR-words-4 | 0.6981 | 0.0166 | 0.7167 | 0.6933 | 0.6742 | 0.7170 | 0.6894 |
| LR-original-0.25 | 0.6977 | 0.0148 | 0.7089 | 0.6953 | 0.6726 | 0.7157 | 0.6961 |
| SVM-original-0.25 | 0.6970 | 0.0215 | 0.7281 | 0.6923 | 0.6709 | 0.7147 | 0.6790 |
| LR-original-4 | 0.6967 | 0.0180 | 0.7217 | 0.6952 | 0.6793 | 0.7121 | 0.6752 |
| SVM-words-0.25 | 0.6953 | 0.0181 | 0.7192 | 0.6929 | 0.6721 | 0.7125 | 0.6799 |
| LR-words-0.25 | 0.6943 | 0.0205 | 0.7142 | 0.6967 | 0.6600 | 0.7152 | 0.6854 |
| SVM-hybrid-1 | 0.6910 | 0.0199 | 0.7130 | 0.6996 | 0.6594 | 0.7060 | 0.6770 |
| SVM-original-1 | 0.6892 | 0.0195 | 0.7062 | 0.6950 | 0.6551 | 0.7082 | 0.6816 |
| SVM-words-1 | 0.6872 | 0.0182 | 0.7117 | 0.6838 | 0.6604 | 0.7025 | 0.6774 |
| SVM-hybrid-4 | 0.6850 | 0.0220 | 0.7124 | 0.6907 | 0.6549 | 0.7025 | 0.6642 |
| SVM-original-4 | 0.6775 | 0.0221 | 0.7047 | 0.6803 | 0.6430 | 0.6954 | 0.6640 |
| SVM-words-4 | 0.6672 | 0.0167 | 0.6876 | 0.6708 | 0.6435 | 0.6812 | 0.6527 |

## Validation F1 by category

| Category | Positives | LR-original-1 | LR-hybrid-1 | SVM-hybrid-0.25 |
|---|---:|---:|---:|---:|
| First Party Collection/Use | 245 | 0.8136 | 0.7826 | 0.7712 |
| Third Party Sharing/Collection | 163 | 0.7492 | 0.7736 | 0.7622 |
| User Choice/Control | 87 | 0.6000 | 0.5969 | 0.6029 |
| User Access/Edit/Deletion | 37 | 0.7381 | 0.8250 | 0.8354 |
| Data Retention | 25 | 0.4091 | 0.4615 | 0.4898 |
| Data Security | 59 | 0.6972 | 0.7143 | 0.6863 |
| Policy Change | 26 | 0.7347 | 0.7347 | 0.7500 |
| Do Not Track | 5 | 1.0000 | 0.9091 | 0.9091 |
| International and Specific Audiences | 50 | 0.8315 | 0.8696 | 0.8571 |
| Other | 241 | 0.7308 | 0.7528 | 0.7514 |

## Limitations

Each fold contains 16 policies. Do Not Track has only 4 to 6 positives per
fold and 5 on validation. Near-duplicate text may remain. Validation has
been reused across project phases. No test data entered this experiment.
The original features use word unigrams and bigrams. Words adds trigrams
and removes features present in fewer than two documents. Hybrid adds
character sequences of length 3 to 5 within word boundaries at weight 0.6.
