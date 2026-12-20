"""Builds every README panel as a themed sci-fi SVG, then writes README.md.
Data: profile.yml, projects.yml, hackathons.yml + GitHub API + LeetCode.
If an API call fails, the previous SVG for that panel is kept."""
import json, os, re, urllib.request
from datetime import datetime, timezone, timedelta
from xml.sax.saxutils import escape
import yaml

MOCK = os.environ.get("MOCK") == "1"
USER = os.environ.get("USER_NAME", "vshriwas051-code")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = "assets"
os.makedirs(OUT, exist_ok=True)

FONT = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
PANEL, GRID, LINE, MID, TEXT, BRIGHT = "#0a0e13", "#161b22", "#30363d", "#6e7681", "#8b949e", "#e6edf3"
W = 1200

# ---------- helpers ----------
def e(s): return escape(str(s))

def cut(s, n):
    s = str(s or "")
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"

def wrap(s, n, maxl):
    words, lines, cur = str(s or "").split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= n: cur = (cur + " " + w).strip()
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    if len(lines) > maxl: lines = lines[:maxl]; lines[-1] = cut(lines[-1] + " …", n)
    return lines

CSS = f"""
text {{ font-family: {FONT}; }}
.lbl {{ fill:{MID}; font-size:13px; letter-spacing:2px; }}
.txt {{ fill:{TEXT}; font-size:16px; }}
.hi {{ fill:{BRIGHT}; }}
.blink {{ animation: blink 1.1s steps(1) infinite; }}
.fade {{ opacity:0; animation: fade .6s ease-out forwards; }}
.grow {{ transform-box: fill-box; transform-origin: left; animation: grow 1.4s cubic-bezier(.2,.8,.2,1) forwards; transform: scaleX(0); }}
.scan {{ animation: scan 6s linear infinite; }}
@keyframes blink {{ 50% {{ opacity:0 }} }}
@keyframes fade {{ from {{ opacity:0; transform:translateY(6px) }} to {{ opacity:1; transform:none }} }}
@keyframes grow {{ to {{ transform: scaleX(1) }} }}
@keyframes scan {{ from {{ transform:translateY(-140px) }} to {{ transform:translateY(900px) }} }}
"""

def frame(w, h, code, title, body, extra_css="", status="LIVE"):
    c = 16
    shape = f"M{c} 0H{w-c}L{w} {c}V{h-c}L{w-c} {h}H{c}L0 {h-c}V{c}Z"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<defs>
