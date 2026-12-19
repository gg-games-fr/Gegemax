import datetime as dt, json, urllib.request, concurrent.futures
from pathlib import Path
now=dt.datetime.now(dt.timezone.utc)
def prices(competition):
    for market in competition.get("odds") or []:
        if not market:
            continue
        lines = market.get("moneyline") or {}
        result = {}
        for label, side in zip("1N2", ("home", "draw", "away")):
            quote = (lines.get(side) or {}).get("close") or {}
            try:
                price = int(quote.get("odds"))
            except (TypeError, ValueError):
                continue
            if abs(price) >= 100:
                result[label] = round(1 + (price/100 if price > 0 else -100/price), 2)
        if len(result) == 3:
            return result, (market.get("provider") or {}).get("name") or "ESPN"
    return {}, None


previous_data=json.loads(Path("odds.json").read_text()) if Path("odds.json").exists() else {}
results=previous_data.get("results",{})
def collect(item):
    slug, league, day=item
    url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={day:%Y%m%d}&limit=100"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Gegemax calendar"}),timeout=20) as r:
        data=json.load(r)
    rows=[]
    for e in data["events"]:
        c=e["competitions"][0]
        status=e["status"]["type"]
        if status.get("completed") and status.get("name")=="STATUS_FULL_TIME":
            try:
                scores={t["homeAway"]:int(t["score"]) for t in c["competitors"]}
                results[e["id"]]=dict(home=scores["home"],away=scores["away"],date=e["date"],league=league,source="ESPN")
            except (KeyError,ValueError,TypeError): pass
        if e["status"]["type"]["state"] != "pre" or e["date"] <= now.strftime("%Y-%m-%dT%H:%MZ"): continue
        teams={t["homeAway"]:t["team"] for t in c["competitors"]}
        h,a=teams["home"],teams["away"]
        odds, provider = prices(c)
        form = {t["homeAway"]: (t.get("form") or "") for t in c["competitors"]}
        rows.append(dict(id=e["id"],league=league,home=h["displayName"],away=a["displayName"],homeLogo=h.get("logo"),awayLogo=a.get("logo"),date=e["date"],odds=odds,provider=provider,form=form))
    return rows
jobs=[(slug,league,now+dt.timedelta(days=i)) for slug,league in [("fra.1","Ligue 1"),("uefa.champions","Ligue des champions"),("fra.coupe_de_france","Coupe de France")] for i in range(-14,45)]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    def safe(job):
        try: return collect(job)
        except Exception as exc:
            print(job, exc)
            return []
    rows=[r for group in pool.map(safe,jobs) for r in group]
matches=sorted({r["id"]:r for r in rows}.values(),key=lambda r:r["date"])
if not any(m["league"]=="Coupe de France" for m in matches) and Path("odds.json").exists():
    previous=json.loads(Path("odds.json").read_text()).get("matches",[])
    matches.extend(m for m in previous if m["league"]=="Coupe de France" and dt.datetime.fromisoformat(m["date"].replace("Z","+00:00"))>now)
    matches.sort(key=lambda m:dt.datetime.fromisoformat(m["date"].replace("Z","+00:00")))
if not matches: matches=[m for m in previous_data.get("matches",[]) if dt.datetime.fromisoformat(m["date"].replace("Z","+00:00"))>now]
history_path=Path("advice.json")
history=json.loads(history_path.read_text()) if history_path.exists() else (json.loads(Path("odds.json").read_text()).get("advice",{}) if Path("odds.json").exists() else {})
for m in matches:
    if m["id"] in history or not m["provider"]: continue
    f=m["form"]
    if not all(len(f.get(k,""))>=3 for k in ("home","away")): continue
    points=lambda x: sum(3 if c=="W" else 1 if c=="D" else 0 for c in x)/len(x)
    gap=points(f["home"])-points(f["away"])
    pick=min(m["odds"],key=m["odds"].get)
    if (pick=="1" and gap>=0.6) or (pick=="2" and gap<=-0.6):
        history[m["id"]]=dict(match=m["home"]+" – "+m["away"],league=m["league"],date=m["date"],pick=pick,odds=m["odds"][pick],provider=m["provider"],stake=500,at=now.isoformat(),reason="Favori du marché et meilleure forme récente")
for id,b in history.items():
    if "net" in b or dt.datetime.fromisoformat(b["date"].replace("Z","+00:00"))>now: continue
    if id in results:
        t=results[id]
        result="1" if t["home"]>t["away"] else "2" if t["away"]>t["home"] else "N"
        b["net"]=round(b["stake"]*(b["odds"]-1)) if result==b["pick"] else -b["stake"]
        continue
    slug={"Ligue 1":"fra.1","Ligue des champions":"uefa.champions","Coupe de France":"fra.coupe_de_france"}[b["league"]]
    try:
        with urllib.request.urlopen(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/summary?event={id}",timeout=15) as response: j=json.load(response)
        c=j["header"]["competitions"][0]
        if not c["status"]["type"].get("completed") or c["status"]["type"].get("name")!="STATUS_FULL_TIME": continue
        if b["league"]=="Coupe de France": continue # regulation score not verified
        t={x["homeAway"]:int(x["score"]) for x in c["competitors"]}
        result="1" if t["home"]>t["away"] else "2" if t["away"]>t["home"] else "N"
        b["net"]=round(b["stake"]*(b["odds"]-1)) if result==b["pick"] else -b["stake"]
    except Exception as exc: print(id,exc)
history_path.write_text(json.dumps(history,ensure_ascii=False,indent=2))
Path("odds.json").write_text(json.dumps(dict(updatedAt=now.isoformat(),calendarSource="ESPN",matches=matches,advice=history,results=results),ensure_ascii=False,indent=2),encoding="utf-8")
print(f"{len(matches)} fixtures collected; {sum(bool(m['odds']) for m in matches)} with prices")
