"""
Verified-source check for TruScan.

A rule layer that runs AFTER the TF-IDF + Linear SVM model. It never changes
the model, its features or its metrics. It reads the message origin (sender
ID, phone number, e-mail address or link domain) and compares it with a
curated list of official Philippine senders and domains
(data/verified_sources.json), then returns:

  * a status      : verified | mismatch | spoofed | unverified | not_provided
  * indicators    : human-readable reasons (English + Filipino)
  * an adjustment : how the final risk level moved relative to the model

Decision rules
  A  Look-alike or impersonating link/sender  -> forced HIGH
  B  Official source AND only official links  -> LOW if the message asks for no
                                                  OTP/PIN/password/payment/reply;
                                                  otherwise capped at MEDIUM.
                                                  Always with a spoofing caution
  C  Brand mentioned but the origin is not that brand (free e-mail, unknown
     domain, shortener, unrelated number)      -> raised one level
  E  Only a link on an official domain that hosts other people's pages (facebook.com ...) and
     nothing else in the message               -> a High model score is capped at Medium
  D  Nothing to check                           -> model result unchanged
"""
import json
import os
import re
from urllib.parse import urlparse, unquote

try:
    from service import templateMatch
except ImportError:          # run from inside service/ in tests
    import templateMatch

_DATA_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "verified_sources.json",
)

FREE_MAIL = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com",
    "proton.me", "protonmail.com", "aol.com", "mail.com", "ymail.com",
}
SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.ly", "cutt.ly", "is.gd", "rebrand.ly",
    "shorturl.at", "ow.ly", "buff.ly", "tiny.cc", "s.id", "rb.gy",
}
# Social / messaging platforms. A bank's footer often links to its pages there. These links are
# contact channels, not proof of anything, so they do not stop a verified sender from being verified.
SOCIAL_HOSTS = {
    "facebook.com", "fb.com", "m.me", "messenger.com", "x.com", "twitter.com", "instagram.com",
    "youtube.com", "youtu.be", "linkedin.com", "tiktok.com", "t.me", "wa.me", "viber.com",
}
# Zero-width and soft-hyphen characters are common in real marketing e-mails (and in disguised
# links). Left in, they split a link such as "www.<ZWNJ>bank.<ZWNJ>com" so no host is found.
_INVISIBLE_RE = re.compile("[\u200b-\u200f\u2060\ufeff\u034f\u00ad\u180e]")


def _clean(text):
    return _INVISIBLE_RE.sub("", text or "")


# Second-level labels that belong to a country code, e.g. com.ph, gov.ph, co.uk.
_CC_SECOND = {"com", "co", "net", "org", "gov", "edu", "ac"}


def _registrable(host):
    """Rough registrable domain: ph.tala.co -> tala.co, shop.example.com.ph -> example.com.ph."""
    parts = [p for p in (host or "").lower().strip(".").split(".") if p]
    if len(parts) <= 2:
        return ".".join(parts)
    if len(parts[-1]) == 2 and parts[-2] in _CC_SECOND:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _is_social(host):
    return any(host == d or host.endswith("." + d) for d in SOCIAL_HOSTS)


_TLDS = (
    "com|net|org|ph|info|biz|co|io|xyz|top|site|online|club|shop|store|live|"
    "link|click|vip|icu|cc|me|app|dev|ly|gl|gd|id|to|us|uk|asia|work|support|"
    "help|cloud|tech|website|page|cyou|fun|buzz|gov|edu|ws|tk|ml|ga|cf|gq"
)
_HOST_RE = re.compile(
    r"(?<![@\w./-])((?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:xn--[a-z0-9-]+|" + _TLDS + r"))(?![a-z0-9-])",
    re.I,
)
_URL_RE = re.compile(r"https?://([^\s/?#]+)", re.I)
_EMAIL_RE = re.compile(r"^[^@\s]+@([a-z0-9.-]+\.[a-z]{2,})$", re.I)
_PHONE_RE = re.compile(r"^\+?[\d\s\-()]{7,}$")
# Requests that make a message dangerous even when the sender looks official.
# "Do not share your OTP" is a warning, not a request, so negated phrases are skipped.
_ASK_SECRET_RE = re.compile(
    r"\b(send|share|give|provide|reply|enter|submit|type|tell|ibigay|ipadala|i-?type)\b[^.!?\n]{0,25}?"
    r"\b(otp|pin|mpin|password|cvv|card number|account number|login)\b", re.I)