<pattern id="g" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{GRID}"/></pattern>
<linearGradient id="sg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{BRIGHT}" stop-opacity="0"/><stop offset="1" stop-color="{BRIGHT}" stop-opacity=".06"/></linearGradient>
<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="{MID}"/><stop offset="1" stop-color="{BRIGHT}"/></linearGradient>
<clipPath id="cp"><path d="{shape}"/></clipPath>
<filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<style>{CSS}{extra_css}</style>
<g clip-path="url(#cp)"><rect width="{w}" height="{h}" fill="{PANEL}"/><rect width="{w}" height="{h}" fill="url(#g)"/><rect class="scan" width="{w}" height="140" fill="url(#sg)"/></g>
<path d="{shape}" fill="none" stroke="{LINE}" stroke-width="1.5"/>
<g stroke="{BRIGHT}" stroke-width="2" fill="none" filter="url(#glow)"><path d="M6 30V6H30"/><path d="M{w-30} 6H{w-6}V30"/><path d="M6 {h-30}V{h-6}H30"/><path d="M{w-6} {h-30}V{h-6}H{w-30}"/></g>
<text x="34" y="32" class="lbl" style="font-size:12px">{e(code)} <tspan class="hi">//</tspan> {e(title)}</text>
<circle cx="{w - 46 - len(status)*9.2:.0f}" cy="28" r="4" fill="{BRIGHT}" class="blink" filter="url(#glow)"/><text x="{w-34}" y="32" text-anchor="end" class="lbl" style="font-size:12px">{e(status)}</text>
<line x1="34" y1="46" x2="{w-34}" y2="46" stroke="{GRID}"/>
{body}
</svg>'''

def save(name, svg): open(f"{OUT}/{name}", "w").write(svg)

# ---------- data ----------
def api(url, data=None, headers=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "hud-readme"}
    if TOKEN and "api.github.com" in url: h["Authorization"] = f"Bearer {TOKEN}"
    h.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None, headers=h)
    with urllib.request.urlopen(req, timeout=30) as r: return json.load(r)

def load(p, default):
    try: return yaml.safe_load(open(p)) or default
    except FileNotFoundError: return default

profile = load("profile.yml", {})
projects = load("projects.yml", [])
hacks = load("hackathons.yml", [])

def mock():
    today = datetime.now(timezone.utc).date()
    import random; random.seed(4)
    days = [{"date": str(today - timedelta(days=i)), "contributionCount": random.choice([0,0,1,2,3,5,8])} for i in range(364, -1, -1)]
    repos = [{"name": n, "fork": False, "description": d, "language": l, "pushed_at": f"2026-12-{dd}T10:00:00Z", "stargazers_count": s}
             for n, d, l, dd, s in [("sinukatneoulsy", "Terminal-based hospital management system", "Python", "03", 0),
                                     ("personal-expense-tracker", "DBMS project: personal expense tracker", "Java", "02", 0),
                                     ("snpsu-exam-fee-portal", None, "TypeScript", "01", 1),
                                     ("career-recommender", "AI career recommendation system: student profile to top-3 roles", "Python", "01", 0),
                                     ("memguard", "Zero-trust memory security for AI agents", "TypeScript", "01", 2)]]
    langs = {"Python": 52000, "TypeScript": 31000, "JavaScript": 9000, "Java": 6000, "HTML": 3000, "CSS": 1500}
    events = [{"type": "PushEvent", "repo": {"name": f"{USER}/sinukatneoulsy"}, "payload": {"size": 3}, "created_at": "2026-12-20T09:00:00Z"},
              {"type": "CreateEvent", "repo": {"name": f"{USER}/personal-expense-tracker"}, "payload": {"ref_type": "repository"}, "created_at": "2026-12-19T09:00:00Z"},
              {"type": "PullRequestEvent", "repo": {"name": "someone/project"}, "payload": {"action": "opened"}, "created_at": "2026-12-18T09:00:00Z"},
              {"type": "WatchEvent", "repo": {"name": "anthropics/claude-code"}, "payload": {}, "created_at": "2026-12-17T09:00:00Z"}]
    return {"user": {"public_repos": 14, "followers": 0}, "repos": repos, "days": days, "langs": langs, "events": events,
            "leet": {"All": 87, "Easy": 52, "Medium": 31, "Hard": 4}, "leet_total": {"Easy": 880, "Medium": 1840, "Hard": 830}}

def fetch():
    d = {}
    try: d["user"] = api(f"https://api.github.com/users/{USER}")
    except Exception as x: print("user failed", x)
    try:
        d["repos"] = api(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
        langs = {}
        for r in d["repos"]:
            if r["fork"]: continue
            try:
                for k, v in api(f"https://api.github.com/repos/{USER}/{r['name']}/languages").items(): langs[k] = langs.get(k, 0) + v
            except Exception: pass
        d["langs"] = langs
    except Exception as x: print("repos failed", x)
    try:
        q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}", "variables": {"u": USER}}
        res = api("https://api.github.com/graphql", q)
        weeks = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        d["days"] = [day for wk in weeks for day in wk["contributionDays"]]
    except Exception as x: print("calendar failed", x)
    try: d["events"] = api(f"https://api.github.com/users/{USER}/events/public?per_page=40")
    except Exception as x: print("events failed", x)
    lc = profile.get("leetcode")
    if lc:
        try:
            q = {"query": "query($u:String!){allQuestionsCount{difficulty count} matchedUser(username:$u){submitStats{acSubmissionNum{difficulty count}}}}", "variables": {"u": lc}}
            res = api("https://leetcode.com/graphql", q, {"Content-Type": "application/json", "Referer": "https://leetcode.com", "User-Agent": "Mozilla/5.0"})
            d["leet"] = {x["difficulty"]: x["count"] for x in res["data"]["matchedUser"]["submitStats"]["acSubmissionNum"]}
            d["leet_total"] = {x["difficulty"]: x["count"] for x in res["data"]["allQuestionsCount"]}
        except Exception as x: print("leetcode failed", x)
    return d

D = mock() if MOCK else fetch()

def streaks(days):
    counts = [x["contributionCount"] for x in days]
    today = str(datetime.now(timezone.utc).date())
    i = len(counts) - 1
    if days and days[-1]["date"] == today and counts[-1] == 0: i -= 1
    cur = 0
    while i >= 0 and counts[i] > 0: cur += 1; i -= 1
    best = run = 0
    for c in counts:
        run = run + 1 if c > 0 else 0; best = max(best, run)
    return sum(counts), cur, best

def ago(iso):
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    s = (datetime.now(timezone.utc) - dt).total_seconds()
    for unit, sec in (("d", 86400), ("h", 3600), ("m", 60)):
        if s >= sec: return f"{int(s // sec)}{unit} ago"
    return "now"

podium_hacks = [h for h in hacks if h.get("podium")]
first_places = [h for h in hacks if "1st" in str(h.get("result", "")).lower() or "first" in str(h.get("result", "")).lower()]

# ---------- panels ----------
def header():
    latest = podium_hacks[0] if podium_hacks else None
    rows = [("ROLE", profile.get("role", "")), ("NOW", profile.get("now_short", profile.get("now", ""))),
            ("STATUS", profile.get("status", "")),
            ("LATEST", f"{latest['result']} // {latest['event'].split(' · ')[0]}" if latest else "-")]
    readouts = "".join(f'''<g class="fade" style="animation-delay:{1.6 + i*.25:.2f}s"><text x="70" y="{204 + i*27}" class="lbl" style="font-size:14px">{k}</text>
