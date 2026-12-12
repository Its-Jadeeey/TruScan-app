"""
08_cv_deployed_metrics.py  -  per-fold metrics of the deployed model (fills Table 9).

Same data, same TF-IDF settings, same SVM and same 5-fold split (random_state=42) as 06_compare_models.py.
Reports accuracy, precision, recall, F1, AUC and MCC for each fold (scam = positive class), then the mean and the
standard deviation over the 5 folds (SD = sqrt( (1/k) * sum (m_i - mean)^2 ), the same as numpy.std).

Run from MachineLearningTraining:   python 08_cv_deployed_metrics.py
Output: results/cv_deployed_folds.csv and results/cv_deployed_summary.csv
"""
import os
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                             roc_auc_score, matthews_corrcoef)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "processed_dataset.csv")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)
SEED, POS = 42, "scam"

df = pd.read_csv(DATA_PATH).dropna(subset=["text", "label"])
X = df["text"].astype(str).reset_index(drop=True)
y = df["label"].astype(str).reset_index(drop=True)
yb = (y == POS).astype(int)

def make_pipe():
    return Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, max_features=20000, ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ("clf", SVC(kernel="linear", class_weight="balanced", random_state=SEED)),
    ])

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
rows = []
for k, (tr, te) in enumerate(cv.split(X, y), 1):
    pipe = make_pipe().fit(X.iloc[tr], y.iloc[tr])
    pred = pipe.predict(X.iloc[te])
    score = pipe.decision_function(X.iloc[te])          # positive = classes_[1]
    if pipe.classes_[1] != POS:
        score = -score
    rows.append({
        "fold": k,
        "accuracy": accuracy_score(y.iloc[te], pred),
        "precision": precision_score(y.iloc[te], pred, pos_label=POS, zero_division=0),
        "recall": recall_score(y.iloc[te], pred, pos_label=POS, zero_division=0),
        "f1": f1_score(y.iloc[te], pred, pos_label=POS, zero_division=0),
        "auc": roc_auc_score(yb.iloc[te], score),
        "mcc": matthews_corrcoef(y.iloc[te], pred),
    })
folds = pd.DataFrame(rows)
folds.to_csv(os.path.join(OUT_DIR, "cv_deployed_folds.csv"), index=False)

summary = []
for m in ["accuracy", "precision", "recall", "f1", "auc", "mcc"]:
    v = folds[m].to_numpy()
    summary.append({"metric": m, "mean": v.mean(), "sd": v.std()})   # ddof = 0
summary = pd.DataFrame(summary)
summary.to_csv(os.path.join(OUT_DIR, "cv_deployed_summary.csv"), index=False)

print(f"Rows: {len(df)}  (5-fold stratified, seed {SEED})")
print(folds.round(4).to_string(index=False))
print("\nTable 9 values (accuracy, precision, recall, F1 in %, SD in percentage points):")
for _, r in summary.iterrows():
    if r["metric"] in ("auc", "mcc"):
        print(f"  {r['metric'].upper():9s} mean {r['mean']:.4f}   SD {r['sd']:.4f}")
    else:
        print(f"  {r['metric']:9s} mean {100*r['mean']:.2f}%   SD {100*r['sd']:.2f}")