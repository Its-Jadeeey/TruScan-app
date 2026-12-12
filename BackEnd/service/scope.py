"""
scope.py: is this message inside what TruScan can judge?

TruScan gives a verdict only for the sixteen scam categories below. Anything else is reported as
"outside scope" so the app can say so honestly and invite a report, instead of guessing.

A message is IN scope when at least one of these is true:
  * it names a listed target (GCash, SSS, J&T Express, ...) or a listed theme cue (OTP, parcel, loan, ...),
  * the source check recognised the sender or a brand/link (verified, look-alike, mismatch, shortened link).
Everything is rule-based and editable in SCOPE_CATEGORIES.
"""
import re

SCOPE_CATEGORIES = {
    "financial": {
        "label": "Financial & eWallet Scam",
        "targets": ["GCash", "Maya", "Coins.ph", "GoTyme", "CIMB", "BDO", "BPI", "Metrobank", "UnionBank",
                    "LandBank", "PNB", "RCBC", "Security Bank", "EastWest", "DiskarTech"],
        "cues": r"\b(otp|one[- ]time (?:pin|password)|mpin|pin|password|e-?wallet|wallet|bank|banking|atm|debit|credit card|"
                r"cash[- ]?in|cash[- ]?out|account (?:will be|has been|is) (?:suspend|block|lock|deactivat|limit|clos|flag)\w*|"
                r"(?:suspend|block|lock|deactivat|freez)\w* account|transaction|transfer(?:red|ring)?|send money|balance|"
                r"online banking|verify your account|your account)\b",
    },
    "government": {
        "label": "Government Impersonation",
        "targets": ["SSS", "GSIS", "Pag-IBIG", "PhilHealth", "BIR", "PSA", "DSWD", "DOLE", "DMW", "LTO", "LTFRB",
                    "DFA", "NBI", "PNP", "COMELEC"],
        "cues": r"(\.gov\.ph|\b(ayuda|4ps|barangay|philsys|national id|tin\b|tax refund|passport|clearance|pension|"
                r"contribution|government|dswd|senior citizen|subsidy|benefit claim|mmda|traffic|violation|fines?|penalty|"
                r"no-?touch|no-?contact|apprehension|cash assistance|educational assistance|financial assistance|assistance (?:program|grant|fund)|"
                r"beneficiar\w+|national (?:financial|household|benefit|identification)|allowance|gov-\w+|phgov)\b)",
    },
    "delivery": {
        "label": "Courier & Delivery Scam",
        "targets": ["J&T", "JNT", "Ninja Van", "Flash Express", "LBC", "2GO", "DHL", "FedEx", "UPS", "SPX",
                    "GoGo Xpress", "Entrego", "Air21", "JRS", "GrabExpress", "Lalamove"],
        "cues": r"\b(parcel|package|courier|deliver(?:y|ed|ing)?|redeliver\w*|tracking|shipment|shipping fee|customs|"
                r"cash on delivery|cod|rider|waybill|failed delivery|pick-?up)\b",
    },
    "job": {
        "label": "Job & Employment Scam",
        "targets": ["JobStreet", "Indeed", "LinkedIn", "Kalibrr", "WorkAbroad", "Concentrix", "Teleperformance",
                    "TTEC", "Panasiatic", "TaskUs", "Foundever", "Alorica", "Accenture", "Optum", "Sutherland"],
        "cues": r"\b(hiring|job offer|work from home|wfh|part[- ]?time|daily income|per day|commission|recruit\w*|vacanc\w+|"
                r"applicants?|job application|interview|salary|employment|onboarding|online job|ofw|abroad|"
                r"like and subscribe|task)\b",
    },
    "lottery": {
        "label": "Lottery & Prize Scam",
        "targets": ["PCSO", "Lotto", "Ultra Lotto", "EZ2", "Swertres", "STL", "Keno", "Scratch-It"],
        "cues": r"\b(you (?:have )?won|nanalo|panalo|winner|raffle|prize|premyo|jackpot|lotto|lottery|claim your|lucky|"
                r"reward|free gift|giveaway|congratulations|raffle prize|claim (?:your )?prize|panalo|"
                r"gift today|jackpot notification)\b",
    },
    "gambling": {
        "label": "Gambling & Betting Scam",
        "targets": ["PAGCOR", "BingoPlus", "ArenaPlus", "1xBet", "Bet88", "Casino Plus", "Jili", "Sabong"],
        "cues": r"\b(casino|betting|\bbets?\b|slots?|jili|sabong|deposit bonus|free (?:spins?|credits?)|"
                r"win(?:s|ning|ner)?|pinata|play (?:&|and) win|deposit daily|cashback|jackpot\w*|maglaro|"
                r"register now|register at|bonus|lucks?|maswerte|withdraw\w*|guaranteed win)\b",
    },
    "shopping": {
        "label": "Online Shopping Scam",
        "targets": ["Shopee", "Lazada", "TikTok Shop", "Amazon", "ShopSM", "SM Markets", "Savemore", "Watsons",
                    "Landers", "Puregold", "Robinsons", "MetroMart", "Zalora", "Temu", "AliExpress", "Carousell",
                    "S&R", "Abenson", "SM Appliance"],
        "cues": r"\b(order|purchase|seller|buyer|refund|voucher|discount|flash sale|checkout|your cart|item|sold|"
                r"online shop(?:ping)?|marketplace|promo code)\b",
    },
    "investment": {
        "label": "Investment Scam",
        "targets": ["PSE", "COL Financial", "FirstMetroSec", "BDO Securities", "BPI Securities", "DragonFi", "Philstocks",
                    "GInvest", "Maya Funds", "ATRAM", "GoTrade", "eToro", "Binance", "PDAX"],
        "cues": r"\b(invest\w*|crypto\w*|bitcoin|usdt|forex|trading|profit|returns?|dividends?|paluwagan|double your|"
                r"passive income|stocks?|capital|roi|mining|condo\w*|real estate|property|studio units?|master-?planned|"
                r"lots? (?:for sale|in)|pre-?selling)\b",
    },
    "phishing": {
        "label": "Phishing Scam",
        "targets": [],
        "cues": r"\b(log ?in|sign ?in|verif\w*|re-?verif\w*|confirm your|update your|reset (?:your )?password|password reset|"
                r"secure|suspension|identity|kyc|re-?activate|validate|official\.link)\b",
        "url_cues": r"(job|registration|login|log-in|signin|verify|secure|account|update|claim|reward|wallet|bank|auth|confirm|reset|pay|gift|"
                    r"promo|bonus)",
    },
    "smishing": {
        "label": "Smishing SMS Scam",
        "targets": [],
        "cues": r"\b(click (?:the |this )?link|tap (?:the |this )?link|reply (?:yes|stop|y)|text [A-Z0-9]+ to|"
                r"send your|enter your|open (?:the )?link|visit (?:the )?link|link below|bit\.ly|tinyurl)\b",
    },
    "romance": {
        "label": "Romance & Dating Scam",
        "targets": ["Tinder", "Bumble", "Badoo", "OkCupid", "Facebook Dating", "Tantan", "Litmatch", "Grindr",
                    "FilipinoCupid", "Coffee Meets Bagel", "Hinge"],
        "cues": r"\b(my love|darling|sweetheart|soulmate|lonely|i love you|relationship|dating|miss you|babe|"
                r"gift package|inheritance|stuck at customs)\b",
    },
    "impersonation": {
        "label": "Personal Impersonation Scam",
        "targets": [],
        "cues": r"\b(new number|nagpalit.{0,20}number|this is (?:your )?(?:boss|manager|ceo|mom|dad|tita|tito|ate|kuya|sir|ma'?am)|"
                r"nasa hospital|emergency|paki-?send|pa-?load|pa-?gcash|pa-?send|nakakahiya|ako muna|i need (?:money|help)|"
                r"urgent (?:help|favor)|customer service|bank representative|police officer|company executive)\b",
    },
    "loan": {
        "label": "Online Loan Scam",
        "targets": ["Tala", "BillEase", "Home Credit", "GLoan", "Revi", "JuanHand", "Atome", "Salmon", "Tonik",
                    "Digido", "Skyro", "UnaCash", "Finbro", "Cashalo"],
        "cues": r"\b(loan|utang|lending|pautang|credit line|cash loan|interest|approved|repay\w*|due date|overdue|"
                r"collection|payment reminder|installment|pay later|easy credit|instant cash|outstanding balance|"
                r"blacklist\w*|settle your|sangla|need cash|apply (?:in|via|through) (?:our )?app|no guarantee|or-?cr)\b",
    },
    "travel": {
        "label": "Travel & Accommodation Scam",
        "targets": ["Agoda", "Booking.com", "Airbnb", "Expedia", "Traveloka", "Klook", "Cebu Pacific",
                    "Philippine Airlines", "AirAsia", "Hotels.com", "Trip.com", "Tripadvisor", "Marriott", "Hilton",
                    "Seda Hotels"],
        "cues": r"\b(hotel|booking|flight|airline|airfare|ticket|accommodation|resort|reservation|check-?in|tour package|"
                r"seat sale|promo fare|visa)\b",
    },
    "simswap": {
        "label": "SIM Swap & Account Takeover",
        "targets": ["Globe", "Smart", "DITO", "GOMO", "TNT", "TM", "Sun Cellular", "Cherry Prepaid"],
        "cues": r"\b(sim(?: card)?|sim swap|sim registration|number porting|account recovery|recover your account|"
                r"mobile number|load|unli|data promo|prepaid|postpaid|roaming)\b",
    },
    "charity": {
        "label": "Charity & Donation Scam",
        "targets": ["Red Cross", "UNICEF", "World Vision", "Save the Children", "Oxfam", "Caritas", "Gawad Kalinga",
                    "ABS-CBN Foundation", "Angat Buhay", "Habitat for Humanity", "PAWS", "Haribon"],
        "cues": r"\b(donat\w*|charity|fundrais\w*|relief fund|tulong|biktima|typhoon|bagyo|calamity|foundation|"
                r"scholarship|sponsor|patient|cancer)\b",
    },
}

