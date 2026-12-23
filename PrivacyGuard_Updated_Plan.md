# PrivacyGuard: Updated Build Plan

**AI-Based Privacy Policy Analysis and Risk Detection with Logistic Regression and BiLSTM Comparison**

**Project type:** Full-stack web application with a Chrome extension\
**Suggested duration:** 14 weeks of part-time development\
**Primary model:** Optimized TF-IDF + Logistic Regression (LR-hybrid-1)\
**Dataset:** OPP-115, with a separate external-policy evaluation set

------------------------------------------------------------------------

## 1. Project scope

PrivacyGuard analyses privacy policies supplied as pasted text, PDF
files, or website URLs. It segments the policy into clauses, classifies
privacy practices using optimized multi-label Logistic Regression, and applies
transparent rules to identify potentially concerning practices and
missing disclosures.

The system presents findings with the original evidence clauses and
plain-language explanations. It is a privacy-awareness tool, not a legal
compliance checker.

  -----------------------------------------------------------------------
  Priority                            Features
  ----------------------------------- -----------------------------------
  Must have                           Text/PDF/URL input, clause
                                      segmentation, TF-IDF
                                      classification, baseline comparison
                                      and evaluation, risk and
                                      missing-disclosure rules,
                                      evidence-backed explanations, web
                                      UI

  Should have                         Dashboard and analysis history,
                                      report download, policy version
                                      comparison

  Later enhancement                   Chrome extension, implemented after
                                      the web application works reliably

  Stretch                             BERT/Legal-BERT comparison

  Out of scope initially              Legal compliance verdicts,
                                      contradiction detection, user
                                      accounts, cloud deployment,
                                      multilingual support
  -----------------------------------------------------------------------

**Scope control:** SQLite is the initial database. User accounts are
optional and should be added only if time remains after the core
analysis workflow is complete.

## 2. Architecture

``` text
React web application
        |
        v
     FastAPI <---------------- Chrome extension (later phase)
        |
        v
Policy extraction
(PDF / URL / pasted text)
        |
        v
NLP preprocessing and clause segmentation
        |
        v
Saved TF-IDF + Logistic Regression + thresholds (optional BiLSTM comparison)
        |
        v
Multi-label clause classification
        |
        v
Rule-based risk and missing-disclosure detection
        |
        v
Evidence-backed findings and plain-language explanations
        |
        v
SQLite database
        |
        v
Dashboard, history and downloadable report
```

Model training and evaluation happen offline. The API loads the saved
model, tokenizer, label configuration and category thresholds; it does
not retrain the model for each request.

## 3. Technology stack

  -----------------------------------------------------------------------
  Component                           Technology
  ----------------------------------- -----------------------------------
  Frontend                            React, Vite and JavaScript
                                      (TypeScript can be adopted if
                                      preferred)

  Backend                             Python and FastAPI

  Deep learning                       TensorFlow and Keras

  NLP                                 NLTK and/or spaCy

  Main model                          Optimized Logistic Regression

  Baseline models                     TF-IDF + Logistic Regression, RNN
                                      and LSTM

  Dataset                             OPP-115

  Database                            SQLite

  PDF extraction                      PyMuPDF

  Web extraction                      BeautifulSoup

  Extension                           JavaScript and Chrome Manifest V3

  Visualisation                       Chart.js

  Testing                             pytest and appropriate frontend
                                      checks
  -----------------------------------------------------------------------

## 4. Dataset and classification decisions

### 4.1 Primary dataset

Use the OPP-115 annotated privacy-policy corpus as the initial training
and internal evaluation dataset.

-   Keep an untouched copy of the original dataset.
-   Read the dataset documentation and licence before use.
-   Join policy text segments with their annotations.
-   Record how annotator disagreements are consolidated.
-   Preserve policy IDs so data can be split by policy.
-   Document all preprocessing and label-mapping decisions.

### 4.2 Ten initial classification categories

Use the ten OPP-115 top-level categories for the initial experiment:

1.  First Party Collection/Use
2.  Third Party Sharing/Collection
3.  User Choice/Control
4.  User Access/Edit/Deletion
5.  Data Retention
6.  Data Security
7.  Policy Change
8.  Do Not Track
9.  International and Specific Audiences
10. Other

