# PrivacyGuard

PrivacyGuard analyzes privacy policies and highlights data practices and
points to check. [Try PrivacyGuard on Render](https://privacyguard-bm9a.onrender.com/).

## Windows setup

Run from the repository root in PowerShell with uv installed.

```powershell
uv venv --python 3.11 .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.venv\Scripts\python.exe -m pytest -q
```

The tests use synthetic archives. For the full check, download OPP-115
from the [Usable Privacy Policy Project](https://www.usableprivacy.org/data)
and save the original ZIP as `data/raw/OPP-115_v1_0.zip`. Review the
bundled README and licence before use. The publisher limits use to
research, teaching and scholarship. Keep the corpus out of Git.

```powershell
.venv\Scripts\python.exe scripts/check_setup.py
```

The check runs a small BiLSTM forward pass, verifies ZIP integrity and
checks that the sanitized policies and annotation CSVs have 115 matching
policy IDs. It does not train a model or modify the archive.

See the [build plan](PrivacyGuard_Updated_Plan.md) for the next milestones.

## Phase 1 preparation

The local input is the [SafeAgree derivative](https://huggingface.co/datasets/exiort/SafeAgree-OPP115/tree/266976ab43363a2db8be43680440c6c81ff191c7/data).
All three local SHA-256 hashes matched this revision. Place its three Parquet
files in data/raw, then run the following before the corpus integration test.

```powershell
.venv\Scripts\python.exe scripts/prepare_data.py
.venv\Scripts\python.exe -m pytest -q
```

The original ZIP check above applies only to the official archive.
Generated files stay under data/processed. merged.jsonl preserves each
policy/segment key with whitespace-normalized text and a binary label vector.
The three split files have the same format. manifest.json records label order,
hashes, split counts and training weights. counts.txt plots label and length counts.

| Split | Policies | Segments | Do Not Track |
|---|---:|---:|---:|
| Train | 80 | 2702 | 23 |
| Validation | 17 | 538 | 5 |
| Test | 17 | 527 | 4 |

The supplied training set included every validation and test policy.
We discard those assignments. Seed 42 generates candidate partitions of
whole policies grouped by shared case-folded, whitespace-normalized text.
We select for coverage and approximate 70/15/15 shares of segments and
each label. Near-duplicates and related websites may still span splits.
Fit vocabulary and models on train only. Tune thresholds on validation only.

The derivative supplies prejoined categories. We retain every category key,
mapping "User Access, Edit and Deletion" to "User Access/Edit/Deletion".
Individual annotator votes are unavailable, so agreement and the upstream
consolidation rule cannot be verified. Only 114 distinct IDs appear versus
115 expected. The missing identity and reason are unknown without an
original roster. Do not claim full OPP-115 coverage.

For future weighted binary cross-entropy, positive weights are the square root
of training negatives divided by positives per label, damping extreme ratios.
Do Not Track receives about 10.79 times the positive loss weight of a unit
weight. No model has been trained. With four test positives, one prediction
changes recall by 25 percentage points. Report support alongside metrics.

### Academic use pending clarification

The [original publisher](https://www.usableprivacy.org/data) limits use to
research, teaching and scholarship under noncommercial terms. Cite Wilson
et al. (2016), [The Creation and Analysis of a Website Privacy Policy Corpus](https://aclanthology.org/P16-1126/),
and the derivative. The SafeAgree card and repository metadata declare no
separate license. Matching hashes verify provenance only. Confirm permissions
for the processed annotations and summaries with the maintainer and original
publisher before academic use or redistribution. Keep data local.

## Phase 2 baselines

Run `.venv\Scripts\python.exe -m scripts.baselines` from the project root
for a synthetic smoke test. Its scores only check that training and reporting
work. After resolving the derivative permissions, use
`.venv\Scripts\python.exe -m scripts.baselines --processed --epochs 5`
for Phase 1 train and validation data.

The runner fits TF-IDF with balanced one-vs-rest logistic regression,
a SimpleRNN and an LSTM. Neural models use training-only square-root
positive weights and a 160-token limit for processed data. Validation F1
selects each category threshold from 0.05 through 0.95 in steps of 0.05.
Scores on these same validation rows can be optimistic, especially with
five Do Not Track positives. The runner never reads test.jsonl.

Each run replaces comparison.md and metrics.json under models/baselines/
in either synthetic/ or validation/. Confusion matrix rows are actual
negative/positive and columns are predicted negative/positive.

## Phase 3 BiLSTM

Run `.venv\Scripts\python.exe -m scripts.bilstm` in a fresh workspace
after Phase 1. The training command protects an existing models/bilstm/config.json.
It fits a train-only vocabulary, 160-token inputs, trainable 64-dimensional
embeddings, 32 LSTM units per direction, global max pooling, 20% dropout and
ten sigmoid outputs. Adam minimizes weighted binary cross-entropy with the
same training-derived weights as the recurrent baselines. Training uses seed
42 and batches of 32 for up to 15 epochs with patience 3 on validation loss.

The export under models/bilstm/saved_model includes text vectorization.
The training script reloads it and compares probabilities and decisions on
every validation example. The label order and thresholds are in config.json.
For inference from the repository root use the following Python code.

```python
from scripts.bilstm import load_predictor, predict

model, config = load_predictor()
scores = predict(model, ["We store account data for thirty days."])[0]
labels = [name for name, score, threshold in
          zip(config["labels"], scores, config["thresholds"]) if score >= threshold]
```

The separate `--test` mode uses the frozen configuration once and refuses
to overwrite reports/phase3-test.json. Keep that result out of model selection.
Run `.venv\Scripts\python.exe -m scripts.compare_models` to regenerate the
[comparison](reports/phase3.md) from the Phase 2 and Phase 3 reports.

## Phase 3.1 experiments

The [comparison](reports/phase31.md) uses only training and validation.
Keep the original Phase 3 export in models/bilstm. For a fresh run, download
[GloVe Wiki Gigaword 50d](https://github.com/piskvorky/gensim-data/releases/download/glove-wiki-gigaword-50/glove-wiki-gigaword-50.gz)
to data/raw/glove-wiki-gigaword-50.gz. Keep the file compressed.
The loader checks its SHA-256 and initializes unmatched training words
randomly. All vectors remain trainable. Run these commands from the root.

```powershell
.venv\Scripts\python.exe -m scripts.optimize attention
$env:TF_NUM_INTRAOP_THREADS='3'
$env:TF_NUM_INTEROP_THREADS='2'
.venv\Scripts\python.exe -m scripts.optimize glove glove_attention
.venv\Scripts\python.exe -m scripts.ensembles
```

These commands replace the Phase 3.1 exports in models/phase31.
Each variant uses the Phase 3 training budget and loss. The attention
variants learn one score per token and use a masked softmax to add a
weighted sequence summary alongside max pooling. The ensemble script
rebuilds logistic regression, verifies its validation metrics, then
averages its probabilities with each BiLSTM at equal weights. It tunes
each blend's thresholds separately. Run inference on trusted local exports
with `scripts.ensembles.classify("glove_attention", ["We share data with advertisers."])`
after importing scripts.ensembles. The other supported names are bilstm,
attention and glove. Each selects the neural half of the blend.

## Phase 3.2 linear model search

Run the following commands from the root with Phase 1 outputs present.

```powershell
.venv\Scripts\python.exe -m scripts.linear_cv
.venv\Scripts\python.exe -m scripts.report_linear
```

The script assigns the 80 training policies to five folds with seed 42.
Policies sharing identical case-folded, whitespace-normalized clauses stay
together. The assignment balances segment and label counts across candidate
partitions without using model scores. All candidates share the assignment.
TF-IDF vocabulary, document frequencies and class weights are learned inside
each training fold. Each one-vs-rest classifier uses balanced class weights.
The grid compares C of 0.25, 1 and 4 and three feature sets. Hybrid character
features use min_df 3 and a 30,000-feature cap. All TF-IDF uses sublinear TF.

See [results](reports/phase32.md) and [fold assignments and metrics](reports/phase32.json).
The original logistic configuration and the highest mean Macro-F1 model
from each family are refit and saved under models/phase32. Each local joblib
bundle contains model, labels and thresholds. Only load trusted bundles.
Use model.decision_function on a list of clauses and compare each margin
with its stored threshold. These margins are not calibrated probabilities.

## Phase 4 local API

Install requirements in the project environment and keep the trusted Phase 3.2
bundle at models/phase32/LR-hybrid-1.joblib. Run from the repository root.

```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [interactive API docs](http://127.0.0.1:8000/docs). This is a local
single-user prototype without login. Keep it on loopback. Saved analysis
text is readable in data/history.sqlite3 until deleted. Uploaded PDFs, URL
strings and filenames are not stored in the history database.

```powershell
$body = @{text='We share your personal information with advertising partners for marketing purposes.'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri 'http://127.0.0.1:8000/analyze/text' -ContentType application/json -Body $body
```

- POST /analyze/text takes JSON with a text field. POST /analyze/url takes a url
  field. POST /analyze/pdf accepts a multipart file field named file.
- Add ?save=true for history and ?academic=true for the original Phase 3
  BiLSTM labels alongside the primary predictions. Only the logistic model's
  margin thresholds drive counts and findings. BiLSTM needs models/bilstm.
- GET /analyses lists saved summaries. GET or DELETE /analyses/{id} reads
  or deletes one result. GET /analyses/{id}/report downloads its JSON.
- POST /compare takes before and after fields containing saved IDs. It
  compares triggered rule IDs and counts per category.
- The first matching request loads each local model. Missing files return 503.
  Restart after replacing models or editing backend/rules.json.

The corpus contains presegmented text. The API approximates paragraphs using
line breaks, HTML blocks or PDF text blocks and splits long passages at 160
words. Newline formatting and rule phrasing can change findings. Missing
disclosures are heuristic prompts. Their evidence may be empty or show only
related passages. Review the original policy before drawing conclusions.

Inputs require fixed-length requests. Limits are 150,000 characters, 1,500
segments, 100 PDF pages, 5 MiB per PDF and 2 MiB per webpage. The URL reader
accepts static public HTTP(S) pages on default ports, checks DNS answers on
each hop, pins the connection address and follows at most three redirects.
Paste policy text for JavaScript-only or unsupported pages. Scans need OCR.

## Phase 5 React frontend

Start FastAPI from the project root as described above. In a second
PowerShell terminal at the root, run the following commands.

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev -- --host 127.0.0.1 --strictPort
```

Open [PrivacyGuard](http://127.0.0.1:5173/). Vite forwards /api requests
to FastAPI on 127.0.0.1:8000. The browser never loads the model files.
Run `npm.cmd --prefix frontend run build` to build the web assets. For
local production preview, use `npm.cmd --prefix frontend run preview`
with FastAPI running. A separate static deployment requires an equivalent
/api proxy that strips the prefix.

Select **Try sample policy** and **Analyze policy** to try the app.
Expand findings to inspect evidence and use the category selector to
filter clauses. The web app saves analyses in the current browser, where
you can reopen, compare, download or delete them. Clearing site data
removes browser history. URL analysis contacts the target site.
BiLSTM comparison remains available via the FastAPI academic option.

## Phase 6 policy comparison

Analyze both versions, then open **Compare** and
select the earlier and later analyses. The view shows clause changes
side by side and counts new and cleared review prompts. The browser sends
both selected versions to the API for comparison without saving them there.

The API pairs exact normalized text first, then matches remaining clauses
one-to-one using character TF-IDF cosine similarity at 0.55. This initial
cutoff was checked on a small known-edit fixture. Major rewrites, split
paragraphs and merged paragraphs may appear as removals and additions.

## Chrome extension

[Download PrivacyGuard for Chrome (ZIP)](https://github.com/Rashidtv698/PrivacyGuard/releases/download/extension-v0.8.0/PrivacyGuard-Chrome-0.8.0.zip)

1. Download and unzip the extension.
2. Open `chrome://extensions` in Chrome and turn on **Developer mode**.
3. Click **Load unpacked** and select the extracted folder containing
   `manifest.json`. Keep that folder on your computer while using the extension.
4. Open a privacy policy, choose **PrivacyGuard** from Chrome’s Extensions
   menu, and click **Analyze this page**. Highlight a passage first to
   review just that text.

The extension uses the live service and needs an internet connection.
To update it, download and extract the new release into the same folder,
then click **Reload** on PrivacyGuard’s card in `chrome://extensions`.

The extension sends the selected text or visible page content to the
PrivacyGuard API on Render only when you click **Analyze this page**. When
the service has been idle, the first request may take a minute. Use
**Download full analysis (JSON)** to keep a copy of the report. See the
[extension privacy policy](PRIVACY.md).

## Phase 8 verification

See the [external evaluation and verification report](reports/phase8.md)
and the [demo guide with offline inputs](reports/demo.md).

## Public web deployment

The Dockerfile serves the production React build and the public FastAPI
routes on one port. The public API accepts analyses without writing a
history database. The Chrome extension uses the public API.

Confirm permission to host the trained classifier before uploading a
container image. The classifier is intentionally outside Git. Once cleared,
build an image from this workspace and push it to an authorized image
registry. Use that image to create a Render Docker web service. The
container uses Render's `PORT` environment variable. Verify that the root
page opens and run a sample analysis at the Render URL.
