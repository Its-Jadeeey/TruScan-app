"""Run from C:\\TruScan\\BackEnd:  python add_sources.py
Merges the new entries into data/verified_sources.json (safe to run twice) and prints a summary."""
import json, io
PATH = "data/verified_sources.json"
d = json.load(open(PATH, encoding="utf-8"))
ents = d["entities"]; by = {e["id"]: e for e in ents}

def add(e, key, vals):
    for v in vals:
        if v.lower() not in [x.lower() for x in e.setdefault(key, [])]:
            e[key].append(v)

# attach to existing entities
add(by["smart"], "domains", ["tntph.com"])
add(by["rcbc"], "domains", ["rcbccredit.com"])
add(by["bdo"], "sender_ids", ["BDO Alert", "BDO Deals", "BDO OTP"])
add(by["gov"], "domains", ["pagcor.ph"]); add(by["gov"], "sender_ids", ["PAGCOR"])

def bank(i, name, dom, sid, bt=None, sub=None):
    return dict(id=i, name=name, category="bank", domains=dom, sender_ids=sid,
                brand_terms=bt or [i], brand_substrings=sub or [])
def job(i, name, dom, bt, sub, ids=None):
    e = dict(id=i, name=name, category="job board", domains=dom, sender_ids=ids or [name],
             brand_terms=bt, brand_substrings=sub, mention_terms=[n for n in bt],
             review=True, hosts_user_content=True)
    return e
new = [
    bank("dbp", "Development Bank of the Philippines", ["dbp.ph"], ["DBP"]),
    bank("eastwest", "EastWest Bank", ["eastwestbanker.com"], ["EastWest", "EastWest Bank"], ["eastwest", "eastwestbanker"]),
    bank("aub", "Asia United Bank", ["aub.com.ph"], ["AUB"]),
    bank("citibank", "Citibank", ["citigroup.com"], ["Citibank", "Citi"], ["citibank"]),
    bank("hsbc", "HSBC Philippines", ["hsbc.com.ph"], ["HSBC"], ["hsbc"], ["hsbc"]),
    bank("bankcom", "Bank of Commerce", ["bankcom.com.ph"], ["BankCom", "Bank of Commerce"], ["bankcom"], ["bankcom"]),
    job("foundit", "foundit", ["foundit.com.ph"], ["foundit"], []),
    job("glassdoor", "Glassdoor", ["glassdoor.com"], ["glassdoor"], ["glassdoor"]),
    job("freelancer", "Freelancer.com", ["freelancer.com"], [], []),
    job("fiverr", "Fiverr", ["fiverr.com"], ["fiverr"], ["fiverr"]),
    job("upwork", "Upwork", ["upwork.com"], ["upwork"], ["upwork"]),
    job("jobquest", "JobQuest", ["jobquest.ph"], ["jobquest"], []),
    job("bossjob", "Bossjob", ["bossjob.ph"], ["bossjob"], []),
    job("workabroad", "WorkAbroad.ph", ["workabroad.ph"], ["workabroad"], ["workabroad"]),
    job("onlinejobs", "OnlineJobs.ph", ["onlinejobs.ph"], ["onlinejobs"], ["onlinejobs"]),
    job("linkedin", "LinkedIn", ["linkedin.com"], ["linkedin"], ["linkedin"]),
    job("indeed", "Indeed", ["indeed.com"], [], []),
]
added = 0
for e in new:
    if e["id"] in by:
        for k in ("domains", "sender_ids"): add(by[e["id"]], k, e.get(k, []))
    else:
        ents.append(e); added += 1
for e in ents:   # drop empty optional lists the source check does not need
    if e.get("mention_terms") == []: e.pop("mention_terms")
d["entities"] = ents
with open(PATH, "w", encoding="utf-8", newline="\n") as f:
    json.dump(d, f, indent=2, ensure_ascii=False); f.write("\n")
print("entities now:", len(ents), "| new this run:", added)