<text x="160" y="{204 + i*27}" fill="{LINE}" font-size="14">..............</text><text x="290" y="{204 + i*27}" class="hi" font-size="16">{e(cut(v, 40))}</text></g>''' for i, (k, v) in enumerate(rows))
    blips = [(1058, 128), (962, 214), (1070, 222), (950, 120), (1030, 95)][: max(1, len(podium_hacks))]
    blip_svg = "".join(f'<circle cx="{x}" cy="{y}" r="3.5"/><circle class="ping" cx="{x}" cy="{y}" r="3.5" fill="none" stroke="{BRIGHT}" style="animation-delay:{i*1.1:.1f}s"/>' for i, (x, y) in enumerate(blips))
    ticks = "".join(f'<line x1="1010" y1="62" x2="1010" y2="{70 if i%3 else 75}" transform="rotate({i*10} 1010 175)"/>' for i in range(36))
    bars = "".join(f'<rect x="{70 + i*9}" y="298" width="5" height="18" class="eq" style="animation-delay:{(i*.13)%1.1:.2f}s"/>' for i in range(30))
    body = f'''
<clipPath id="type"><rect x="60" y="60" height="80" width="0"><animate attributeName="width" from="0" to="700" dur="1.4s" begin=".2s" fill="freeze"/></rect></clipPath>
<g clip-path="url(#type)"><text x="66" y="118" class="hi" font-size="54" font-weight="700" letter-spacing="10" filter="url(#glow)">{e(profile.get("name","").upper())}</text></g>
<text x="70" y="156" fill="{TEXT}" font-size="15" letter-spacing="4">{e(profile.get("subtitle",""))}<tspan class="blink hi"> _</tspan></text>
<line x1="70" y1="174" x2="660" y2="174" stroke="{LINE}" stroke-dasharray="2 6"/>
{readouts}
<circle cx="1010" cy="175" r="110" fill="none" stroke="{LINE}"/><circle cx="1010" cy="175" r="74" fill="none" stroke="{GRID}"/><circle cx="1010" cy="175" r="38" fill="none" stroke="{GRID}"/>
<path d="M900 175H1120M1010 65V285" stroke="{GRID}"/><g stroke="{LINE}">{ticks}</g>
<path class="rot" d="M1010 175L1010 65A110 110 0 0 1 1105 120Z" fill="url(#sweep)"/>
<g fill="{BRIGHT}" filter="url(#glow)">{blip_svg}</g><circle cx="1010" cy="175" r="3" fill="{BRIGHT}"/>
{bars}
<text x="1010" y="318" text-anchor="middle" class="lbl" style="font-size:12px">{len(hacks)} HACKATHONS  ·  {len(podium_hacks)} PODIUMS</text>'''
    css = f""".rot {{ transform-origin:1010px 175px; animation: spin 4s linear infinite; }} @keyframes spin {{ to {{ transform:rotate(360deg) }} }}
.ping {{ transform-box: fill-box; transform-origin:center; animation: ping 2.4s ease-out infinite; }} @keyframes ping {{ 0% {{opacity:.9; transform:scale(.6)}} 100% {{opacity:0; transform:scale(2.6)}} }}
.eq {{ fill:{LINE}; transform-box: fill-box; transform-origin: bottom; animation: eq 1.1s ease-in-out infinite alternate; }} @keyframes eq {{ from {{transform:scaleY(.15)}} to {{transform:scaleY(1)}} }}"""
    svg = frame(W, 340, "SYS://PROFILE/" + USER.upper(), "NODE BLR-IN", body, css, "LINK ACTIVE")
    svg = svg.replace("</defs>", f'<linearGradient id="sweep" x1="0" x2="1"><stop offset="0" stop-color="{BRIGHT}" stop-opacity="0"/><stop offset="1" stop-color="{BRIGHT}" stop-opacity=".35"/></linearGradient></defs>')
    save("hud-header.svg", svg)

def section(num, title, total):
    cw = len(title) * 19.4
    tw = int(80 + cw + 40)
    ticks = "".join(f'<line x1="{x}" y1="29" x2="{x}" y2="37"/>' for x in range(tw + 40, 1196, 80))
    save(f"sec-{num:02d}.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="64" viewBox="0 0 1200 64">
<defs><filter id="glow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="p" x1="0" x2="1"><stop offset="0" stop-color="{BRIGHT}" stop-opacity="0"/><stop offset=".5" stop-color="{BRIGHT}" stop-opacity=".9"/><stop offset="1" stop-color="{BRIGHT}" stop-opacity="0"/></linearGradient></defs>
<style>text {{ font-family:{FONT}; }} .p {{ animation: run 3.2s cubic-bezier(.6,0,.4,1) infinite; }} .b {{ animation: blink 1.1s steps(1) infinite; }}
@keyframes run {{ from {{ transform:translateX({tw-140}px) }} to {{ transform:translateX(1200px) }} }} @keyframes blink {{ 50% {{ opacity:0 }} }}</style>
<path d="M2 14V2H14M2 50V62H14" fill="none" stroke="{BRIGHT}" stroke-width="2" filter="url(#glow)"/>
<text x="22" y="40" fill="{MID}" font-size="16" letter-spacing="2">[{num:02d}]</text>
<text x="80" y="40" fill="{BRIGHT}" font-size="22" font-weight="700" letter-spacing="6" filter="url(#glow)">{e(title)}</text>
<rect class="b" x="{80 + cw + 6:.0f}" y="24" width="10" height="18" fill="{BRIGHT}"/>
<line x1="{tw}" y1="33" x2="1196" y2="33" stroke="{LINE}"/><g stroke="{LINE}">{ticks}</g>
<rect class="p" x="0" y="31.5" width="140" height="3" fill="url(#p)"/>
<text x="1196" y="56" text-anchor="end" fill="{MID}" font-size="10" letter-spacing="2">SECTION {num:02d}/{total:02d}</text></svg>''')

