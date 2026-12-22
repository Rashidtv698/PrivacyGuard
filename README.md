# PrivacyGuard

Phase 0 sets up the offline policy classification experiment. Application
folders are placeholders for later phases.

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