_ASK_PAY_RE = re.compile(
    r"\b(pay|send|transfer|deposit|ipadala|magbayad)\b[^.!?\n]{0,30}?"
    r"(\bfee\b|\bmoney\b|\bpesos?\b|₱|\bphp\b|\bp\s?\d)", re.I)
_ASK_REPLY_RE = re.compile(r"\breply\s+[\"']?(yes|y|1)\b", re.I)
_NEGATION_RE = re.compile(r"(do not|don'?t|never|huwag|wag|hindi)\s*$", re.I)


_CONDITIONAL_RE = re.compile(r"\bif\s+you\s+(personally\s+)?(initiated|requested|started|made)\b", re.I)


def asks_for_sensitive(text):
    """True if the message asks the reader for a secret, a payment or a 'yes' reply."""
    text = text or ""
    for rx in (_ASK_SECRET_RE, _ASK_PAY_RE, _ASK_REPLY_RE):
        for m in rx.finditer(text):
            if _NEGATION_RE.search(text[max(0, m.start() - 20):m.start()]):
                continue
            # "Only enter an OTP if you personally initiated the request" is advice, not a request.
            if _CONDITIONAL_RE.search(text[m.end():m.end() + 60]) and re.search(r"\bonly\s*$", text[max(0, m.start() - 12):m.start()], re.I):
                continue
            return True
    return False


_LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "$": "s"})


def _load():
    with open(_DATA_PATH, encoding="utf-8") as fh:
        data = json.load(fh)
    return data.get("version", ""), data["entities"]


VERSION, ENTITIES = _load()


# ───────────────────────── parsing ─────────────────────────
def parse_source(raw):
    """Classify the optional sender field. Returns dict(kind, value, domain)."""
    raw = (raw or "").strip()
    if not raw:
        return {"kind": "none", "value": "", "domain": None}
    m = _EMAIL_RE.match(raw)
    if m:
        return {"kind": "email", "value": raw.lower(), "domain": m.group(1).lower()}
    if _PHONE_RE.match(raw):
        return {"kind": "phone", "value": re.sub(r"[^\d+]", "", raw), "domain": None}
    if re.match(r"^https?://", raw, re.I):
        host = (urlparse(raw).hostname or "").lower()
        return {"kind": "domain", "value": host, "domain": host}
    if "." in raw and " " not in raw and re.match(r"^[a-z0-9.-]+\.[a-z0-9-]+$", raw, re.I):
        return {"kind": "domain", "value": raw.lower(), "domain": raw.lower()}
    return {"kind": "sender_id", "value": raw, "domain": None}


def extract_hosts(text):
    """Return the distinct link hosts found in the message text, in order."""
    # Decode %xx first: "foodpanda.ph%3futm_source" and "%40concentrix.com" must not yield fake hosts.
    text = unquote(_clean(text))
    found = []
    for m in _URL_RE.finditer(text):
        host = m.group(1).lower().split("@")[-1].split(":")[0]
        # keep only valid host characters: "billease.ph)" and a line-wrapped "s3-ap-" are not hosts
        host = re.match(r"[a-z0-9.\-]*", host).group(0)
        if "." in host.strip("."):
            found.append(host)
    for m in _HOST_RE.finditer(text):
        found.append(m.group(1).lower())
    seen, out = set(), []
    for h in found:
        h = h.strip(".")
        if h and h not in seen:
            seen.add(h)
            out.append(h)
    return out