def link_button(key, label):
    w, h, c = 290, 56, 10
    shape = f"M{c} 0H{w}V{h-c}L{w-c} {h}H0V{c}Z"
    save(f"link-{key}.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<style>text {{ font-family:{FONT}; }} .s {{ animation: s 2.4s ease-in-out infinite; }} @keyframes s {{ 50% {{ stroke-opacity:.35 }} }}</style>
<path d="{shape}" fill="{PANEL}" stroke="{LINE}" stroke-width="1.5"/><path class="s" d="M{c} 0H{w}V{h-c}" fill="none" stroke="{BRIGHT}" stroke-width="1.5"/>
<text x="22" y="35" fill="{MID}" font-size="15">[</text><text x="40" y="35" fill="{BRIGHT}" font-size="15" letter-spacing="4">{e(label)}</text>
<text x="{w-40}" y="35" fill="{MID}" font-size="15">] ↗</text></svg>''')

def project_card(i, p):
    w, h = 590, 360
    repo = next((r for r in D.get("repos", []) if r["name"] == p.get("repo")), {})
    meta = " · ".join(x for x in [repo.get("language") or p.get("language", ""), ("UPDATED " + repo["pushed_at"][:10]) if repo.get("pushed_at") else ""] if x)
    y, rows = 176, ""
    for k in ("problem", "built", "result"):
        for j, line in enumerate(wrap(p.get(k, ""), 44, 2)):
            if j == 0: rows += f'<text x="34" y="{y}" class="lbl">{k.upper()}</text>'
            rows += f'<text x="146" y="{y}" class="txt" font-size="15">{e(line)}</text>'; y += 22
        y += 10
    desc = "".join(f'<text x="34" y="{122 + j*22}" class="txt">{e(l)}</text>' for j, l in enumerate(wrap(p.get("summary", ""), 54, 2)))
    body = f'''<text x="34" y="84" class="hi" font-size="26" font-weight="700" letter-spacing="2" filter="url(#glow)">{e(p.get("title", p.get("repo","")))}</text>
<text x="{w-34}" y="84" text-anchor="end" class="lbl" style="font-size:11px">{e(meta.upper())}</text>
{desc}<line x1="34" y1="152" x2="{w-34}" y2="152" stroke="{LINE}" stroke-dasharray="2 6"/>{rows}'''
    save(f"project-{i+1}.svg", frame(w, h, f"PROJECT {i+1:02d}", "CASE FILE", body, status="OPEN"))

def shipped():
    repos = [r for r in D.get("repos", []) if not r["fork"] and r["name"] != USER][:5]
    rows = "".join(f'''<g class="fade" style="animation-delay:{.3 + i*.15:.2f}s"><text x="34" y="{92 + i*42}" class="hi" font-size="17">&gt; {e(cut(r["name"], 26))}</text>
<text x="330" y="{92 + i*42}" class="txt" font-size="15">{e(cut(r["description"] or "No description yet", 52))}</text>
<text x="980" y="{92 + i*42}" class="lbl">{e((r.get("language") or "-").upper())}</text>
<text x="1166" y="{92 + i*42}" text-anchor="end" class="lbl">{datetime.fromisoformat(r["pushed_at"].replace("Z","+00:00")).strftime("%d %b").upper()}</text>
<line x1="34" y1="{106 + i*42}" x2="1166" y2="{106 + i*42}" stroke="{GRID}"/></g>''' for i, r in enumerate(repos))
    save("shipped.svg", frame(W, 110 + len(repos) * 42, "LOG", "RECENTLY SHIPPED", rows, status="SYNCED"))

def hackathon_log():
    rows, y = "", 122
    for i, h in enumerate(hacks):
        pod = h.get("podium")
        mark = f'<path d="M34 {y-12}l7 12h-14z" fill="{BRIGHT}" filter="url(#glow)"/>' if pod else f'<rect x="31" y="{y-10}" width="6" height="6" fill="{LINE}"/>'
        rows += f'''<g class="fade" style="animation-delay:{.2 + i*.12:.2f}s">{mark}
<text x="56" y="{y}" class="lbl">{e(str(h.get("date","")).upper())}</text>
<text x="190" y="{y}" class="{'hi' if pod else 'txt'}" font-size="15">{e(cut(h.get("event",""), 44))}</text>
<text x="640" y="{y}" class="hi" font-size="16" font-weight="700">{e(cut(h.get("project",""), 26))}</text>
<text x="640" y="{y+20}" class="lbl" style="font-size:12px;letter-spacing:0">{e(cut(h.get("summary",""), 40))}</text>
<text x="1166" y="{y}" text-anchor="end" class="{'hi' if pod else 'txt'}" font-size="15" {'filter="url(#glow)"' if pod else ''}>{e(str(h.get("result","")).upper())}</text>
<line x1="34" y1="{y+34}" x2="1166" y2="{y+34}" stroke="{GRID}"/></g>'''
        y += 56
    head = f'''<text x="56" y="80" class="lbl">DATE</text><text x="190" y="80" class="lbl">EVENT</text><text x="640" y="80" class="lbl">BUILD</text><text x="1166" y="80" text-anchor="end" class="lbl">RESULT</text>
<line x1="34" y1="94" x2="1166" y2="94" stroke="{LINE}"/>'''
    status = f"{len(hacks)} EVENTS · {len(podium_hacks)} PODIUMS · {len(first_places)} FIRST"
    save("hackathons.svg", frame(W, y + 10, "MISSION LOG", "HACKATHONS", head + rows, status=status))

def stack():
    groups, y, body = profile.get("stack", {}), 84, ""
    for g, items in groups.items():
        body += f'<text x="34" y="{y}" class="lbl">{e(g.upper())}</text>'
        x = 230
        for it in items:
            cw = len(it) * 9.6 + 28
            if x + cw > W - 34: x = 230; y += 44
            body += f'<g class="fade" style="animation-delay:{.2 + (x/W):.2f}s"><path d="M{x+6} {y-22}H{x+cw}V{y+4}L{x+cw-6} {y+10}H{x}V{y-16}Z" fill="{GRID}" stroke="{LINE}"/><text x="{x+14}" y="{y}" class="hi" font-size="16">{e(it)}</text></g>'
            x += cw + 12
        y += 52
    save("stack.svg", frame(W, y + 4, "LOADOUT", "TECH STACK", body, status="READY"))

def telemetry():
    days = D.get("days") or []
    total, cur, best = streaks(days) if days else ("--", "-", "-")
    stars = sum(r.get("stargazers_count", 0) for r in D.get("repos", []) if not r["fork"])
    kpis = [("CONTRIBUTIONS / YR", total), ("CURRENT STREAK", f"{cur}d"), ("LONGEST STREAK", f"{best}d"),
            ("PUBLIC REPOS", D.get("user", {}).get("public_repos", "--")), ("STARS EARNED", stars), ("FOLLOWERS", D.get("user", {}).get("followers", "--"))]
    body = "".join(f'''<g class="fade" style="animation-delay:{.2+i*.12:.2f}s"><text x="{40 + (i%3)*190}" y="{96 + (i//3)*104}" class="lbl" style="font-size:11px">{k}</text>
<text x="{40 + (i%3)*190}" y="{140 + (i//3)*104}" class="hi" font-size="40" font-weight="700" filter="url(#glow)">{e(v)}</text>
<line x1="{40 + (i%3)*190}" y1="{156 + (i//3)*104}" x2="{190 + (i%3)*190}" y2="{156 + (i//3)*104}" stroke="{LINE}"/></g>''' for i, (k, v) in enumerate(kpis))
    langs = sorted(D.get("langs", {}).items(), key=lambda x: -x[1])[:6]
    tot = sum(v for _, v in langs) or 1
    body += f'<line x1="630" y1="70" x2="630" y2="280" stroke="{GRID}"/><text x="664" y="84" class="lbl">LANGUAGE MIX</text>'
    for i, (k, v) in enumerate(langs):
        y, pct = 118 + i * 32, v / tot
        body += f'''<text x="664" y="{y}" class="txt" font-size="14">{e(cut(k, 12))}</text><rect x="790" y="{y-11}" width="300" height="8" fill="{GRID}"/>
<rect class="grow" style="animation-delay:{.3+i*.12:.2f}s" x="790" y="{y-11}" width="{300*pct:.1f}" height="8" fill="url(#bar)"/>
<text x="1166" y="{y}" text-anchor="end" class="hi" font-size="14">{pct*100:.1f}%</text>'''
    save("telemetry.svg", frame(W, 300, "TELEMETRY", "GITHUB STATS", body, status="LIVE"))

def ops():
    lt, tot = D.get("leet", {}), D.get("leet_total", {})
    body = f'''<text x="40" y="84" class="lbl">LEETCODE // {e(str(profile.get("leetcode","")).upper())}</text>
<text x="40" y="150" class="hi" font-size="54" font-weight="700" filter="url(#glow)">{lt.get("All","--")}</text><text x="40" y="176" class="lbl">PROBLEMS SOLVED</text>'''
    for i, d in enumerate(["Easy", "Medium", "Hard"]):
        y, n, t = 112 + i * 40, lt.get(d, 0), lt.get("All", 1) or 1
        body += f'''<text x="230" y="{y}" class="txt" font-size="14">{d.upper()}</text><rect x="330" y="{y-11}" width="200" height="8" fill="{GRID}"/>
<rect class="grow" style="animation-delay:{.3+i*.15:.2f}s" x="330" y="{y-11}" width="{200*min(1, n/t):.1f}" height="8" fill="url(#bar)"/><text x="590" y="{y}" text-anchor="end" class="hi" font-size="14">{n}</text>'''
    body += f'<line x1="630" y1="70" x2="630" y2="200" stroke="{GRID}"/><text x="664" y="84" class="lbl">COMMENDATIONS</text>'
    wins = [h for h in hacks if h.get("podium") or "top" in str(h.get("result", "")).lower()][:4]
    for i, h in enumerate(wins):
        y = 118 + i * 28
        body += f'<path d="M670 {y-10}l6 10h-12z" fill="{BRIGHT}"/><text x="690" y="{y}" class="hi" font-size="15">{e(cut(str(h["result"]).upper(), 18))}</text><text x="880" y="{y}" class="txt" font-size="14">{e(cut(h["event"].split(" · ")[0], 30))}</text>'
    save("ops.svg", frame(W, 220, "OPS", "PROBLEM SOLVING + WINS", body, status="RANKED"))

def activity():
    days = (D.get("days") or [])[-60:]
    if len(days) < 2: days = [{"date": "--", "contributionCount": 0}] * 2
    mx = max([d["contributionCount"] for d in days] + [1])
    x0, x1, y0, y1 = 40, 640, 250, 90
    pts = [(x0 + i * (x1 - x0) / (len(days) - 1), y0 - d["contributionCount"] / mx * (y0 - y1)) for i, d in enumerate(days)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    body = f'''<text x="40" y="84" class="lbl">CONTRIBUTIONS // LAST 60 DAYS</text>
{''.join(f'<line x1="{x0}" y1="{y0 - k*(y0-y1)/4:.0f}" x2="{x1}" y2="{y0 - k*(y0-y1)/4:.0f}" stroke="{GRID}"/>' for k in range(5))}
<polygon points="{x0},{y0} {line} {x1},{y0}" fill="{BRIGHT}" fill-opacity=".07"/>
<polyline class="draw" points="{line}" fill="none" stroke="{BRIGHT}" stroke-width="2" filter="url(#glow)"/>
<circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="4" fill="{BRIGHT}" class="blink"/>
<text x="{x0}" y="{y0+22}" class="lbl" style="font-size:11px">{days[0]["date"][5:] or "--"}</text><text x="{x1}" y="{y0+22}" text-anchor="end" class="lbl" style="font-size:11px">TODAY</text>
<text x="{x1}" y="{y1-6}" text-anchor="end" class="lbl" style="font-size:11px">PEAK {mx}</text>
<line x1="680" y1="70" x2="680" y2="280" stroke="{GRID}"/><text x="710" y="84" class="lbl">EVENT FEED</text>'''
    verbs = {"PushEvent": lambda ev: f"pushed {ev['payload'].get('size', 1)} commit(s) to", "CreateEvent": lambda ev: f"created {ev['payload'].get('ref_type','')} ",
             "PullRequestEvent": lambda ev: f"{ev['payload'].get('action','')} PR in", "IssuesEvent": lambda ev: f"{ev['payload'].get('action','')} issue in",
             "WatchEvent": lambda ev: "starred", "ForkEvent": lambda ev: "forked", "ReleaseEvent": lambda ev: "released"}
    evs = [ev for ev in D.get("events", []) if ev["type"] in verbs][:6]
    for i, ev in enumerate(evs):
        y = 118 + i * 28
        body += f'''<g class="fade" style="animation-delay:{.3+i*.15:.2f}s"><text x="710" y="{y}" class="lbl" style="font-size:11px">{ago(ev["created_at"]).upper()}</text>
<text x="800" y="{y}" class="txt" font-size="14">{e(cut(verbs[ev["type"]](ev).strip(), 24))} <tspan class="hi">{e(cut(ev["repo"]["name"].split("/")[-1], 18))}</tspan></text></g>'''
    css = ".draw { stroke-dasharray: 2000; stroke-dashoffset: 2000; animation: draw 2.4s ease-out forwards; } @keyframes draw { to { stroke-dashoffset: 0 } }"
    save("activity.svg", frame(W, 300, "SIGNAL", "ACTIVITY", body, css, status="STREAMING"))

def footer():
    save("footer.svg", f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="90" viewBox="0 0 1200 90">
<style>text {{ font-family:{FONT}; }} .b {{ animation: blink 1.1s steps(1) infinite; }} .s {{ animation: sig 1.6s ease-in-out infinite; }}
@keyframes blink {{ 50% {{ opacity:0 }} }} @keyframes sig {{ 0%,100% {{ opacity:.2 }} 50% {{ opacity:1 }} }}</style>
<line x1="0" y1="20" x2="1200" y2="20" stroke="{LINE}" stroke-dasharray="2 6"/>
<text x="600" y="56" text-anchor="middle" fill="{TEXT}" font-size="14" letter-spacing="6">// END OF TRANSMISSION<tspan class="b" fill="{BRIGHT}"> _</tspan></text>
<g fill="{BRIGHT}">{''.join(f'<rect class="s" x="{574+i*12}" y="70" width="6" height="6" style="animation-delay:{i*.2:.1f}s"/>' for i in range(5))}</g>
<text x="600" y="88" text-anchor="middle" fill="{MID}" font-size="10" letter-spacing="2">AUTO-GENERATED {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")} UTC</text></svg>''')