A clause may have more than one category. Therefore, this is a
**multi-label classification** task, not a single-label task.

### 4.3 Multi-label model output

The BiLSTM should use ten sigmoid output units and binary cross-entropy
loss. Each output represents the predicted probability of one category.
Tune a separate decision threshold for each category using the
validation set only.

Do not use softmax, because softmax assumes that only one category can
apply to a clause.

### 4.4 Data splitting

Split data by policy, not by individual clause. A suggested starting
split is 70% training, 15% validation and 15% testing, using a fixed
random seed.

All segments from a particular policy must remain in only one split.
Check category coverage and report any category that is absent or very
rare in a split.

### 4.5 Separate external-policy test set

In addition to the OPP-115 test split, assemble a small set of current,
publicly accessible privacy policies from different websites for an
external generalisation check.

-   Keep these policies separate from model training and threshold
    tuning.
-   Record each policy's source URL, access date and collection method.
-   Do not report model performance on this set as a labelled test score
    unless its clauses have been manually annotated using a documented
    annotation guide.
-   For a quantitative external evaluation, manually annotate a
    manageable sample and, where possible, have a second reviewer check
    the labels.
-   Respect website terms, copyright and dataset licence conditions.

This set helps reveal how the system behaves on newer policies, but it
does not replace the labelled OPP-115 test set.

## 5. Model development and evaluation

### 5.1 Models to compare

1.  TF-IDF + One-vs-Rest Logistic Regression
2.  Simple RNN
3.  LSTM
4.  BiLSTM (academic comparison)

The Phase 4 API uses optimized Logistic Regression. BiLSTM remains available for academic comparison.

### 5.2 Proposed BiLSTM architecture

``` text
Input clause
    |
Tokenisation and sequence padding
    |
Embedding layer
    |
Bidirectional LSTM
    |
Pooling
    |
Dropout
    |
Dense layer
    |
10 sigmoid outputs
    |
Predicted category labels
```

Experiment with trainable embeddings first. Pretrained embeddings such
as GloVe can be tested if compatible with the vocabulary and available
resources.

### 5.3 Class imbalance

-   Plot the number of positive examples for each category.
-   Use class weighting or an appropriate weighted binary cross-entropy
    approach where needed.
-   Tune per-category thresholds on validation data only.
-   Report rare-category performance honestly.

### 5.4 Evaluation metrics

Report:

-   Macro-F1
-   Per-class precision, recall and F1
-   Micro-F1 as an additional overall measure
-   Hamming loss where useful
-   One 2×2 confusion matrix per category

Accuracy alone is insufficient for this imbalanced multi-label task.
Evaluate the final selected model on the held-out OPP-115 test set only
after model and threshold decisions are complete.

## 6. Risk detection and explanations

The classifier identifies which privacy-practice categories are present.
It does **not**, by itself, decide whether a practice is risky or
whether a disclosure is missing. A separate, configurable rule engine
performs that analysis.

### 6.1 Rule design

Store rules in a configuration file such as `rules.yaml`. Each rule
should contain:

-   Unique rule ID
-   Relevant predicted category
-   Conditions or keyword/pattern checks
-   Severity level
-   Plain-language explanation template
-   Evidence requirement

Examples of potential checks:

-   Third-party sharing is described, but the purpose is not clearly
    stated.
-   No clear retention period is found in relevant policy clauses.
-   Deletion or access procedures are not clearly described.
-   Security practices are mentioned without enough detail.

Treat these as review prompts, not definitive findings of wrongdoing.
Absence detection is especially uncertain: a phrase may be expressed in
an unexpected section or wording. Use cautious language such as "not
clearly found in the analysed text."

### 6.2 Evidence clauses for every finding

Every risk or missing-disclosure finding must include its supporting
evidence.

For each finding, store or return:

-   Rule ID and title
-   Severity
-   Finding explanation
-   Evidence clause text
-   Evidence clause ID or reference
-   Relevant predicted category
-   Optional confidence or match details

If a finding concerns a missing disclosure, explain what was searched
for and indicate that the disclosure was not clearly located in the
analysed policy. Do not fabricate an evidence quote for something that
is absent.