# ───────────────────────── matching ─────────────────────────
def _is_official(host, entity, link=True):
    """link=True also trusts the entity's link-only domains (e.g. outlook.com).
    Sender checks use link=False so a free-mail domain can never verify a sender."""
    doms = list(entity["domains"])
    if link:
        doms += entity.get("link_domains", [])
    return any(host == d or host.endswith("." + d) for d in doms)


def _official_entity(host, link=True):
    for e in ENTITIES:
        if _is_official(host, e, link):
            return e
    return None


def _tokens(host):
    parts = [p for p in re.split(r"[.\-_]", host) if p]
    joined = [parts[i] + parts[i + 1] for i in range(len(parts) - 1)]
    return set(parts) | set(joined)


def _lookalike_entity(host):
    """Entity a non-official host appears to imitate, or None."""
    toks = _tokens(host)
    flat = re.sub(r"[^a-z0-9]", "", host)
    flat_leet = flat.translate(_LEET)
    toks_leet = {t.translate(_LEET) for t in toks}
    flat_nodigit = re.sub(r"\d", "", flat)
    toks_nodigit = {re.sub(r"\d", "", t) for t in toks}
    for e in ENTITIES:
        if e["id"] == "gov":
            # only ".gov.ph" imitations, e.g. gov-ph.xyz, sss-gov.ph.top
            if "gov" in toks and "ph" in toks:
                return e
        terms = set(e.get("brand_terms", []))
        if terms & toks or terms & toks_leet or terms & toks_nodigit:
            return e
        for sub in e.get("brand_substrings", []):
            if len(sub) >= 5 and (sub in flat or sub in flat_leet or sub in flat_nodigit):
                return e
    return None


def _mentioned_entities(text):
    low = (text or "").lower()
    out = []
    for e in ENTITIES:
        terms = e.get("mention_terms") or e.get("brand_terms", [])
        for t in terms:
            if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z0-9])", low):
                out.append(e)
                break
    return out


def _sender_entity(src):
    if src["kind"] == "sender_id":
        norm = re.sub(r"[^a-z0-9]", "", src["value"].lower())
        for e in ENTITIES:
            if norm in {re.sub(r"[^a-z0-9]", "", s.lower()) for s in e.get("sender_ids", [])}:
                return e
    if src["kind"] == "phone":
        digits = re.sub(r"\D", "", src["value"])[-10:]
        for e in ENTITIES:
            if digits and digits in {re.sub(r"\D", "", n)[-10:] for n in e.get("sender_numbers", [])}:
                return e
    if src["domain"]:
        return _official_entity(src["domain"], link=False)
    return None


# ───────────────────────── indicator text ─────────────────────────
def _ind(code, severity, en, fil):
    return {"code": code, "severity": severity, "en": en, "fil": fil}


