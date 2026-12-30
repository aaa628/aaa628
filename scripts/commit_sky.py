"""Draws commits.svg: the last year of GitHub contributions as a constellation lit by a passing slash.

Runs in GitHub Actions with the built-in GITHUB_TOKEN. Standard library only.
"""
import datetime as dt
import json
import math
import os
import random
import urllib.request

W, H, X0, Y0, PITCH = 1200, 300, 54, 112, 21
LOOP, SWEEP = 9.0, 2.4  # seconds
SLANT = 24  # degrees, same angle as the name banner
GAP = 21  # a longer break than this many days starts a new constellation
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
LOOK = {1: (21, "#c23a18"), 2: (28, "#ff3f12"), 3: (36, "#ff8f73"), 4: (46, "#ffeef8")}
COS, SIN = math.cos(math.radians(SLANT)), math.sin(math.radians(SLANT))
REACH = W * COS + H * SIN  # length of the canvas along the slash
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date weekday contributionLevel}}}}}}"""


def fetch(login, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "commit-sky"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(f"GitHub API error: {body['errors']}")
    cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [
        (w, d["weekday"], LEVELS[d["contributionLevel"]], d["date"])
        for w, week in enumerate(cal["weeks"])
        for d in week["contributionDays"]
    ]
    return cal["totalContributions"], days


def shard(length):
    a, b = length / 2, length * 0.17
    return f"M{-a:.1f} 0Q{-a * .2:.1f} {-b * 1.7:.1f} {a:.1f} 0Q{-a * .1:.1f} {b * 1.5:.1f} {-a * .72:.1f} {b * .5:.1f}Z"


def blade(rng):
    """Long thin spikes along +x: pale slivers in front, then black, then orange."""
    out = []
    for color, n, tip, tail, width in (
        ("#ffd3f0", 26, 330, 260, 5),
        ("#ffeef8", 30, 250, 330, 7),
        ("#050505", 40, 150, 520, 15),
        ("#ff3408", 34, 40, 470, 11),
    ):
        for i in range(n):
            v = -W * SIN - 20 + (W * SIN + H * COS + 40) * (i + rng.random()) / n
            w, a, b = width * rng.uniform(0.35, 1), tip * rng.uniform(-0.6, 1), tail * rng.uniform(0.45, 1)
            out.append(f'<path fill="{color}" d="M{a - b:.0f} {v:.0f}L{a - b * .55:.0f} {v - w:.0f}L{a:.0f} {v:.0f}L{a - b * .6:.0f} {v + w:.0f}Z"/>')
    return "".join(out)


def draw(total, days):
    rng = random.Random(628)
    cols = max(d[0] for d in days) + 1
    dots, lit, path, months, seen, last = [], [], [], [], None, 0
    for week, wd, level, date in days:
        x, y = X0 + week * PITCH, Y0 + wd * (PITCH + 3)
        delay = SWEEP * (x * COS + y * SIN) / REACH
        if level == 0:
            dots.append(f'<circle cx="{x}" cy="{y}" r="1.7"/>')
        else:
            size, color = LOOK[level]
            day = week * 7 + wd
            path.append(f"{'L' if path and day - last <= GAP else 'M'}{x} {y}")
            last = day
            edge = ' stroke="#ff4a1f" stroke-width="1.6"' if level == 4 else ""
            lit.append(
                f'<g transform="translate({x} {y}) rotate({SLANT + rng.uniform(-9, 9):.0f})">'
                f'<path class="s" style="animation-delay:{delay:.2f}s" fill="{color}"{edge} d="{shard(size)}"/></g>'
            )
        if date and wd == 0:
            m = dt.date.fromisoformat(date)
            if m.month != seen and week < cols - 1:
                if seen is not None or m.day <= 7:
                    months.append(f'<text x="{x - 4}" y="{Y0 - 22}">{m:%b}</text>')
                seen = m.month
    noun = "contribution" if total == 1 else "contributions"
    font = "font-family=\"-apple-system,'Segoe UI',Inter,Helvetica,Arial,sans-serif\""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} {noun} in the last year">
<style>
.s{{transform-box:fill-box;transform-origin:center;animation:hit {LOOP}s ease-out infinite}}
.b{{animation:cut {LOOP}s linear infinite}}
@keyframes hit{{0%{{transform:scale(1);filter:brightness(1)}}1.2%{{transform:scale(2.1);filter:brightness(2.2)}}14%,100%{{transform:scale(1);filter:brightness(1)}}}}
@keyframes cut{{0%{{transform:translate(-330px,0)}}{100 * SWEEP * (REACH + 1000) / REACH / LOOP:.1f}%,100%{{transform:translate({REACH + 670:.0f}px,0)}}}}
@media (prefers-reduced-motion:reduce){{.s,.b{{animation:none}}.b{{display:none}}}}
</style>
<clipPath id="c"><rect width="{W}" height="{H}" rx="10"/></clipPath>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#0d1117"/>
<g {font}><text x="{X0 - 4}" y="46" fill="#fff" font-size="27" font-weight="700">{total:,} {noun}<tspan fill="#8b949e" font-weight="400"> in the last year</tspan></text>
<text x="{W - 44}" y="46" text-anchor="end" fill="#ff4a1f" font-size="19" font-style="italic">accept nothing below the stars</text>
<g fill="#8b949e" font-size="16">{''.join(months)}</g></g>
<g fill="#30363d">{''.join(dots)}</g>
<path d="{''.join(path)}" fill="none" stroke="#ff4a1f" stroke-opacity=".38" stroke-width="1.3" stroke-linejoin="round"/>
<g transform="rotate({SLANT})"><g class="b">{blade(rng)}</g></g>
{''.join(lit)}
</g></svg>
"""


if __name__ == "__main__":
    svg = draw(*fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"]))
    with open("commits.svg", "w", encoding="utf-8") as fh:
        fh.write(svg)