### 6.3 Plain-language explanations

Generate explanations from the detected clauses and predefined
templates. For example:

> **Potential concern: Third-party sharing**\
> The policy says that personal information may be shared with
> advertising partners. Review the policy to understand what information
> is shared and why.\
> **Evidence:** "We may share your personal information with advertising
> partners."

This approach is reproducible, keeps explanations tied to source text
and avoids depending on a paid external language-model API.

## 7. Database design

Use SQLite initially. Do not add authentication or user accounts until
the core workflow is complete and there is sufficient time.

Suggested initial tables:

  -----------------------------------------------------------------------
  Table                               Purpose
  ----------------------------------- -----------------------------------
  `analyses`                          Analysis ID, input type, source URL
                                      or filename where appropriate,
                                      timestamp and status

  `clauses`                           Extracted clause text, clause order
                                      and predicted categories

  `findings`                          Rule ID, severity, explanation and
                                      linked evidence clause IDs
  -----------------------------------------------------------------------

Use foreign keys to connect clauses and findings to their analysis.
Store only the information needed for the product, avoid retaining
uploaded policy content unnecessarily, and provide a way to delete
stored analysis records.

The training dataset and trained model files should remain separate from
the application database.

## 8. Backend API

Suggested FastAPI endpoints:

  Endpoint                      Purpose
  ----------------------------- -----------------------------------------
  `POST /analyze/text`          Analyse pasted policy text
  `POST /analyze/pdf`           Extract and analyse an uploaded PDF
  `POST /analyze/url`           Fetch, extract and analyse a policy URL
  `GET /analyses`               List saved analysis history
  `GET /analyses/{id}`          Retrieve one analysis
  `GET /analyses/{id}/report`   Download an analysis report
  `POST /compare`               Compare two policy versions

Apply input validation and sensible file-size and text-length limits.
URL extraction must block localhost, private, link-local and other
non-public destinations, validate resolved IP addresses and re-check
redirects to reduce SSRF risk. Use request timeouts and handle
extraction failures clearly.

## 9. Frontend

Build the web application before the Chrome extension.

Core screens:

1.  Home page and project introduction
2.  Policy input page (text, PDF and URL)
3.  Analysis results page
4.  Risk findings with evidence clauses
5.  Clause list with category filters
6.  Category statistics dashboard
7.  Analysis history
8.  Report download
9.  Policy version comparison

Show risks and findings clearly, but let users inspect the original
clauses behind every result. Include loading, empty, validation and
error states.

## 10. Chrome extension

Build the extension only after the web application and API work
reliably.

Proposed workflow:

1.  User opens a website's privacy policy.
2.  User activates the PrivacyGuard extension.
3.  Extension extracts the accessible page text or lets the user
    select/copy policy text.
4.  Extension sends the text to the FastAPI analysis endpoint.
5.  Backend runs the same extraction, segmentation, classification and
    risk rules as the web application.
6.  Extension displays a short result summary and a link to the full web
    result.

Use Chrome Manifest V3 and request only the permissions needed. The
extension should not contain a separate copy of the model or duplicate
the analysis logic.

## 11. Development phases and timeline

The following is a 14-week part-time plan. Adjust it to college review
dates and actual progress.

### Phase 0: Setup (Week 1)

-   [x] Create the Git repository and project folders.
-   [x] Set up a Python virtual environment.
-   [x] Choose a Python version supported by the selected TensorFlow
    release.
-   [x] Create `requirements.txt`.
-   [ ] Download OPP-115 and read its README and licence.
-   [x] Verify TensorFlow 2.18.1 imports and runs a BiLSTM forward pass on Python 3.11.3.
-   [ ] Verify the dataset files can be opened.

**Completion condition:** Environment works and the dataset is
accessible.

### Phase 1: Data preparation (Weeks 2--3)

-   [x] Use the prejoined SafeAgree segments and categories.
-   [ ] Verify upstream consolidation if original votes become available.
    See README.md for the 114-policy coverage and licensing limitations.
-   [x] Prepare the ten-category multi-label targets.
-   [x] Clean text and normalise whitespace.
-   [x] Split by policy into train, validation and test sets.
-   [x] Check policy IDs do not overlap between splits.
-   [x] Plot category counts and clause-length distributions.
-   [x] Document missing and rare categories.

