"""
TruScan model comparison: Multinomial Naive Bayes vs Linear SVM (the production model) vs Random Forest.

Run from MachineLearningTraining/ after 01_preprocess.py:
    python 06_compare_models.py

What it does
  * Uses data/processed_dataset.csv (already cleaned and de-duplicated by 01_preprocess.py).
  * Stratified 5-fold cross-validation. TF-IDF is fitted INSIDE each fold (Pipeline), so the test
    fold never leaks into the vocabulary.
  * Also scores each model on the same 70/30 hold-out split that 02_train_model.py uses (random_state=42).
  * Reports accuracy, precision, recall and F1 for the "scam" class (the class that matters), mean +/- std,
    training time and prediction time.
Outputs go to results/ (CSV files and, if matplotlib is installed, two PNG charts).
"""
import os
import time
import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "data", "processed_dataset.csv")
OUT_DIR = os.path.join(BASE_DIR, "results")
os.makedirs(OUT_DIR, exist_ok=True)

SEED = 42
POS = "scam"

df = pd.read_csv(DATA_PATH).dropna(subset=["text", "label"])
X = df["text"].astype(str)
y = df["label"].astype(str)
print("=" * 60)
print("TRUSCAN MODEL COMPARISON")
print("=" * 60)
print(f"Rows: {len(df)}")
print(y.value_counts().to_string(), "\n")


def tfidf():
    # identical settings to 02_train_model.py
    return TfidfVectorizer(lowercase=True, max_features=20000, ngram_range=(1, 2), min_df=1, sublinear_tf=True)


MODELS = {
    "Multinomial Naive Bayes": MultinomialNB(alpha=0.1),
    "Linear SVM (TruScan)": SVC(kernel="linear", class_weight="balanced", random_state=SEED),
    "Random Forest": RandomForestClassifier(n_estimators=300, class_weight="balanced", random_state=SEED, n_jobs=-1),
}

from sklearn.metrics import make_scorer
scoring = {
    "accuracy": make_scorer(accuracy_score),
    "precision": make_scorer(precision_score, pos_label=POS, zero_division=0),
    "recall": make_scorer(recall_score, pos_label=POS, zero_division=0),
    "f1": make_scorer(f1_score, pos_label=POS, zero_division=0),
}

cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
summary, folds = [], []

print("5-fold stratified cross-validation (scam = positive class)")
for name, clf in MODELS.items():
    pipe = Pipeline([("tfidf", tfidf()), ("clf", clf)])
    res = cross_validate(pipe, X, y, cv=cv, scoring=scoring, n_jobs=1, return_train_score=False)
    row = {"model": name}
    for m in ["accuracy", "precision", "recall", "f1"]:
        vals = res[f"test_{m}"]
        row[f"cv_{m}_mean"] = round(float(np.mean(vals)), 4)
        row[f"cv_{m}_std"] = round(float(np.std(vals)), 4)
    row["fit_seconds_per_fold"] = round(float(np.mean(res["fit_time"])), 2)
    row["predict_seconds_per_fold"] = round(float(np.mean(res["score_time"])), 2)
    summary.append(row)
    for i in range(5):
        folds.append({"model": name, "fold": i + 1, **{m: round(float(res[f"test_{m}"][i]), 4) for m in ["accuracy", "precision", "recall", "f1"]}})
    print(f"  {name:26s} acc {row['cv_accuracy_mean']:.4f} +/- {row['cv_accuracy_std']:.4f} | "
          f"P {row['cv_precision_mean']:.4f} R {row['cv_recall_mean']:.4f} F1 {row['cv_f1_mean']:.4f}")

# ---- same hold-out split as 02_train_model.py ----------------------------------------------
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.30, random_state=SEED, stratify=y)
hold = []
print("\nHold-out (same 70/30 split as 02_train_model.py)")
for name, clf in MODELS.items():
    pipe = Pipeline([("tfidf", tfidf()), ("clf", clf)])
    t0 = time.perf_counter(); pipe.fit(X_tr, y_tr); fit_t = time.perf_counter() - t0
    t0 = time.perf_counter(); pred = pipe.predict(X_te); pred_t = time.perf_counter() - t0
    labels = ["not scam", "scam"]
    tn, fp, fn, tp = confusion_matrix(y_te, pred, labels=labels).ravel()
    hold.append({
        "model": name,
        "accuracy": round(accuracy_score(y_te, pred), 4),
        "precision_scam": round(precision_score(y_te, pred, pos_label=POS, zero_division=0), 4),
        "recall_scam": round(recall_score(y_te, pred, pos_label=POS, zero_division=0), 4),
        "f1_scam": round(f1_score(y_te, pred, pos_label=POS, zero_division=0), 4),
        "true_neg": int(tn), "false_pos": int(fp), "false_neg": int(fn), "true_pos": int(tp),
        "fit_seconds": round(fit_t, 2), "predict_ms_per_message": round(1000 * pred_t / len(X_te), 3),
    })
    print(f"  {name:26s} acc {hold[-1]['accuracy']:.4f} | missed scams {fn} | false alarms {fp}")

pd.DataFrame(summary).to_csv(os.path.join(OUT_DIR, "model_comparison_cv.csv"), index=False)
pd.DataFrame(folds).to_csv(os.path.join(OUT_DIR, "model_comparison_folds.csv"), index=False)
pd.DataFrame(hold).to_csv(os.path.join(OUT_DIR, "model_comparison_holdout.csv"), index=False)

# ---- chart (optional) -------------------------------------------------------------------------
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    s = pd.DataFrame(summary)
    x = np.arange(len(s)); w = 0.2
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for i, (m, lab) in enumerate([("accuracy", "Accuracy"), ("precision", "Precision"), ("recall", "Recall"), ("f1", "F1")]):
        ax.bar(x + (i - 1.5) * w, s[f"cv_{m}_mean"], w, yerr=s[f"cv_{m}_std"], label=lab, capsize=3)
    ax.set_xticks(x); ax.set_xticklabels(s["model"], fontsize=9)
    ax.set_ylim(0.8, 1.0); ax.set_ylabel("5-fold CV score (scam = positive)")
    ax.set_title("TruScan: model comparison"); ax.legend(loc="lower right")
    fig.tight_layout(); fig.savefig(os.path.join(OUT_DIR, "model_comparison.png"), dpi=200)
    print("\nChart saved: results/model_comparison.png")
except Exception as e:  # matplotlib missing is fine
    print("\n(chart skipped:", e, ")")

print("\nSaved to results/: model_comparison_cv.csv, model_comparison_folds.csv, model_comparison_holdout.csv")
print("\nPaste-ready table:")
print(pd.DataFrame(summary)[["model", "cv_accuracy_mean", "cv_accuracy_std", "cv_precision_mean", "cv_recall_mean", "cv_f1_mean"]].to_string(index=False))
