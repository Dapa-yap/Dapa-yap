import json, os, sys, datetime as dt, urllib.request
from html import escape

USER = os.getenv("GH_USER", "octocat")
HEADLINE = os.getenv("HEADLINE", "Software developer")
YEAR = dt.datetime.now(dt.timezone.utc).year
Q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){name
contributionsCollection(from:$f,to:$t){contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
repositories(first:100,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){totalCount nodes{stargazerCount languages(first:10){edges{size node{name}}}}}}}}"""

def fetch():
    if "--demo" in sys.argv:
        start = dt.date(YEAR, 1, 1)
        days = [{"date": str(start + dt.timedelta(i)), "contributionCount": (i * 7) % 11 % 4} for i in range(360)]
        return {"name": "Nama Kamu", "contributionsCollection": {"contributionCalendar": {
            "totalContributions": sum(d["contributionCount"] for d in days), "weeks": [{"contributionDays": days}]}},
            "repositories": {"totalCount": 12, "nodes": [{"stargazerCount": 3, "languages": {"edges": [
            {"size": 60, "node": {"name": "TypeScript"}}, {"size": 30, "node": {"name": "Python"}}, {"size": 10, "node": {"name": "Go"}}]}}]}}
    body = {"query": Q, "variables": {"u": USER, "f": f"{YEAR}-01-01T00:00:00Z", "t": f"{YEAR}-12-31T23:59:59Z"}}
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + os.environ["GH_TOKEN"]})
    res = json.load(urllib.request.urlopen(req))
    if res.get("errors"):
        sys.exit(str(res["errors"]))
    return res["data"]["user"]

u = fetch()
cal = u["contributionsCollection"]["contributionCalendar"]
today = str(dt.datetime.now(dt.timezone.utc).date())
days = [d for w in cal["weeks"] for d in w["contributionDays"] if d["date"] <= today]
months, weekdays, best, run = [0] * 12, [0] * 7, 0, 0
for d in days:
    n, date = d["contributionCount"], dt.date.fromisoformat(d["date"])
    months[date.month - 1] += n
    weekdays[date.weekday()] += n
    run = run + 1 if n else 0
    best = max(best, run)
repos = u["repositories"]
stars = sum(r["stargazerCount"] for r in repos["nodes"])
langs = {}
for r in repos["nodes"]:
    for e in r["languages"]["edges"]:
        langs[e["node"]["name"]] = langs.get(e["node"]["name"], 0) + e["size"]
top = sorted(langs.items(), key=lambda x: -x[1])[:4]
M = "Jan Feb Mar Apr Mei Jun Jul Agu Sep Okt Nov Des".split()
D = "Senin Selasa Rabu Kamis Jumat Sabtu Minggu".split()
total = cal["totalContributions"]

def text(x, y, s, size, fill, weight=800):
    return f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}">{escape(str(s))}</text>'

def tile(i, x, y, w, h, color, inner):
    return f'<g class="t" style="animation-delay:{i*.25}s"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{color}"/>{inner}</g>'

ink, paper, blue, red, mint, sun = "#14213D", "#FFF8E7", "#2745D6", "#FF5A4E", "#8EE3C8", "#FFC43D"
name = (u["name"] or USER)[:22]
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 620" font-family="Trebuchet MS,Segoe UI,Arial,sans-serif">',
     '<style>.t{animation:in .7s cubic-bezier(.2,1.4,.4,1) both}@keyframes in{from{opacity:0;transform:translateY(24px)}}'
     '.s{animation:spin 18s linear infinite;transform-origin:735px 110px}@keyframes spin{to{transform:rotate(360deg)}}'
     '@media(prefers-reduced-motion:reduce){.t,.s{animation:none}}</style>',
     f'<rect width="840" height="620" rx="14" fill="{ink}"/>']
o.append(f'<g class="s">' + "".join(f'<rect x="725" y="35" width="20" height="150" rx="10" fill="{sun}" transform="rotate({a} 735 110)"/>' for a in (0, 45, 90, 135)) + "</g>")
o += [text(30, 80, name, 52, paper), text(30, 138, f"Wrapped {YEAR}", 52, paper), text(30, 172, HEADLINE[:60], 18, mint, 400)]

peak = max(months) or 1
bars = "".join(f'<rect x="{50+i*38}" y="{385-m/peak*65:.0f}" width="28" height="{m/peak*65+3:.0f}" fill="{paper}"/>' + text(52+i*38, 405, M[i], 12, paper, 400) for i, m in enumerate(months))
o.append(tile(1, 30, 200, 510, 220, blue, text(50, 232, "Total kontribusi", 18, paper) + text(50, 305, total, 72, paper) + bars))
o.append(tile(2, 555, 200, 255, 220, red, text(575, 232, "Streak terpanjang", 18, ink) + text(575, 345, best, 100, ink) + text(575, 390, "hari berturut-turut", 18, ink)))
bm = M[months.index(max(months))] if total else "-"
bd = D[weekdays.index(max(weekdays))] if total else "-"
for i, (x, c, label, val, sub) in enumerate([(30, mint, "Bulan terbaik", bm, f"{max(months)} kontribusi"),
        (295, sun, "Hari favorit", bd, f"{max(weekdays)} kontribusi"), (560, paper, "Bintang", stars, f'{repos["totalCount"]} repo publik')]):
    o.append(tile(3+i, x, 435, 250, 100, c, text(x+18, 460, label, 15, ink) + text(x+18, 500, val, 38, ink) + text(x+18, 522, sub, 13, ink, 400)))
size = sum(v for _, v in top) or 1
x, parts = 30, ""
for i, ((lang, v), c) in enumerate(zip(top, [mint, sun, red, paper])):
    w = v / size * 780
    parts += f'<rect x="{x:.1f}" y="555" width="{w:.1f}" height="18" fill="{c}"/>'
    parts += f'<circle cx="{38+i*195}" cy="595" r="6" fill="{c}"/>' + text(50+i*195, 600, f"{lang[:14]} {v/size:.0%}", 14, paper, 400)
    x += w
o.append(f'<g class="t" style="animation-delay:1.6s">{parts}</g></svg>')
open("wrapped.svg", "w").write("".join(o))
