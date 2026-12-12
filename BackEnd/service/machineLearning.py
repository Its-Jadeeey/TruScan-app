import os
import re
import joblib
import nltk
from nltk.corpus import stopwords
from nltk.stem import PorterStemmer

try:
    from service import explain
except ImportError:      # run from inside service/
    import explain

nltk.download('stopwords', quiet=True)

stemmer = PorterStemmer()
stop_words = set(stopwords.words('english'))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "..", "model")

MODEL_PATH = os.path.join(MODEL_DIR, "scamClassifier.pkl")
VECTORIZER_PATH = os.path.join(MODEL_DIR, "vectorizer.pkl")
LABEL_PATH = os.path.join(MODEL_DIR, "label_encoder.pkl")

# Labels the training data uses for a legitimate message
SAFE_LABELS = {"safe", "not scam"}

# Risk tiers, based on the model's probability that the text is a scam (0-1).
# Starting values: tune them on your validation data.
HIGH_RISK_THRESHOLD = 0.80   # >= this        -> HIGH   (scam)
LOW_RISK_THRESHOLD  = 0.35   # below this      -> LOW    (safe); in between -> MEDIUM



def preprocess(text: str) -> str:
    text = str(text).lower()

    # 1. Markdown links [text](url) -> keep both parts
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r' \1 \2 ', text)

    # 2. Links: keep the words inside the link, only mark that a link exists
    text = re.sub(r'https?://|www\.', ' url ', text)

    # 3. Phone numbers
    text = re.sub(r'\+?\d[\d\s\-]{7,}', ' phone ', text)

    # 4. Numbers
    text = re.sub(r'\d+', ' num ', text)

    # 5. Remove special characters
    text = re.sub(r'[^\w\s]', ' ', text)

    text = re.sub(r'\s+', ' ', text).strip()

    tokens = [
        stemmer.stem(w)
        for w in text.split()
        if w not in stop_words and len(w) > 1
    ]
    return ' '.join(tokens)


# Load Model (cached: the .pkl files are read once, not on every request)
_MODEL_CACHE = None

def load_model():
    global _MODEL_CACHE
    if _MODEL_CACHE is not None:
        return _MODEL_CACHE
    try:
        model = joblib.load(MODEL_PATH)
        vectorizer = joblib.load(VECTORIZER_PATH)
        label_encoder = None
        if os.path.exists(LABEL_PATH):
            label_encoder = joblib.load(LABEL_PATH)
        _MODEL_CACHE = (model, vectorizer, label_encoder)
        return _MODEL_CACHE
    except Exception as e:
        print(f"Error loading model files: {e}")
        return None, None, None


#  Predict 
def predict(text: str) -> dict | None:
    model, vectorizer, label_encoder = load_model()

    if model is None or vectorizer is None:
        return None

    cleaned = preprocess(text)
    features = vectorizer.transform([cleaned])

    label = model.predict(features)[0]
    proba = model.predict_proba(features)[0]
    confidence = int(round(max(proba) * 100))          # confidence in the model's top class

    # Class names in the same order as `proba`
    if label_encoder:
        class_names = [str(c) for c in label_encoder.inverse_transform(model.classes_)]
        prediction = label_encoder.inverse_transform([label])[0]
    else:
        class_names = [str(c) for c in model.classes_]
        prediction = str(label)

    # Probability that the text is a scam = 1 - probability of the safe class(es)
    safe_prob = sum(
        p for name, p in zip(class_names, proba)
        if name.strip().lower() in SAFE_LABELS
    )
    scam_probability = float(max(0.0, min(1.0, 1.0 - safe_prob)))

    # Explain anything that is not clearly safe
    is_clearly_safe = scam_probability < LOW_RISK_THRESHOLD
    sign = explain.scam_sign(model, class_names, SAFE_LABELS)
    indicators = extract_indicators(features, vectorizer, is_clearly_safe, model=model, sign=sign)

    return {
        "prediction": prediction,
        "confidence": confidence,
        "scam_probability": scam_probability,
        "scam_type":  "safe" if is_clearly_safe else "Scam",
        "indicators": indicators,
    }


# ── Explainability layer ──────────────────────────────────────
# NOTE: presentation-only. It does not participate in the model's decision;
# it looks at which TF-IDF terms the ALREADY-TRAINED model scored highest for
# this input and maps those terms to a human-readable label.
_KEYWORD_LABELS = {
    "verify":         "Requests account verification",
    "otp":            "Requests a one-time PIN (OTP)",
    "password":       "Requests a password or login credentials",
    "click":          "Contains a call-to-action link",
    "url":            "Contains a suspicious link",
    "gcash":          "References a financial/eWallet account",
    "maya":           "References a financial/eWallet account",
    "bank":           "References a bank account",
    "suspend":        "Threatens account suspension",
    "urgent":         "Uses urgent or threatening language",
    "prize":          "Claims an unexpected prize or reward",
    "win":            "Claims an unexpected prize or reward",
    "won":            "Claims an unexpected prize or reward",
    "congratulations":"Claims an unexpected prize or reward",
    "limited":        "Creates a false sense of urgency",
    "expire":         "Creates a false sense of urgency",
    "confirm":        "Requests confirmation of personal details",
    "account":        "References your account",
    "phone":          "Contains a phone number",
    "delivery":       "References a parcel or delivery",
    "courier":        "References a parcel or delivery",
    "fee":            "Requests payment of a fee",
    "payment":        "Requests payment",
    "invest":         "Promotes an investment opportunity",
    "guarantee":      "Promises guaranteed returns",
    "job":            "References a job or income opportunity",
    "income":         "Promises easy income",
    "grant":          "Offers a government or financial grant",
    "assistance":     "Offers government or financial assistance",
    "beneficiary":    "Mentions a beneficiary or claim",
    "financial":      "References financial matters",
    "registration":   "Asks you to register or confirm a registration",
    "selected":       "Says you were selected to receive something",
    "claim":          "Asks you to claim something",
    "refund":         "Mentions a refund",
}

