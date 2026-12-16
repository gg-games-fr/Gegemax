import datetime as dt, json, urllib.request, concurrent.futures
from pathlib import Path
now=dt.datetime.now(dt.timezone.utc)
def collect(item):
    slug, league, day=item
    url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={day:%Y%m%d}&limit=100"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Gegemax calendar"}),timeout=20) as r:
        data=json.load(r)
    rows=[]
    for e in data["events"]:
        c=e["competitions"][0]
        if e.get("status",{}).get("type",{}).get("completed"): continue
        teams={t["homeAway"]:t["team"] for t in c["competitors"]}
        h,a=teams["home"],teams["away"]
        rows.append(dict(id=e["id"],league=league,home=h["displayName"],away=a["displayName"],homeLogo=h.get("logo"),awayLogo=a.get("logo"),date=e["date"],odds={}))
    return rows
jobs=[(slug,league,now+dt.timedelta(days=i)) for slug,league in [("fra.1","Ligue 1"),("uefa.champions","Ligue des champions")] for i in range(45)]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    rows=[r for group in pool.map(collect,jobs) for r in group]
matches=sorted({r["id"]:r for r in rows}.values(),key=lambda r:r["date"])
if not matches: raise RuntimeError("No fixtures returned; keeping previous data")
Path("odds.json").write_text(json.dumps(dict(updatedAt=now.isoformat(),calendarSource="ESPN",matches=matches),ensure_ascii=False,indent=2),encoding="utf-8")
print(f"{len(matches)} fixtures collected; no odds collected")
