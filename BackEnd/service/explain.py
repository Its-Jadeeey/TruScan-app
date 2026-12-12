"""
explain.py: weight-based indicators for the linear SVM.

The deployed model is a Linear SVM, so its decision value is a sum of per-term parts:

    f(x) = w . x + b = sum_i (w_i * x_i) + b

where x_i is the TF-IDF value of term i in THIS message and w_i is the weight the model learned for
that term. The part w_i * x_i is how much term i pushed this message toward "scam" (positive) or
"not scam" (negative). The indicators shown to the user are the terms with the largest parts, so
they come from the model's own learned weights and change with the message, instead of a fixed list.

Presentation only: this module never changes the prediction, the probability or the risk level.
No heavy imports on purpose, so it can be unit-tested without scikit-learn.
"""
import numpy as np


def _dense_row(m):
    """First row of a (possibly sparse) matrix as a 1-D float array."""
    if hasattr(m, "toarray"):
        m = m.toarray()
    return np.asarray(m, dtype=float).reshape(-1) if np.ndim(m) == 1 else np.asarray(m, dtype=float)[0]


def scam_sign(model, class_names, safe_labels):
    """+1 if a positive decision value means 'scam', -1 if it means 'not scam'. None if not binary."""
    classes = list(getattr(model, "classes_", []))
    if len(classes) != 2 or len(class_names) != 2:
        return None
    scam = [i for i, n in enumerate(class_names) if n.strip().lower() not in safe_labels]
    if len(scam) != 1:
        return None
    return 1.0 if scam[0] == 1 else -1.0


def term_contributions(features, model, vectorizer, sign):
    """[(term, contribution)] for the terms present in the message; contribution > 0 pushes to scam."""
    w = _dense_row(model.coef_)
    x = _dense_row(features)
    names = vectorizer.get_feature_names_out()
    parts = sign * w * x
    idx = np.nonzero(x)[0]
    return [(str(names[i]), float(parts[i])) for i in idx]


def top_terms(contribs, toward_scam=True, n=10, min_part=1e-6):
    """Terms with the largest parts toward scam (or toward not-scam), largest first."""
    if toward_scam:
        sel = [c for c in contribs if c[1] > min_part]
        sel.sort(key=lambda c: -c[1])
    else:
        sel = [c for c in contribs if c[1] < -min_part]
        sel.sort(key=lambda c: c[1])
    return sel[:n]