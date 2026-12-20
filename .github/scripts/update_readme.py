import json, os, re, urllib.request
from datetime import datetime
import yaml

USER = os.environ["USER_NAME"]
TOKEN = os.environ.get("GITHUB_TOKEN", "")


def api(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {TOKEN}",
    })
    with urllib.request.urlopen(req) as r:
        return json.load(r)


def put(text, name, body):
    pat = re.compile(r"(<!--START_SECTION:%s-->).*?(<!--END_SECTION:%s-->)" % (name, name), re.S)
    return pat.sub(lambda m: m.group(1) + "\n" + body + "\n" + m.group(2), text)


def nice(d):
    return datetime.strptime(d[:10], "%Y-%m-%d").strftime("%d %b %Y")


events = yaml.safe_load(open("hackathons.yml"))
total = len(events)
podiums = sum(1 for e in events if e.get("podium"))
badge = "https://img.shields.io/badge/{}-{}-30363d?style=flat-square&labelColor=161b22"
rows = ["| Event | Project | Result |", "| --- | --- | --- |"]
for e in events:
    name = f"**{e['project']}**"
    if e.get("link"):
        name = f"[{name}]({e['link']})"
    rows.append(f"| {e['event']}<br><sub>{e['date']}</sub> | {name}: {e['summary']} | {e['result']} |")
hack = (f'<img src="{badge.format("hackathons", total)}"/> '
        f'<img src="{badge.format("podiums", podiums)}"/>\n\n' + "\n".join(rows))

repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
repos = [r for r in repos if not r["fork"] and r["name"] != USER][:5]
ship = "\n".join(
    f"- [{r['name']}]({r['html_url']}) · {r['description'] or 'No description yet'} · <sub>{nice(r['pushed_at'])}</sub>"
    for r in repos
)

readme = open("README.md").read()
readme = put(readme, "hackathons", hack)
readme = put(readme, "shipped", ship)
open("README.md", "w").write(readme)

# Keep the HUD header counts in sync
hud = "assets/hud-header.svg"
h = open(hud).read()
h = re.sub(r"\d+ HACKATHONS  ·  \d+ PODIUMS", f"{total} HACKATHONS  ·  {podiums} PODIUMS", h)
open(hud, "w").write(h)