# The types of content each category covers (what 'in scope' means). They define the scope; the model
# itself only separates scam from not scam and has no separate detector per subcategory.
SUBCATEGORIES = {'financial': ['Fake Bank Alerts', 'eWallet Account Suspension', 'OTP Theft', 'Unauthorized Transactions', 'Fake Payment Confirmation', 'Account Verification Fraud', 'Fake Money Transfer', 'Unauthorized Withdrawal', 'Fake Refund Notification', 'Financial Account Impersonation'],
    'government': ['Fake Government Assistance', 'Fake Benefit Claims', 'Tax Refund Scams', 'Fake Government Penalties', 'Identity Verification Fraud', 'Fraudulent Registration', 'Fake Government Announcements', 'Fake Pension Claims', 'Fake Government Websites', 'Government Employee Impersonation'],
    'delivery': ['Fake Parcel Notifications', 'Delivery Fee Scams', 'Parcel Redelivery Scams', 'Customs Fee Fraud', 'Fake Tracking Links', 'Package Interception', 'Fake Delivery Confirmation', 'Unclaimed Parcel Scams', 'Fake Courier Websites', 'Delivery Address Verification Fraud'],
    'job': ['Fake Job Offers', 'Advance Recruitment Fees', 'Task-Based Employment Scams', 'Fake Interview Invitations', 'Work-from-Home Scams', 'Fake Overseas Recruitment', 'Fake Employment Contracts', 'Fake Recruitment Agencies', 'Training Fee Scams', 'Employment Identity Theft'],
    'lottery': ['Fake Lottery Winnings', 'Fake Raffle Prizes', 'Advance Prize Fees', 'Fake Winner Notifications', 'Prize Redemption Scams', 'Unauthorized Lottery Claims', 'Fake Giveaway Announcements', 'Fake Jackpot Notifications', 'Prize Processing Fee Scams', 'Lottery Identity Impersonation'],
    'gambling': ['Fake Online Casino', 'Sports Betting Scam', 'Fake Betting Predictions', 'Guaranteed Gambling Profits', 'Fake Betting Account', 'Unauthorized Betting Platform', 'Fake Casino Rewards', 'Betting Deposit Scam', 'Fake Gambling Agent', 'Account Withdrawal Scam'],
    'shopping': ['Fake Online Stores', 'Fraudulent Payment Links', 'Fake Discounts', 'Counterfeit Product Offers', 'Fake Order Confirmation', 'Seller Impersonation', 'Refund Scams', 'Fake Product Giveaways', 'Non-Delivery Scams', 'Fake Shopping Websites'],
    'investment': ['Ponzi Schemes', 'Pyramid Schemes', 'Fake Investment Platforms', 'Guaranteed Investment Returns', 'Cryptocurrency Investment Fraud', 'Fake Trading Signals', 'Pump-and-Dump Schemes', 'Fake Stock Trading', 'Investment Withdrawal Scams', 'Fake Financial Advisors'],
    'phishing': ['Credential Harvesting', 'Fake Login Pages', 'URL Spoofing', 'Domain Impersonation', 'Malicious Redirects', 'Fake Account Verification', 'Fake Password Reset', 'Fake Payment Portals', 'Fake Reward Links', 'Malicious Website Links'],
    'smishing': ['SMS Phishing Links', 'Fraudulent Sender Impersonation', 'OTP Harvesting', 'Fake Account Warnings', 'Fraudulent Payment Requests', 'Malicious Shortened URLs', 'Fake Delivery Notifications', 'Fake Government SMS', 'Fake Financial Notifications', 'SMS-Based Credential Theft'],
    'romance': ['Romance Manipulation', 'Fake Dating Profiles', 'Romance Impersonation', 'Military Romance Scams', 'Emergency Money Requests', 'Romance Investment Scams'],
    'impersonation': ['Family Member Impersonation', 'Friend Impersonation', 'Employer Impersonation', 'Co-worker Impersonation', 'Teacher Impersonation', 'Police Officer Impersonation', 'Government Official Impersonation', 'Social Media Account Impersonation', 'Fake Emergency Requests', 'Identity Theft'],
    'loan': ['Fake Loan Approval', 'Advance Processing Fees', 'Fraudulent Lending Applications', 'Loan Harassment', 'Fake Debt Collection', 'Unauthorized Loan Offers', 'Loan Identity Theft', 'Fake Interest Rate Offers', 'Fake Loan Disbursement', 'Fraudulent Loan Websites'],
    'travel': ['Fake Hotel Reservations', 'Fraudulent Accommodation Listings', 'Fake Flight Booking', 'Travel Package Scams', 'Fake Booking Confirmation', 'Cancellation Refund Fraud', 'Fake Travel Agency', 'Fake Airline Promotions', 'Fake Vacation Rentals', 'Travel Payment Scams'],
    'simswap': ['SIM Swap Fraud', 'Unauthorized SIM Replacement', 'Fraudulent Number Porting', 'Account Recovery Manipulation', 'OTP Interception', 'Mobile Account Takeover', 'Fake SIM Registration', 'Unauthorized Account Recovery', 'Mobile Identity Theft', 'Telecom Account Impersonation'],
    'charity': ['Fake Charity Organizations', 'Fraudulent Disaster Relief', 'Fake Medical Fundraising', 'Fake Educational Fundraising', 'Charity Impersonation', 'Unauthorized Solicitation', 'Fake Crowdfunding', 'Personal Account Donation Fraud', 'Fake Animal Welfare Donations', 'Donation Processing Fee Scams']}

