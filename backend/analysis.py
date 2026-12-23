"""Local inference and evidence-backed review prompts."""
import json
import re
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from fastapi import HTTPException

from scripts.prepare_data import LABELS

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = "LR-hybrid-1"
RULES = json.loads(Path(__file__).with_name("rules.json").read_text())
MAX_TEXT = 150000


def segment(text):
    if len(text) > MAX_TEXT:
        raise HTTPException(413, "Policy exceeds 150,000 characters.")
    if len(text.strip()) < 40 or len(text.split()) < 7:
        raise HTTPException(422, "Provide more readable policy text.")
    if not re.search(r"\b(privacy|information|data|cookies?|personal|tracking|retain|collect|sharing)\b", text, re.I):
        raise HTTPException(422, "No recognizable English privacy policy terms found.")
    parts = []
    for paragraph in text.splitlines():
        words = paragraph.split()
        for start in range(0, len(words), 160):
            parts.append(" ".join(words[start:start+160]))
    if len(parts) > 1500:
        raise HTTPException(413, "Too many paragraphs. Please submit a shorter policy.")
    return parts


@lru_cache(maxsize=2)
def load(name):
    if name == PRIMARY:
        bundle = joblib.load(ROOT / "models/phase32/LR-hybrid-1.joblib")
        predict = bundle["model"].decision_function
    else:
        from scripts.bilstm import load_predictor, predict as neural
        model, bundle = load_predictor()
        def predict(texts):
            return neural(model, texts)
    cut = np.asarray(bundle["thresholds"])
    if bundle["labels"] != LABELS or cut.shape != (10,) or not np.isfinite(cut).all():
        raise ValueError("Invalid model configuration")
    return predict, cut


def classify(texts, name=PRIMARY):
    try:
        predict, thresholds = load(name)
        scores = predict(texts)
        if scores.shape != (len(texts), len(LABELS)) or not np.isfinite(scores).all():
            raise ValueError("Invalid model output")
        return [[label for label, hit in zip(LABELS, row) if hit]
                for row in scores >= thresholds]
    except Exception as exc:
        raise HTTPException(503, f"Check the local {name} model files and dependencies.") from exc


def findings(clauses):
    for rule in RULES:
        category = rule["category"]
        relevant = [c for c in clauses if category in c["categories"]]
        if rule["mode"] == "missing":
            if any(re.search(rule["pattern"], c["text"], re.I) for c in clauses):
                continue
            evidence = relevant[:3]
        else:
            evidence = [c for c in relevant if re.search(rule["pattern"], c["text"], re.I)
                        and not re.search(rule["exclude"], c["text"], re.I)]
            if not evidence:
                continue
        yield {**{k: rule[k] for k in ("id", "title", "severity", "category", "explanation")},
               "kind": rule["mode"], "evidence": [
                   {"clause_id": c["id"], "text": c["text"]} for c in evidence]}


def analyze(text, academic=False):
    texts = segment(text)
    labels = classify(texts)
    clauses = [{"id": i, "text": t, "categories": cats}
               for i, (t, cats) in enumerate(zip(texts, labels), 1)]
    if academic:
        for clause, other in zip(clauses, classify(texts, "BiLSTM")):
            clause["bilstm_categories"] = other
    return dict(model=PRIMARY, academic_comparison=academic, clauses=clauses,
                findings=list(findings(clauses)),
                category_counts={k: sum(k in row for row in labels) for k in LABELS},
                notice="Review prompts only. Missing disclosures may appear elsewhere or use different wording.")
