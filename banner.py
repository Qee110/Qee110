"""Render a profile banner from the signed-out GitHub contribution calendar."""
from datetime import date, timedelta
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen


def calendar_counts(html):
    cells = re.findall(r'data-date="([\d-]+)"[^>]* id="([^"]+)"', html)
    labels = dict(re.findall(r'<tool-tip[^>]* for="([^"]+)"[^>]*>(No|\d+) contributions? on', html))
    days = {}
    for stamp, cell in cells:
        value = labels[cell]
        days[date.fromisoformat(stamp)] = 0 if value == "No" else int(value)
    if len(days) < 365 or max(days) - min(days) != timedelta(days=len(days) - 1):
        raise ValueError("Incomplete calendar. Keeping the previous banner.")
    totals = [0] * 7
    for day, count in days.items():
        totals[day.weekday()] += count
    return totals, f"{min(days):%d %b %Y} – {max(days):%d %b %Y}"


def blocks():
    # Each character marks one tile on a 24 px grid.
    palette = dict(a="#a3ed80", b="#5adad1", c="#a89cff", d="#ffc279", e="#36757c")
    rows = [
        "             dd",
        "aa       c   dd",
        " aa bb   cc eee",
        "eeebbb eeec eee",
    ]
    parts = []
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != " ":
                parts.append(f'<use href="#tile" x="{x*24}" y="{y*24+96}" fill="{palette[key]}"/>')
    for x, color, shape, motion in [
        (2, "d", [(0,0),(1,0),(1,1)], "first"),
        (6, "b", [(0,0),(0,1),(0,2),(-1,1),(1,1)], "second"),
        (11, "c", [(0,0),(1,0),(1,1)], "third"),
    ]:
        parts.append(f'<g class="{motion}" fill="{palette[color]}">')
        for dx, dy in shape:
            parts.append(f'<use href="#tile" x="{(x+dx)*24}" y="{dy*24}"/>')
        parts.append("</g>")
    return "\n".join(parts)


def render(totals, period):
    colors = ["#214857", "#287273", "#4cc4b3", "#73e1ab", "#bafa83"]
    labels = "Mon Tue Wed Thu Fri Sat Sun".split()
    summary = ", ".join(f"{day} {count}" for day, count in zip(labels, totals))
    tiles = []
    for index, count in enumerate(totals):
        level = round(4 * count / max(1, max(totals)))
        ink = "#ffffff" if level < 2 else "#09232c"
        tiles.append(f'''<g transform="translate({44+index*131} 260)" fill="{ink}">
  <rect width="125" height="60" rx="9" fill="{colors[level]}"/>
  <text x="14" y="37" font-size="18">{labels[index]}</text>
  <text x="112" y="39" text-anchor="end" font-size="24" font-weight="bold">{count}</text>
</g>''')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="352" viewBox="0 0 1000 352" role="img" aria-labelledby="title desc">
<title id="title">Syauqi · Qee110</title>
<desc id="desc">Public contributions by weekday, {period}. {summary}.</desc>
<defs>
  <linearGradient id="bg" x2="1" y2=".4"><stop stop-color="#0a1826"/><stop offset="1" stop-color="#103336"/></linearGradient>
  <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="11" cy="11" r="1.5" fill="#9debc9" opacity=".26"/></pattern>
  <g id="tile">
    <rect width="21" height="21" rx="4"/>
    <path d="M4 4H17" stroke="white" opacity=".42" stroke-width="2"/>
    <path d="M3 17H18" stroke="#001421" opacity=".23" stroke-width="3"/>
  </g>
</defs>
<style>
  .first {{transform: translateY(48px)}}
  .second {{transform: translateY(24px)}}
  .third {{transform: translateY(0)}}
  @media (prefers-reduced-motion: no-preference) {{
    .first, .second, .third {{animation: drop 6s steps(4,end) infinite}}
    .second {{animation-delay: -2s}}
    .third {{animation-delay: -4s}}
  }}
  @keyframes drop {{
    0%, 10% {{transform: translateY(0); opacity: 1}}
    78%, 92% {{transform: translateY(96px); opacity: 1}}
    100% {{transform: translateY(96px); opacity: 0}}
  }}
</style>
<rect width="1000" height="352" rx="22" fill="url(#bg)"/>
<g transform="translate(598 14)">
  <rect width="360" height="192" fill="url(#dots)"/>
  {blocks()}
</g>
<g font-family="Segoe UI,Arial,sans-serif">
  <text x="44" y="48" font-family="monospace" font-size="19" fill="#a6f499">@Qee110</text>
  <text x="40" y="124" font-weight="700" font-size="78" letter-spacing="-3" fill="#f4fff9">Syauqi</text>
  <text x="44" y="170" font-size="25" fill="#c1d9df">Web development &amp; interactive simulations</text>
  <text x="44" y="242" font-size="19" font-weight="600" fill="#edfff8">Public contributions by weekday</text>
  <text x="956" y="242" font-size="17" text-anchor="end" fill="#b8d4d5">{period}</text>
  {"".join(tiles)}
</g>
</svg>
'''


if __name__ == "__main__":
    request = Request("https://github.com/users/Qee110/contributions", headers={"User-Agent": "Qee110-profile"})
    with urlopen(request, timeout=30) as response:
        totals, period = calendar_counts(response.read().decode())
    print(period, totals)
    Path(sys.argv[1]).write_text(render(totals, period), encoding="utf-8")
