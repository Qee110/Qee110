"""Render public contribution and repository statistics."""
from collections import Counter
from datetime import date, timedelta
import json
from math import tau
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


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


def repository_languages():
    counts = Counter()
    url = "https://api.github.com/users/Qee110/repos?type=owner&per_page=100"
    while url:
        request = Request(url, headers={"User-Agent": "Qee110-profile"})
        with urlopen(request, timeout=30) as response:
            for repo in json.load(response):
                if repo["language"] and not repo["fork"] and not repo["private"]:
                    counts[repo["language"]] += 1
            link = re.search(r'<([^>]+)>; rel="next"', response.headers.get("Link", ""))
            url = link.group(1) if link else None
    return counts


def language_chart(counts):
    palette = ["#ff937a", "#69caff", "#fbd276", "#bca4ff", "#70ead0"]
    rows = counts.most_common()
    total = sum(counts.values())
    if len(rows) > 5:
        rows = rows[:4] + [("Other", sum(n for _, n in rows[4:]))]
    parts = ['''<g transform="translate(297 62)">
<rect width="386" height="212" rx="12" fill="#0c1929" stroke="#24506a"/>
<text x="20" y="34" font-size="21" font-weight="bold">Top languages by repo</text>''']
    if not rows:
        parts.append('<text x="20" y="120" font-size="18">No languages detected</text></g>')
        return "\n".join(parts)
    offset = 0
    for index, (name, count) in enumerate(rows):
        color = palette[index]
        share = count / total
        length = share * tau * 56
        y = 133 + (index - (len(rows) - 1) / 2) * 29
        size = min(18, 130 / max(1, len(name)) * 1.65)
        parts.append(f'''<circle cx="297" cy="126" r="56" fill="none" stroke="{color}" stroke-width="23"
  transform="rotate({offset * 360 - 90} 297 126)" stroke-dasharray="{length:.5f} 400"/>
<rect x="20" y="{y-13}" width="13" height="13" rx="3" fill="{color}"/>
<text x="42" y="{y}" font-size="{size:.1f}">{escape(name)}</text>
<text x="210" y="{y}" text-anchor="end" font-size="18">{share:.0%}</text>''')
        offset += share
    parts.append(f'''<g text-anchor="middle">
<text x="297" y="128" font-size="28" font-weight="bold">{total}</text>
<text x="297" y="148" font-size="15" fill="#b4cde3">{"repo" if total == 1 else "repos"}</text>
</g></g>''')
    return "\n".join(parts)


def render(days, languages):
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
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="398" viewBox="0 0 1000 398">
<title>Public GitHub activity · {period}</title>
<desc>{sum(days.values())} contributions, {longest} days in the longest streak. Weekly totals from oldest to newest: {weeks}.</desc>
<rect width="1000" height="398" rx="18" fill="#080e1a"/>
<g font-family="Segoe UI,Arial,sans-serif" fill="#dff8ff">
<text x="30" y="39" font-size="22" font-weight="bold">Public GitHub activity</text>
<text x="970" y="38" text-anchor="end" font-size="18" fill="#b4cde3">{period}</text>"""]

    stats = [(sum(days.values()), "Contributions"), (sum(n > 0 for n in days.values()), "Active days"),
             (longest, "Best streak (days)")]
    svg.append('''<rect x="30" y="62" width="251" height="212" rx="12" fill="#0c1929" stroke="#24506a"/>
<text x="50" y="96" font-size="21" font-weight="bold">Activity</text>''')
    for index, (value, label) in enumerate(stats):
        y = 145 + index * 45
        svg.append(f'''<text x="50" y="{y}" font-size="18">{label}</text>
<text x="262" y="{y}" text-anchor="end" font-size="23" font-weight="bold" fill="#79f5df">{value}</text>''')

    svg.append(language_chart(languages))
    svg.append("""<rect x="699" y="62" width="271" height="212" rx="12" fill="#0c1929" stroke="#24506a"/>
<text x="719" y="96" font-size="21" font-weight="bold">Last 12 weeks</text>""")
    for index, count in enumerate(weeks):
        height = max(3, round(125 * count / max(1, max(weeks))))
        color = "#52e6dc" if count else "#29445a"
        svg.append(f'<rect x="{719 + index * 19.5}" y="{249-height}" width="15" height="{height}" rx="3" fill="{color}"><title>{count} contributions</title></rect>')

    for index, count in enumerate(totals):
        level = round(4 * count / max(1, max(totals)))
        ink = "#ffffff" if level < 3 else "#09232c"
        svg.append(f"""<g transform="translate({30 + index * 136} 298)" fill="{ink}">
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
    Path(sys.argv[1]).write_text(render(days, repository_languages()), encoding="utf-8")
