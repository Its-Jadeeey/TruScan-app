"""
TruScan threshold analysis: how well do the risk tiers (LOW / MEDIUM / HIGH) separate scams from legit messages?

Run from MachineLearningTraining/ after 01_preprocess.py:
    python 07_threshold_analysis.py

Method
  * Out-of-fold probabilities: every message is scored by a model that never saw it (5-fold CV), using the
    production settings (TF-IDF 20k, 1-2 grams, linear SVM with probability=True).
  * For thresholds 0.10 ... 0.95 it reports precision, recall, F1, false alarms and missed scams when
    "scam probability >= threshold" is treated as a scam call.
  * It then shows what happens at the thresholds TruScan really uses (MEDIUM >= 0.35, HIGH >= 0.80):
    how many real scams and how many legit messages land in each tier.
Outputs go to results/ (CSV files and, if matplotlib is installed, a chart).
"""
import os
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.svm import SVC
from sklearn.metrics import roc_auc_score, average_precision_score

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "processed_dataset.csv")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)

MEDIUM_T = 0.35   # same constants as BackEnd/service/machineLearning.py
HIGH_T = 0.80
SEED = 42

df = pd.read_csv(DATA_PATH).dropna(subset=["text", "label"])
X = df["text"].astype(str)
y = df["label"].astype(str)
is_scam = (y == "scam").to_numpy()

print("=" * 60)
print("TRUSCAN THRESHOLD ANALYSIS (out-of-fold, 5-fold)")
print("=" * 60)
print(f"Rows: {len(df)}  scam: {int(is_scam.sum())}  not scam: {int((~is_scam).sum())}\n")

pipe = Pipeline([
    ("tfidf", TfidfVectorizer(lowercase=True, max_features=20000, ngram_range=(1, 2), min_df=1, sublinear_tf=True)),
    ("clf", SVC(kernel="linear", class_weight="balanced", probability=True, random_state=SEED)),
])
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
proba = cross_val_predict(pipe, X, y, cv=cv, method="predict_proba", n_jobs=1)
classes = sorted(y.unique())               # predict_proba columns follow sorted class order
p_scam = proba[:, classes.index("scam")]

print(f"ROC AUC: {roc_auc_score(is_scam, p_scam):.4f}   PR AUC (scam): {average_precision_score(is_scam, p_scam):.4f}\n")

rows = []
for t in np.round(np.arange(0.10, 0.96, 0.05), 2):
    pred = p_scam >= t
    tp = int((pred & is_scam).sum()); fp = int((pred & ~is_scam).sum())
    fn = int((~pred & is_scam).sum()); tn = int((~pred & ~is_scam).sum())
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    rows.append({"threshold": t, "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4),
                 "false_alarms": fp, "missed_scams": fn, "true_pos": tp, "true_neg": tn})
thr = pd.DataFrame(rows)
thr.to_csv(os.path.join(OUT_DIR, "threshold_analysis.csv"), index=False)
print(thr.to_string(index=False))

best = thr.loc[thr["f1"].idxmax()]
print(f"\nBest F1 at threshold {best['threshold']:.2f} (F1 {best['f1']:.4f}). TruScan flags from {MEDIUM_T} (MEDIUM) and {HIGH_T} (HIGH).")

# ---- the tiers TruScan actually uses ----------------------------------------------------------
tier = np.where(p_scam >= HIGH_T, "HIGH", np.where(p_scam >= MEDIUM_T, "MEDIUM", "LOW"))
t_rows = []
for name in ["LOW", "MEDIUM", "HIGH"]:
    m = tier == name
    n = int(m.sum()); s = int((m & is_scam).sum()); l = n - s
    t_rows.append({"tier": name, "messages": n, "real_scams": s, "legit": l,
                   "share_that_are_scams": round(s / n, 4) if n else None})
tiers = pd.DataFrame(t_rows)
tiers.to_csv(os.path.join(OUT_DIR, "tier_table.csv"), index=False)
print("\nWhat lands in each tier (out-of-fold):")
print(tiers.to_string(index=False))
flag = tier != "LOW"
print(f"\nFlagging MEDIUM or HIGH: caught {int((flag & is_scam).sum())} of {int(is_scam.sum())} scams "
      f"({(flag & is_scam).sum() / is_scam.sum():.1%}); falsely flagged {int((flag & ~is_scam).sum())} of "
      f"{int((~is_scam).sum())} legit messages ({(flag & ~is_scam).sum() / (~is_scam).sum():.1%}).")

# ---- chart (optional) -------------------------------------------------------------------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(thr["threshold"], thr["precision"], marker="o", label="Precision")
    ax.plot(thr["threshold"], thr["recall"], marker="o", label="Recall")
    ax.plot(thr["threshold"], thr["f1"], marker="o", label="F1")
    ax.axvline(MEDIUM_T, linestyle="--", color="gray"); ax.text(MEDIUM_T + 0.01, 0.52, "MEDIUM 0.35", rotation=90, fontsize=8)
    ax.axvline(HIGH_T, linestyle="--", color="gray"); ax.text(HIGH_T + 0.01, 0.52, "HIGH 0.80", rotation=90, fontsize=8)
    ax.set_ylim(0.5, 1.02); ax.set_xlabel("Scam-probability threshold"); ax.set_ylabel("Score (scam = positive)")
    ax.set_title("TruScan threshold analysis (out-of-fold)"); ax.legend(loc="lower left")
    fig.tight_layout(); fig.savefig(os.path.join(OUT_DIR, "threshold_analysis.png"), dpi=200)
    print("\nChart saved: results/threshold_analysis.png")
except Exception as e:
    print("\n(chart skipped:", e, ")")

print("\nSaved to results/: threshold_analysis.csv, tier_table.csv")