# ---------- run every panel; keep old SVG if one fails ----------
def safe(fn, *a):
    try: fn(*a)
    except Exception as x: print(f"{fn.__name__} skipped:", repr(x))

SECTIONS = ["PROJECTS", "RECENTLY SHIPPED", "HACKATHONS", "TECH STACK", "TELEMETRY", "ACTIVITY", "CONTRIBUTIONS"]
safe(header)
for i, t in enumerate(SECTIONS, 1): safe(section, i, t, len(SECTIONS))
links = profile.get("links", {})
for k in links: safe(link_button, k, k.upper())
for i, p in enumerate(projects): safe(project_card, i, p)
safe(shipped); safe(hackathon_log); safe(stack); safe(telemetry); safe(ops); safe(activity); safe(footer)

# ---------- README ----------
def img(f, alt, w="100%"): return f'<img width="{w}" src="./assets/{f}" alt="{alt}"/>'
def sec(i): return img(f"sec-{i:02d}.svg", SECTIONS[i-1].title())
link_row = " ".join(f'<a href="{u}">{img(f"link-{k}.svg", k, "24%")}</a>' for k, u in links.items())
cards = ""
for i in range(0, len(projects), 2):
    pair = projects[i:i+2]
    cards += '<p align="center">\n' + "\n".join(f'  <a href="https://github.com/{USER}/{p["repo"]}">{img(f"project-{i+j+1}.svg", p.get("title", p["repo"]), "49%")}</a>' for j, p in enumerate(pair)) + "\n</p>\n"
readme = f'''<!-- Generated by .github/scripts/build.py. Edit profile.yml, projects.yml or hackathons.yml instead of this file. -->
{img("hud-header.svg", profile.get("name",""))}

<p align="center">
{link_row}
</p>

{sec(1)}

{cards}
{sec(2)}

<a href="https://github.com/{USER}?tab=repositories">{img("shipped.svg", "Recently shipped repositories")}</a>

{sec(3)}

{img("hackathons.svg", "Hackathon log")}

{sec(4)}

{img("stack.svg", "Tech stack")}

{sec(5)}

{img("telemetry.svg", "GitHub stats")}
{img("ops.svg", "LeetCode and wins")}

{sec(6)}

{img("activity.svg", "Recent activity")}

{sec(7)}

<img width="100%" src="./profile-3d-contrib/profile-customize.svg" alt="3D contribution graph"/>
<img width="100%" src="https://raw.githubusercontent.com/{USER}/{USER}/output/snake.svg" alt="Contribution snake"/>

{img("footer.svg", "End of transmission")}
'''
open("README.md", "w").write(readme)
print("built", len(os.listdir(OUT)), "assets")