# Phishing and Smishing are channels (links / SMS) that cut across the topic categories.
CHANNEL_CATEGORIES = {"phishing", "smishing"}

# Categories with very few training examples: still in scope, but results carry a limited-coverage note.
LIMITED_COVERAGE = {"romance", "charity"}

# Short names are matched only in their exact capitals so "TM", "UPS", "HER", "BIR" do not fire on ordinary words.
_SHORT = 4


def _compile():
    out = {}
    for cid, c in SCOPE_CATEGORIES.items():
        tg_ci, tg_cs = [], []
        for t in c["targets"]:
            (tg_cs if len(t) < _SHORT or t.isupper() else tg_ci).append(re.escape(t))
        out[cid] = {
            "label": c["label"],
            "tci": re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(tg_ci) + r")(?![A-Za-z0-9])", re.I) if tg_ci else None,
            "tcs": re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(tg_cs) + r")(?![A-Za-z0-9])") if tg_cs else None,
            "cue": re.compile(c["cues"], re.I) if c.get("cues") else None,
            "url": re.compile(c["url_cues"], re.I) if c.get("url_cues") else None,
        }
    return out


_RX = _compile()
_LEET = str.maketrans({"0": "o", "@": "a", "$": "s", "3": "e", "1": "i", "!": "i", "4": "a", "5": "s"})
_URL_ONLY = re.compile(r"^\s*(?:https?://|www\.)?\S+\s*$", re.I)

