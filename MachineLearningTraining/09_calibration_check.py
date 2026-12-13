"""
09_calibration_check.py  -  does the risk score mean what it says?

Each of the 1,952 messages is scored by a model that did not see it in training (same 5-fold split, seed 42, same
TF-IDF settings and SVC with Platt probabilities as the deployed model). The scam probability is then compared with
how often the messages in that probability range really are scams.

Outputs (in results/):
  calibration_levels.csv   - observed scam rate in Low / Medium / High (the cut-offs 35 and 80)
  calibration_bins.csv     - observed scam rate in 10 equal-width probability bins (reliability table)
  calibration_summary.csv  - Brier score and expected calibration error (ECE)

Run from MachineLearningTraining:   python 09_calibration_check.py
"""
import os
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold
from sklearn.svm import SVC
from sklearn.metrics import brier_score_loss

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "processed_dataset.csv")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)
SEED, POS = 42, "scam"

df = pd.read_csv(DATA_PATH).dropna(subset=["text", "label"])
X = df["text"].astype(str).reset_index(drop=True)
y = df["label"].astype(str).reset_index(drop=True)
yb = (y == POS).astype(int).to_numpy()

def make_pipe():
    return Pipeline([
        ("tfidf", TfidfVectorizer(lowercase=True, max_features=20000, ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
        ("clf", SVC(kernel="linear", class_weight="balanced", probability=True, random_state=SEED)),
    ])

p = np.zeros(len(df))
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
for tr, te in cv.split(X, y):
    pipe = make_pipe().fit(X.iloc[tr], y.iloc[tr])
    col = list(pipe.classes_).index(POS)
    p[te] = pipe.predict_proba(X.iloc[te])[:, col]
score = np.round(p * 100)

# 1) the three risk levels
levels = [("Low", 0, 34), ("Medium", 35, 79), ("High", 80, 100)]
rows = []
for name, lo, hi in levels:
    m = (score >= lo) & (score <= hi)
    n = int(m.sum()); scams = int(yb[m].sum())
    rows.append({"level": name, "score_range": f"{lo} to {hi}", "n": n, "scams": scams,
                 "legit": n - scams, "scam_rate_%": round(100 * scams / n, 1) if n else None,
                 "mean_predicted_%": round(100 * p[m].mean(), 1) if n else None})
lv = pd.DataFrame(rows); lv.to_csv(os.path.join(OUT_DIR, "calibration_levels.csv"), index=False)

# 2) reliability table, 10 bins
edges = np.linspace(0, 1, 11)
rows, ece = [], 0.0
for i in range(10):
    lo, hi = edges[i], edges[i + 1]
    m = (p >= lo) & ((p < hi) if i < 9 else (p <= hi))
    n = int(m.sum())
    if n == 0:
        rows.append({"bin": f"{int(lo*100)}-{int(hi*100)}", "n": 0, "predicted_%": None, "observed_scam_%": None}); continue
    pred, obs = p[m].mean(), yb[m].mean()
    ece += n / len(p) * abs(pred - obs)
    rows.append({"bin": f"{int(lo*100)}-{int(hi*100)}", "n": n,
                 "predicted_%": round(100 * pred, 1), "observed_scam_%": round(100 * obs, 1)})
bins = pd.DataFrame(rows); bins.to_csv(os.path.join(OUT_DIR, "calibration_bins.csv"), index=False)

# 3) Brier score and ECE
summ = pd.DataFrame([{"brier_score": round(brier_score_loss(yb, p), 4), "ece": round(ece, 4), "n": len(p)}])
summ.to_csv(os.path.join(OUT_DIR, "calibration_summary.csv"), index=False)

print(f"Rows: {len(df)}  (5-fold stratified, seed {SEED}, out-of-fold Platt probabilities)\n")
print("Risk levels:"); print(lv.to_string(index=False))
print("\nReliability table (predicted vs observed):"); print(bins.to_string(index=False))
print("\nBrier score {:.4f}   ECE {:.4f}".format(summ.brier_score[0], summ.ece[0]))