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
    return days


def render(days):
    start, end = min(days), max(days)
    period = f"{start:%d %b %Y} – {end:%d %b %Y}"
    totals = [0] * 7
    longest = streak = 0
    for day in sorted(days):
        totals[day.weekday()] += days[day]
        streak = streak + 1 if days[day] else 0
        longest = max(longest, streak)

    weeks = []
    for offset in reversed(range(12)):
        last = end - timedelta(weeks=offset)
        weeks.append(sum(days[last - timedelta(days=i)] for i in range(7)))

    labels = "Mon Tue Wed Thu Fri Sat Sun".split()
    colors = ["#1b334a", "#235872", "#206e84", "#4ddace", "#9fffe1"]
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="314" viewBox="0 0 1000 314">
<title>Public GitHub activity · {period}</title>
<desc>{sum(days.values())} contributions, {longest} days in the longest streak. Weekly totals from oldest to newest: {weeks}.</desc>
<rect width="1000" height="314" rx="18" fill="#080e1a"/>
<g font-family="Segoe UI,Arial,sans-serif" fill="#dff8ff">
<text x="30" y="39" font-size="22" font-weight="bold">Public contributions</text>
<text x="970" y="38" text-anchor="end" font-size="18" fill="#b4cde3">{period}</text>"""]

    stats = [(sum(days.values()), "Contributions"), (sum(n > 0 for n in days.values()), "Active days"),
             (longest, "Best streak (days)")]
    for index, (value, label) in enumerate(stats):
        x = 30 + index * 185
        svg.append(f"""<g transform="translate({x} 62)" text-anchor="middle">
  <rect width="174" height="128" rx="10" fill="#0c1929" stroke="#24506a"/>
  <text x="87" y="65" font-size="44" font-weight="bold" fill="#79f5df">{value}</text>
  <text x="87" y="101" font-size="18">{label}</text>
</g>""")

    svg.append("""<rect x="585" y="62" width="385" height="128" rx="10" fill="#0c1929" stroke="#24506a"/>
<text x="607" y="93" font-size="18">Last 12 weeks</text>""")
    for index, count in enumerate(weeks):
        height = max(3, round(64 * count / max(1, max(weeks))))
        color = "#52e6dc" if count else "#29445a"
        svg.append(f'<rect x="{607 + index * 29}" y="{171-height}" width="21" height="{height}" rx="3" fill="{color}"><title>{count} contributions</title></rect>')

    for index, count in enumerate(totals):
        level = round(4 * count / max(1, max(totals)))
        ink = "#ffffff" if level < 3 else "#09232c"
        svg.append(f"""<g transform="translate({30 + index * 136} 214)" fill="{ink}">
  <rect width="124" height="70" rx="9" fill="{colors[level]}"/>
  <text x="12" y="42" font-size="18">{labels[index]}</text>
  <text x="112" y="44" text-anchor="end" font-size="25" font-weight="bold">{count}</text>
</g>""")
    svg.append("</g></svg>")
    return "\n".join(svg) + "\n"


if __name__ == "__main__":
    request = Request("https://github.com/users/Qee110/contributions", headers={"User-Agent": "Qee110-profile"})
    with urlopen(request, timeout=30) as response:
        days = calendar_counts(response.read().decode())
    print(min(days), max(days), sum(days.values()))
    Path(sys.argv[1]).write_text(render(days), encoding="utf-8")