CATEGORY_LABELS = {cid: c["label"] for cid, c in SCOPE_CATEGORIES.items()}


def supported():
    """Category list for the app: id, label, channel flag and example subcategories."""
    return [{"id": cid, "label": c["label"], "channel": cid in CHANNEL_CATEGORIES,
             "examples": SUBCATEGORIES[cid][:3]} for cid, c in SCOPE_CATEGORIES.items()]


def detect(text, sender=None, check=None):
    """Return {in_scope, categories:[ids], matched:[short evidence]}.

    `check` is the source-check result: a recognised sender, brand, look-alike or shortened
    link also puts the message in scope.
    """
    text = text or ""
    # also read look-alike spellings such as "pan@lunin", "w1n", "b0ss"
    text = text + "\n" + text.translate(_LEET)
    hay = text + " " + (sender or "")
    cats, matched = [], []

    def hit(cid, why):
        if cid not in cats:
            cats.append(cid)
        if why and why not in matched and len(matched) < 6:
            matched.append(why)

    for cid, r in _RX.items():
        for rx in (r["tci"], r["tcs"]):
            if rx:
                m = rx.search(hay)
                if m:
                    hit(cid, m.group(0))
        if r["cue"]:
            m = r["cue"].search(text)
            if m:
                hit(cid, m.group(0).lower())
        if r["url"] and _URL_ONLY.match(text.split("\n")[0]) and r["url"].search(text):
            hit(cid, "link wording")

    if check:
        st = check.get("status")
        flags = set(check.get("flags") or [])
        if st in ("verified", "verified_link", "spoofed", "mismatch") or check.get("entity"):
            hit("phishing" if st in ("spoofed", "mismatch") else "financial", check.get("entity"))
            if not cats:
                cats.append("phishing")
        if "shortened_link" in flags or "lookalike_link" in flags:
            hit("phishing", "link")
    topic = [c for c in cats if c not in CHANNEL_CATEGORIES] or cats
    limited = bool(topic) and all(c in LIMITED_COVERAGE for c in topic)
    return {"in_scope": bool(cats), "categories": cats, "matched": matched, "limited": limited}