**Completion condition:** Reproducible `train`, `validation` and `test`
files with no policy overlap.

### Phase 2: Baseline models (Week 4)

-   [x] Train TF-IDF + One-vs-Rest Logistic Regression.
-   [x] Train a simple RNN.
-   [x] Train an LSTM.
-   [x] Implement a shared evaluation script.
-   [x] Record macro-F1, per-class F1 and per-category confusion
    matrices.

**Completion condition:** Baseline results are available in one
comparison table.

[Validation comparison](reports/phase2.md)

### Phase 3: BiLSTM (Weeks 5--6)

-   [x] Implement Embedding → BiLSTM → pooling → dropout → dense output.
-   [x] Use ten sigmoid outputs and binary cross-entropy.
-   [x] Try trainable embeddings.
-   [x] Test pretrained GloVe embeddings in Phase 3.1.
-   [x] Address class imbalance.
-   [x] Tune category thresholds on validation data only.
-   [x] Select the model and evaluate on the held-out test set once.
-   [x] Save the model, tokenizer, label order and thresholds.

**Completion condition:** Model comparison is complete and the selected
BiLSTM artefacts can be loaded for inference.

[Phase 3 comparison](reports/phase3.md)

### Phase 3.1: BiLSTM optimization

-   [x] Compare pretrained GloVe, attention and their combination.
-   [x] Compare fixed 50/50 logistic regression and BiLSTM ensembles.
-   [x] Report validation results without revisiting the held-out test set.

[Phase 3.1 comparison](reports/phase31.md)

### Phase 3.2: Linear model optimization

-   [x] Compare 18 TF-IDF and classifier settings in five policy-level folds.
-   [x] Fit logistic regression and Linear SVM on word and character features.
-   [x] Learn category thresholds from out-of-fold training margins.
-   [x] Verify saved pipelines on validation and preserve the test set.

[Cross-validation and validation comparison](reports/phase32.md)

### Phase 4: Backend and risk engine (Weeks 7--8)

-   [x] Implement text, PDF and URL extraction.
-   [x] Normalize whitespace in paragraph segments. Approximate the presegmented corpus with line breaks and a 160-word cap.
-   [x] Build model prediction services.
-   [x] Implement configurable risk rules.
-   [x] Attach evidence clauses to every finding.
-   [x] Generate plain-language explanations from templates.
-   [x] Create SQLite tables and database operations.
-   [x] Implement API endpoints.
-   [x] Add URL safety checks, request timeouts and upload limits.

**Completion condition:** All three input types return structured
clauses, categories and evidence-backed findings, or a clear extraction
error.

### Phase 5: Frontend (Weeks 9--10)

-   [ ] Build policy input page.
-   [ ] Build results page with findings first.
-   [ ] Display evidence clauses and category filters.
-   [ ] Add Chart.js category statistics.
-   [ ] Add analysis history.
-   [ ] Add report download.
-   [ ] Implement loading, validation and error states.

**Completion condition:** A complete policy analysis works through the
browser.

### Phase 6: Policy version comparison (Week 11)

-   [ ] Create TF-IDF vectors for clauses in both versions.
-   [ ] Match clauses using cosine similarity.
-   [ ] Identify unchanged, modified, added and removed clauses.
-   [ ] Tune matching thresholds on manually prepared sample pairs.
-   [ ] Display changes clearly.

**Completion condition:** A test policy with known edits displays the
expected changes.

### Phase 7: Chrome extension (Week 12)

-   [ ] Build a Manifest V3 popup.
-   [ ] Add an "Analyse this page" action.
-   [ ] Extract accessible policy text or support selected/copied text.
-   [ ] Send content to the existing API.
-   [ ] Display a short risk summary and link to the full result.
-   [ ] Test on several real privacy policy pages.

**Completion condition:** The extension successfully uses the same
backend as the web application.

### Phase 8: Testing and documentation (Weeks 13--14)

-   [ ] Write API tests using pytest.
-   [ ] Test normal and long URLs.
-   [ ] Test redirects and blocked private/local URL destinations.
-   [ ] Test malformed PDFs and unsupported files.
-   [ ] Test scanned PDFs and show a clear message when text extraction
    is unavailable.
