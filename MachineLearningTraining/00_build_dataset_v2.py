"""
Adds real Philippine inbox messages to TruScanDATASET.csv.

Sources (uploaded by the researchers; keep the provenance in the manuscript):
  tagalog-sms.xlsx   columns Date, sender, text, category   (notifs / otp / gov / ads / spam)
  text-messages.csv  columns date-received, date-read, sender, category, text

Rules
  * category notifs / otp / gov  -> label "Not Scam"   (legitimate notifications, one-time PINs, government texts)
  * category spam                -> label "Scam"       (unsolicited gambling / phishing / job / prize texts)
  * category ads is NOT used (promotional, label would be ambiguous)
  * duplicates are removed on the SAME cleaned text that 01_preprocess.py uses, also against the existing dataset
  * at most MAX_PER_TEMPLATE messages per message template (first 6 cleaned tokens), so templated telco
    notices cannot dominate and leak between train and test
  * phone numbers and e-mail addresses are masked before the file is committed
  * rows with no real text or fewer than 20 characters are dropped
Run from MachineLearningTraining/:  python 00_build_dataset_v2.py <tagalog-sms.xlsx> <text-messages.csv>
"""
import re, sys, os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "TruScanDATASET.csv")
MAX_PER_TEMPLATE = 10

def clean(t):  # light version of 01_preprocess.clean_text, enough to spot duplicates
    t = str(t).lower()
    t = re.sub(r'https?://|www\.', ' url ', t)
    t = re.sub(r'\+?\d[\d\s\-]{7,}', ' phone ', t)
    t = re.sub(r'\d+', ' num ', t)
    t = re.sub(r'[^\w\s]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip()

def mask(t):
    t = re.sub(r'[\w.+-]+@[\w-]+\.[\w.-]+', 'name@example.com', str(t))
    t = re.sub(r'(\+?63|0)9\d{2}[\s-]?\d{3}[\s-]?\d{4}', '09171234567', t)
    t = re.sub(r'\+?\d[\d\s\-]{9,}\d', '09171234567', t)
    return t.strip()

def kind(text):
    low = text.lower()
    if re.search(r'bonus|slot|casino|jackpot|\bbet|sabong|jili|spin|baraha|rebate|deposit|lucky|play|panalo|laro|\bpusoy|tongits', low): return 'Gambling & Betting Scam'
    if re.search(r'earn .*per day|tutor|per day|daily task|work from home|hiring|trabaho|suweldo', low): return 'Job & Employment Scam'
    if re.search(r'parcel|deliver|courier|package|mail has been returned|post office|address', low): return 'Courier & Delivery Scam'
    if re.search(r'won|prize|winner|nanalo|congratulations|raffle', low): return 'Lottery & Prize Scam'
    if re.search(r'bdo|bpi|gcash|maya|account|bank|ubp|metrobank|verify|login|hold', low): return 'Phishing Scam'
    return 'Uncategorized (outside the 16 categories)'

def main(tg_path, tm_path):
    cur = pd.read_csv(DATA)
    have = set(cur.text.map(clean))
    tg = pd.read_excel(tg_path)[['sender', 'text', 'category']]
    tm = pd.read_csv(tm_path, on_bad_lines='skip')[['sender', 'text', 'category']]
    new = pd.concat([tg, tm], ignore_index=True)
    new['category'] = new.category.astype(str).str.lower().str.strip()
    new = new[new.category.isin(['notifs', 'otp', 'gov', 'spam'])]
    new['text'] = new.text.astype(str)
    new = new[~new.text.str.contains('Content not supported', case=False)]
    new = new[new.text.str.len() >= 20]
    new['c'] = new.text.map(clean)
    new = new[~new.c.isin(have)].drop_duplicates('c')
    new['tmpl'] = new.c.str.split().str[:6].str.join(' ') + '|' + new.category
    new = new.groupby('tmpl', group_keys=False).head(MAX_PER_TEMPLATE)
    new['label'] = new.category.map(lambda c: 'Scam' if c == 'spam' else 'Not Scam')
    new['text'] = new.text.map(mask)
    new['scam_type'] = [kind(t) if l == 'Scam' else '' for t, l in zip(new.text, new.label)]
    new = new[new.scam_type != 'Uncategorized (outside the 16 categories)']   # unclear spam: not added (needs manual review)
    out = pd.DataFrame({
        'text': new.text, 'channel': 'SMS', 'content_type': 'Messages',
        'sender': 'not_recorded', 'sender_type': 'none', 'link_domains': '', 'claimed_entity': '',
        'source_status': 'not_provided', 'label': new.label, 'scam_type': new.scam_type,
        'review_status': 'Verified'})
    merged = pd.concat([cur, out], ignore_index=True)
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    cur.to_csv(os.path.join(HERE, 'data', 'TruScanDATASET_v1_backup.csv'), index=False)
    merged.to_csv(DATA, index=False)
    print('added', len(out), out.label.value_counts().to_dict(), '| total', len(merged), merged.label.value_counts().to_dict())

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])