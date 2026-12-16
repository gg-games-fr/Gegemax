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


def collect(item):
    slug, league, day=item
    url=f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={day:%Y%m%d}&limit=100"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Gegemax calendar"}),timeout=20) as r:
        data=json.load(r)
    rows=[]
    for e in data["events"]:
        c=e["competitions"][0]
        if e["status"]["type"]["state"] != "pre" or e["date"] <= now.strftime("%Y-%m-%dT%H:%MZ"): continue
        teams={t["homeAway"]:t["team"] for t in c["competitors"]}
        h,a=teams["home"],teams["away"]
        odds, provider = prices(c)
        form = {t["homeAway"]: (t.get("form") or "") for t in c["competitors"]}
        rows.append(dict(id=e["id"],league=league,home=h["displayName"],away=a["displayName"],homeLogo=h.get("logo"),awayLogo=a.get("logo"),date=e["date"],odds=odds,provider=provider,form=form))
    return rows
jobs=[(slug,league,now+dt.timedelta(days=i)) for slug,league in [("fra.1","Ligue 1"),("uefa.champions","Ligue des champions")] for i in range(45)]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    rows=[r for group in pool.map(collect,jobs) for r in group]
matches=sorted({r["id"]:r for r in rows}.values(),key=lambda r:r["date"])
if not matches: raise RuntimeError("No fixtures returned; keeping previous data")
Path("odds.json").write_text(json.dumps(dict(updatedAt=now.isoformat(),calendarSource="ESPN",matches=matches),ensure_ascii=False,indent=2),encoding="utf-8")
print(f"{len(matches)} fixtures collected; {sum(bool(m['odds']) for m in matches)} with prices")