-   [ ] Test non-policy text and very short or empty input.
-   [ ] Test long policies and extraction failures.
-   [ ] Test evidence links and report contents.
-   [ ] Evaluate the external-policy set; obtain manual labels if
    quantitative scores are required.
-   [ ] Prepare project report, diagrams and presentation slides.
-   [ ] Rehearse a demo and keep sample inputs that work offline.

**Completion condition:** Main workflows pass tests and the project
documentation and demonstration are ready.

### Stretch goal: BERT or Legal-BERT

Only attempt this after the web application works. Use the same
policy-level data split and evaluation process. Train using a free GPU
environment if needed. Treat it as an additional comparison, not a
replacement for the required BiLSTM.

## 12. Testing strategy

Test the system at three levels.

### Dataset and model tests

-   Verify label dimensions and category order.
-   Verify policy-level split isolation.
-   Check that predictions contain ten probabilities.
-   Check thresholding and multi-label outputs.
-   Verify saved model and tokenizer reload correctly.

### Backend and extraction tests

-   Valid pasted text, PDF and URL.
-   Malformed, empty and oversized PDFs.
-   Scanned PDFs with no extractable text.
-   Non-policy text and very short input.
-   URL timeouts, redirects and blocked private destinations.
-   Missing or malformed model files.
-   Database persistence and report generation.

### End-to-end tests

-   Complete browser analysis.
-   Findings link to the correct evidence clauses.
-   History opens the correct analysis.
-   Reports contain the same findings as the results page.
-   Extension submits text to the same backend and displays its
    response.

## 13. Risks and mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Low F1 on rare categories           Class weighting, validation
                                      thresholds and honest per-class
                                      reporting

  Small and older US-focused dataset  State limitations and test on
                                      separate current policies

  Annotator disagreement              Document a consistent consolidation
                                      method

  Different segmentation at inference Reuse the training segmentation
                                      method

  JavaScript-rendered pages return    Provide paste-text fallback and
  little text                         extension-assisted input

  Scanned PDFs have no extractable    Display a clear message; OCR is out
  text                                of scope initially

  False or unsupported risk findings  Require evidence, use cautious
                                      wording and review rules

  SSRF through URL input              Block private destinations and
                                      validate redirects and resolved IPs

  Running out of time                 Drop stretch goals first;
                                      prioritise core web analysis over
                                      extension polish
  -----------------------------------------------------------------------

## 14. Important project limitations

-   PrivacyGuard identifies potential risks and transparency issues; it
    does not make legal compliance decisions.
-   A predicted category does not automatically mean that the practice
    is harmful.
-   A missing-disclosure result means the system did not clearly find
    the disclosure in the analysed text; it does not prove the
    disclosure is absent from every related document.
-   Model performance is limited by the size, age, domain coverage and
    annotation quality of the training dataset.
-   The external-policy set should not be presented as a labelled
    benchmark unless it has been manually annotated.

## 15. Viva preparation

Be ready to explain:

1.  Why is the task multi-label rather than single-label classification?
2.  Why use a policy-level train/validation/test split?
3.  Why use macro-F1 instead of relying on accuracy?
4.  Why choose BiLSTM over a forward-only LSTM?
5.  What does the risk engine do beyond model classification?
6.  How does every risk finding link to evidence?
7.  How do you reduce SSRF risk in URL extraction?
8.  Why use SQLite initially?
9.  How does the Chrome extension communicate with the backend?
10. What are the system's limitations?

------------------------------------------------------------------------

## 16. First milestone

Do not begin with the frontend or Chrome extension.

Start with the dataset and model experiment:

1.  Download and inspect OPP-115.
2.  Understand its policy segments and annotations.
3.  Build the multi-label dataset with ten categories.
4.  Split it by policy.
5.  Train the Logistic Regression baseline.
6.  Train and evaluate the BiLSTM.
7.  Compare results and confirm that the model artefacts can be loaded.

**The first major milestone is a reproducible BiLSTM model that can
classify privacy-policy clauses into the ten OPP-115 categories.** Build
the application around that validated model.
