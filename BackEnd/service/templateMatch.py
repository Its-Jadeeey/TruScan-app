"""
templateMatch.py: does a message resemble the real messages of the organisation it claims to be from?

A sender name typed by the user is only a claim. Before a message may be cleared on the strength
of that claim, its wording is compared with known-legitimate messages from the same organisation
(data/legit_reference.json). Pure Python, no model needed, so it is cheap and unit-testable.
"""
import json
import math
import os
import re
from collections import Counter

_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "legit_reference.json")
_STOP = set("the a an to of and or is are be for you your in on at it this that with as by from".split())

MATCH_THRESHOLD = 0.45     # cosine similarity needed to count as "looks like their real messages"

_cache = {"mtime": None, "idf": {}, "docs": {}}


def _tokens(text):
    t = (text or "").lower()
    t = re.sub(r"https?://\S+|www\.\S+", " url ", t)
    t = re.sub(r"\[[a-z]+\]", " ", t)          # redaction markers: [code], [phone], ...
    t = re.sub(r"\d+", " num ", t)
    words = [w for w in re.findall(r"[a-z]+", t) if w not in _STOP]
    return words + [a + "_" + b for a, b in zip(words, words[1:])]


def _vec(tokens, idf):
    c = Counter(tokens)
    v = {w: (1 + math.log(n)) * idf.get(w, _DEFAULT_IDF[0]) for w, n in c.items()}
    norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
    return {w: x / norm for w, x in v.items()}


_DEFAULT_IDF = [1.0]


def _load():
    try:
        m = os.path.getmtime(_PATH)
    except OSError:
        _cache.update(mtime=None, idf={}, docs={})
        return
    if _cache["mtime"] == m:
        return
    with open(_PATH, encoding="utf-8") as f:
        data = json.load(f)
    toks = {eid: [_tokens(t) for t in texts] for eid, texts in data.get("entities", {}).items()}
    n = sum(len(v) for v in toks.values()) or 1
    df = Counter()
    for lst in toks.values():
        for t in lst:
            df.update(set(t))
    idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in df.items()}
    _DEFAULT_IDF[0] = math.log(1 + n) + 1
    docs = {eid: [_vec(t, idf) for t in lst] for eid, lst in toks.items()}
    _cache.update(mtime=m, idf=idf, docs=docs)


def score(entity_id, text, exclude_index=None):
    """Highest cosine similarity between `text` and the known-legitimate messages of the entity."""
    _load()
    refs = _cache["docs"].get(entity_id) or []
    if not refs:
        return None                      # no reference messages: cannot judge
    q = _vec(_tokens(text), _cache["idf"])
    best = 0.0
    for i, r in enumerate(refs):
        if i == exclude_index:
            continue
        s = sum(w * r.get(k, 0.0) for k, w in q.items())
        best = max(best, s)
    return best


def matches(entity_id, text):
    s = score(entity_id, text)
    return (s is not None and s >= MATCH_THRESHOLD), s