# Tokens the preprocessing step inserts in place of numbers and phone numbers; they say nothing by themselves.
_PLACEHOLDERS = {"num", "phone"}

_STEMMED_LABELS = {stemmer.stem(k): v for k, v in _KEYWORD_LABELS.items()}

_GENERIC_FALLBACK = "Uses language patterns commonly seen in scam messages"
_SAFE_FALLBACK    = "No suspicious patterns detected"


def _label_for(term: str) -> str:
    return _STEMMED_LABELS.get(term, _GENERIC_FALLBACK)


_SAFE_WORD_LABEL = "Wording common in legitimate messages"


def _lookup(term):
    """Label for a term; for a two-word term, the label of either word."""
    if term in _STEMMED_LABELS:
        return _STEMMED_LABELS[term]
    for tok in term.split():
        if tok in _STEMMED_LABELS:
            return _STEMMED_LABELS[tok]
    return None


def _labels_from_terms(terms, limit=5, extra_words=2):
    """Friendly labels for the terms that have one; then up to `extra_words` of the strongest
    unlabelled terms are shown as the word itself, so a learned scam word is never hidden.
    Number and phone placeholders are skipped."""
    out, unlabelled = [], []
    for t in terms:
        lab = _lookup(t)
        if lab:
            if lab not in out:
                out.append(lab)
        elif not all(tok in _PLACEHOLDERS for tok in t.split()):
            unlabelled.append(t)
    for t in unlabelled[:extra_words]:
        out.append(f'Scam-associated wording: "{t}"')
    return out[:limit]


def extract_indicators(features, vectorizer, is_safe: bool, model=None, sign=None) -> dict:
    """
    Explain the prediction with the model's own learned weights.

    For the Linear SVM, f(x) = sum(w_i * x_i) + b, so each term in the message adds w_i * x_i toward
    scam or toward not scam. The terms with the largest parts toward the shown result are listed,
    mapped to friendly labels where a label exists. If the weights cannot be read (a different
    model type), the earlier TF-IDF ranking is used so the app never fails to explain a result.
    """
    try:
        if model is not None and sign is not None and hasattr(model, "coef_"):
            contribs = explain.term_contributions(features, model, vectorizer, sign)
            if is_safe:
                safe_terms = explain.top_terms(contribs, toward_scam=False, n=5)
                words = [t for t, _ in safe_terms]
                feats = [_SAFE_FALLBACK] if not words else [_SAFE_FALLBACK] + [f"{_SAFE_WORD_LABEL}: \"{w}\"" for w in words[:3]]
                return {"keywords": words, "top_features": feats,
                        "weights": [{"term": t, "part": round(c, 3)} for t, c in safe_terms]}
            scam_terms = explain.top_terms(contribs, toward_scam=True, n=10)
            terms = [t for t, _ in scam_terms]
            labels = _labels_from_terms(terms) or [_GENERIC_FALLBACK]
            return {"keywords": terms, "top_features": labels,
                    "weights": [{"term": t, "part": round(c, 3)} for t, c in scam_terms]}
    except Exception as e:                      # explanation must never break a scan
        print(f"Weight-based explanation unavailable, using TF-IDF ranking: {e}")
    return _extract_indicators_tfidf(features, vectorizer, is_safe)


def _extract_indicators_tfidf(features, vectorizer, is_safe: bool) -> dict:
    """
    Explain the prediction by surfacing the top TF-IDF terms this specific
    input scored highest on, mapped to friendly labels (see note above).
    """
    if is_safe:
        return {"keywords": [], "top_features": [_SAFE_FALLBACK]}

    feature_names = vectorizer.get_feature_names_out()
    scores        = features.toarray()[0]
    top_indices   = scores.argsort()[::-1][:10]
    top_terms     = [feature_names[i] for i in top_indices if scores[i] > 0]

    friendly_labels = []
    for term in top_terms:
        label = _label_for(term)
        if label not in friendly_labels:
            friendly_labels.append(label)
        if len(friendly_labels) >= 5:
            break

    if not friendly_labels:
        friendly_labels = [_GENERIC_FALLBACK]

    return {
        "keywords":     top_terms,
        "top_features": friendly_labels,
    }