# ───────────────────────── main check ─────────────────────────
def check_source(text, source=None):
    """Run the verified-source check. Pure function: no I/O after import."""
    text = _clean(text)
    src = parse_source(_clean(source))
    hosts = extract_hosts(text)
    inds, flags = [], []
    result = {
        "version": VERSION,
        "source": src,
        "hosts": hosts,
        "entity": None,
        "status": "not_provided",
        "flags": flags,
        "indicators": inds,
        "caution_en": None,
        "caution_fil": None,
        "rule": "D",
    }

    # An organisation named only in passing (a payment channel such as "pay via GCash") is not a
    # claim. Only what the message opens with counts, unless the sender is a free e-mail account.
    zone = text if len(text) <= 400 else text[:250]
    mentioned = _mentioned_entities(text if src["domain"] in FREE_MAIL else zone)
    own_domain = _registrable(src["domain"]) if src["domain"] and src["domain"] not in FREE_MAIL else None
    sender_ent = _sender_entity(src) if src["kind"] != "none" else None
    host_info = []
    for h in hosts:
        off = _official_entity(h)
        host_info.append({
            "host": h,
            "official": off,
            "lookalike": None if off else _lookalike_entity(h),
            "shortener": h in SHORTENERS,
            "punycode": "xn--" in h,
        })

    # sender-side look-alike (e-mail/domain source that imitates a brand)
    sender_lookalike = None
    if src["domain"] and not sender_ent and src["domain"] not in FREE_MAIL:
        sender_lookalike = _lookalike_entity(src["domain"])

    spoof = [h for h in host_info if h["lookalike"]] or []
    punies = [h for h in host_info if h["punycode"] and not h["official"]]
    shorts = [h for h in host_info if h["shortener"]]
    unofficial = [h for h in host_info if not h["official"]]
    official_links = [h for h in host_info if h["official"]]
    social = [h for h in unofficial if _is_social(h["host"]) and not h["lookalike"]]
    # Links on the sender's own domain are that sender's own pages, not another brand's.
    own = [h for h in unofficial if own_domain and _registrable(h["host"]) == own_domain and not h["lookalike"]]
    non_social = [h for h in unofficial if h not in social and h not in own]

    # ── Rule A: impersonation / look-alike ──
    if spoof or sender_lookalike or punies:
        for h in spoof:
            flags.append("lookalike_link")
            inds.append(_ind(
                "lookalike_link", "high",
                f"The link \"{h['host']}\" imitates {h['lookalike']['name']} but is not its official domain.",
                f"Ang link na \"{h['host']}\" ay ginagaya ang {h['lookalike']['name']} pero hindi ito opisyal na domain.",
            ))
        if sender_lookalike:
            flags.append("lookalike_sender")
            inds.append(_ind(
                "lookalike_sender", "high",
                f"The sender domain \"{src['domain']}\" imitates {sender_lookalike['name']}.",
                f"Ang domain ng nagpadala na \"{src['domain']}\" ay ginagaya ang {sender_lookalike['name']}.",
            ))
        for h in punies:
            flags.append("punycode")
            inds.append(_ind(
                "punycode", "high",
                f"The link \"{h['host']}\" uses disguised (punycode) characters.",
                f"Ang link na \"{h['host']}\" ay gumagamit ng nakatagong (punycode) na karakter.",
            ))
        result["status"] = "spoofed"
        result["rule"] = "A"
        ent = (spoof[0]["lookalike"] if spoof else sender_lookalike)
        result["entity"] = ent["name"] if ent else None
        return result

    # ── Rule B: official source + only official links ──
    if sender_ent and not non_social:
        flags.append("official_sender")
        label = src["value"] if src["kind"] != "email" else src["domain"]
        inds.append(_ind(
            "official_sender", "info",
            f"The sender \"{label}\" matches the verified {sender_ent['name']} source list.",
            f"Ang nagpadala na \"{label}\" ay tugma sa listahan ng beripikadong {sender_ent['name']}.",
        ))
        if social:
            flags.append("social_links")
            inds.append(_ind(
                "social_links", "info",
                "The message also links to social media or chat pages (" + ", ".join(h["host"] for h in social[:3]) + "). These are contact channels; confirm they belong to the real organization.",
                "May link din ang mensahe sa social media o chat (" + ", ".join(h["host"] for h in social[:3]) + "). Ito ay mga contact channel; tiyaking sa tunay na organisasyon ang mga ito.",
            ))
        if official_links:
            flags.append("official_links")
            inds.append(_ind(
                "official_links", "info",
                "All links in the message belong to the official domain.",
                "Lahat ng link sa mensahe ay mula sa opisyal na domain.",
            ))
        asks = asks_for_sensitive(text)
        if asks:
            flags.append("sensitive_request")
            inds.append(_ind(
                "sensitive_request", "medium",
                "The message asks for an OTP, PIN, password, payment or a reply. A verified sender alone is not enough to clear it.",
                "Humihingi ang mensahe ng OTP, PIN, password, bayad o sagot. Hindi sapat ang beripikadong nagpadala para ituring itong ligtas.",
            ))
        # A typed sender is only a claim. The message must also read like that organisation's real
        # messages before the claim is allowed to lower the risk.
        matched, tscore = templateMatch.matches(sender_ent["id"], text)
        result["template_score"] = None if tscore is None else round(tscore, 2)
        result["template_match"] = bool(matched)
        if matched:
            flags.append("template_match")
        else:
            flags.append("template_unknown")
            inds.append(_ind(
                "template_unknown", "medium",
                f"The message does not read like known {sender_ent['name']} messages, so the sender name alone cannot make it safe.",
                f"Hindi tulad ng mga kilalang mensahe ng {sender_ent['name']} ang mensaheng ito, kaya hindi sapat ang pangalan ng nagpadala para ituring itong ligtas.",
            ))
        result.update({
            "status": "verified", "entity": sender_ent["name"], "rule": "B",
            "clears": (not asks) and matched,
            "caution_en": "Sender IDs can be spoofed. For anything involving money or personal details, open the official app or type the website yourself.",
            "caution_fil": "Maaaring pekein ang sender ID. Kung may kinalaman sa pera o personal na detalye, buksan ang opisyal na app o i-type mismo ang website.",
        })
        if src["kind"] == "email":
            result["caution_en"] = "E-mail addresses can be forged. Do not use links inside the e-mail for anything involving your account; open the service's official app or website yourself."
            result["caution_fil"] = "Maaaring pekein ang email address. Huwag gamitin ang mga link sa email para sa iyong account; buksan mismo ang opisyal na app o website ng serbisyo."
        return result

    # ── Rule B2: no sender, every link is on an official domain that cannot host
    #    other people's pages (so facebook.com / google.com never qualify) ──
    if src["kind"] == "none" and host_info and not unofficial and not shorts:
        ents = [h["official"] for h in host_info]
        if not any(e.get("hosts_user_content") for e in ents) and not asks_for_sensitive(text):
            rest = text or ""
            for h in sorted(hosts, key=len, reverse=True):
                rest = re.sub(r"(?:https?://)?(?:www\.)?" + re.escape(h) + r"\S*", " ", rest, flags=re.I)
            bare = len(re.sub(r"[^a-z0-9]", "", rest.lower())) <= 10
            flags.append("official_links")
            inds.append(_ind(
                "official_links", "info",
                "All links belong to an official domain.",
                "Lahat ng link ay mula sa opisyal na domain.",
            ))
            result.update({
                "status": "verified_link", "entity": ents[0]["name"], "rule": "B2",
                "clears": bare,
                "caution_en": "A link on an official domain is a good sign, but for anything involving money or personal details, open the official app or type the website yourself.",
                "caution_fil": "Magandang senyales ang link na mula sa opisyal na domain, pero kung may kinalaman sa pera o personal na detalye, buksan ang opisyal na app o i-type mismo ang website.",
            })
            return result

    # ── Rule C: brand claimed but origin does not match ──
    claimed = None
    for e in mentioned:
        if sender_ent and sender_ent["id"] == e["id"]:
            continue
        claimed = e
        break
    mismatch = False
    if claimed:
        # A sender verified as another real organisation (e.g. a bank quoting the BSP or SSS in a
        # fraud warning) is not a mismatch; unofficial links are still checked below.
        if src["kind"] != "none" and not sender_ent:
            mismatch = True
            flags.append("sender_mismatch")
            if src["domain"] in FREE_MAIL:
                flags.append("free_mail")
                inds.append(_ind(
                    "free_mail", "high",
                    f"The message mentions {claimed['name']} but was sent from a free e-mail address ({src['domain']}).",
                    f"Binabanggit ng mensahe ang {claimed['name']} pero galing ito sa libreng e-mail ({src['domain']}).",
                ))
            else:
                inds.append(_ind(
                    "sender_mismatch", "high",
                    f"The message mentions {claimed['name']} but the sender is not on its verified list.",
                    f"Binabanggit ng mensahe ang {claimed['name']} pero wala ang nagpadala sa beripikadong listahan nito.",
                ))
        if non_social:
            mismatch = True
            flags.append("unofficial_link")
            inds.append(_ind(
                "unofficial_link", "high",
                f"The message mentions {claimed['name']} but links to {non_social[0]['host']}, which is not an official domain.",
                f"Binabanggit ng mensahe ang {claimed['name']} pero ang link ay papunta sa {non_social[0]['host']}, na hindi opisyal na domain.",
            ))
    if shorts:
        flags.append("shortened_link")
        inds.append(_ind(
            "shortened_link", "medium",
            f"The link \"{shorts[0]['host']}\" is a URL shortener that hides the real destination.",
            f"Ang link na \"{shorts[0]['host']}\" ay URL shortener na nagtatago sa tunay na destinasyon.",
        ))
    if mismatch or shorts:
        result["status"] = "mismatch" if mismatch else "unverified"
        result["rule"] = "C"
        result["entity"] = claimed["name"] if claimed else None
        return result

    # ── Remaining: informational only ──
    if src["kind"] != "none":
        result["status"] = "unverified"
        flags.append("source_not_listed")
        label = src["value"]
        inds.append(_ind(
            "source_not_listed", "low",
            f"The sender \"{label}\" is not on the verified list. This alone is not a sign of a scam.",
            f"Ang nagpadala na \"{label}\" ay wala sa beripikadong listahan. Hindi ito nangangahulugang scam.",
        ))
    elif official_links and not unofficial:
        result["status"] = "unverified"
        flags.append("official_links")
        inds.append(_ind(
            "official_links", "info",
            "The links point to an official domain, but no sender was provided to confirm the origin.",
            "Ang mga link ay papunta sa opisyal na domain, pero walang ibinigay na nagpadala para kumpirmahin ang pinagmulan.",
        ))
        result["entity"] = official_links[0]["official"]["name"]
        # Rule E: the whole input is only a link on an official domain that can host other
        # people's pages (facebook.com, google.com ...). A bare link gives the model no wording to
        # judge, so a High model score is capped at Medium. It is never cleared to Low.
        rest = text or ""
        for h in sorted(hosts, key=len, reverse=True):
            rest = re.sub(r"(?:https?://)?(?:www\.)?" + re.escape(h) + r"\S*", " ", rest, flags=re.I)
        if len(re.sub(r"[^a-z0-9]", "", rest.lower())) <= 10 and not asks_for_sensitive(text):
            flags.append("bare_official_link")
            inds.append(_ind(
                "bare_official_link", "info",
                "The message is only a link, so there are no words to judge. A link on this platform can lead to anyone's page, so open it only if you trust where it came from.",
                "Link lang ang mensahe kaya walang mga salitang masusuri. Ang link sa platapormang ito ay maaaring papunta sa pahina ng kahit sino, kaya buksan lang ito kung pinagkakatiwalaan mo ang pinanggalingan.",
            ))
            result["rule"] = "E"
    return result


