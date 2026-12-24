# PrivacyGuard demo

Start FastAPI and the React frontend using the commands in the README. Keep
the trained logistic regression bundle in models/phase32.

```mermaid
flowchart LR
    Input[React or Chrome popup] --> API[Local FastAPI]
    API --> Model[TF-IDF and logistic regression]
    Model --> Rules[Review prompts and evidence]
    Rules --> Results[Analysis results]
    Results -->|Opt-in| History[SQLite history]
    History --> Compare[Version comparison]
```

## Offline walkthrough

1. Open the analyzer and paste the earlier version below. Turn on **Save to history** and analyze it.
2. Expand the advertising finding to see the supporting clause. Download the JSON report.
3. Paste the later version, enable saving again, and analyze it.
4. Open **Compare** and choose the two saved versions in chronological order. Look for the modified retention clause, the removed advertising clause, and the added access clause.
5. With internet access, open the Hugging Face privacy policy in Chrome. Use the PrivacyGuard popup with **Save to local history** enabled, then click **Open full analysis**.

### Earlier version

```text
Example Co Privacy Policy
We use reasonable security measures to protect your personal information.
We share your personal information with advertising partners for marketing purposes.
We retain your account information for 30 days after closure.
```

### Later version

```text
Example Co Privacy Policy
We use reasonable security measures to protect your personal information.
We retain your account information for 90 days after closure.
To request access to your personal information, contact our privacy team by email.
```

PrivacyGuard uses logistic regression in the application. BiLSTM remains
available for academic comparison. Prompts point to clauses for review and
do not establish legal compliance.
