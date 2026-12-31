import json, re, html, time, urllib.request
from datetime import datetime, timezone

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "global-finder (github.com/emmanuelkirui/global-finder)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def text(s): return re.sub(r"<[^>]+>", " ", html.unescape(s or ""))

SCAM = re.compile(r"(registration|processing|application|training) fee|western union|moneygram|send (us )?money|(contact|message|text|reach) (us )?(on|via) (telegram|whatsapp)|gift cards?|pay (a|the) deposit", re.I)
VISA = re.compile(r"visa sponsorship|sponsor(s|ing)? (your |a |work )?visas?|relocation (support|package|assistance)", re.I)
NOVISA = re.compile(r"(no|not|unable to|cannot|can't|don't|do not|without)\W+(\w+\W+){0,4}(visa|sponsor)", re.I)

def job(title, company, url, where, desc, date, source, remote):
    d = text(desc)
    if not (title and company and str(url).startswith("https://")) or SCAM.search(d):
        return None
    return dict(title=text(title), company=text(company), url=url, location=text(where) or "Not stated",
                date=str(date)[:10], source=source, remote=bool(remote),
                visa=bool(VISA.search(d)) and not NOVISA.search(d))

def remotive():
    for j in get("https://remotive.com/api/remote-jobs")["jobs"]:
        yield job(j["title"], j["company_name"], j["url"], j.get("candidate_required_location"), j.get("description"), j.get("publication_date"), "Remotive", True)

def jobicy():
    for j in get("https://jobicy.com/api/v2/remote-jobs?count=100")["jobs"]:
        yield job(j["jobTitle"], j["companyName"], j["url"], j.get("jobGeo"), j.get("jobDescription"), j.get("pubDate"), "Jobicy", True)

def arbeitnow():
    for page in range(1, 6):
        for j in get(f"https://www.arbeitnow.com/api/job-board-api?page={page}")["data"]:
            day = datetime.fromtimestamp(j["created_at"], timezone.utc).date()
            yield job(j["title"], j["company_name"], j["url"], j.get("location"), j.get("description"), day, "Arbeitnow", j.get("remote"))
        time.sleep(1)

jobs, seen = [], set()
for src in (remotive, jobicy, arbeitnow):
    try:
        for j in src():
            if j and (j["remote"] or j["visa"]):
                key = (j["title"].lower(), j["company"].lower())
                if key not in seen:
                    seen.add(key); jobs.append(j)
    except Exception as e:
        print(src.__name__, "failed:", e)

if not jobs:
    raise SystemExit("No jobs fetched; keeping the previous site")
jobs.sort(key=lambda j: j["date"], reverse=True)
json.dump({"updated": datetime.now(timezone.utc).isoformat(), "jobs": jobs}, open("jobs.json", "w"))
print(len(jobs), "jobs,", sum(j["visa"] for j in jobs), "mention visa or relocation")