# ───────────────────────── tier adjustment ─────────────────────────
_ORDER = ["LOW", "MEDIUM", "HIGH"]


def adjust_tier(model_tier, check):
    """Return (final_tier, adjustment) from the model tier and the check."""
    rule = check["rule"]
    i = _ORDER.index(model_tier)
    if rule == "A":
        return "HIGH", ("none" if model_tier == "HIGH" else "raised")
    if rule == "B":
        # verified sender + message that reads like their real ones + no request for secrets or
        # payment -> LOW. If the wording matches but a request is present, cap at MEDIUM. If the
        # wording does not match, the sender name is just a claim and the model result stands.
        if check.get("clears"):
            j = 0
        elif check.get("template_match"):
            j = 1 if model_tier == "HIGH" else i
        else:
            j = i
        return _ORDER[j], ("none" if j == i else "lowered")
    if rule == "B2":
        j = 0 if check.get("clears") else (1 if model_tier == "HIGH" else i)
        return _ORDER[j], ("none" if j == i else "lowered")
    if rule == "C":
        j = min(i + 1, 2)
        return _ORDER[j], ("none" if j == i else "raised")
    if rule == "E":
        j = 1 if model_tier == "HIGH" else i
        return _ORDER[j], ("none" if j == i else "lowered")
    return model_tier, "none"