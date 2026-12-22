"""Draw four weeks of GitHub contributions using the standard library."""
from datetime import date, timedelta
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

QUERY = """
query ProfileActivity($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}
"""


def daily_counts():
    payload = {"query": QUERY, "variables": {"login": os.environ["GITHUB_REPOSITORY_OWNER"]}}
    request = Request(
        os.environ["GITHUB_GRAPHQL_URL"],
        data=json.dumps(payload).encode(),
        headers={"Authorization": "Bearer " + os.environ["GH_TOKEN"],
                 "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if result.get("errors"):
        raise RuntimeError(result["errors"][0]["message"])
    calendar = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {date.fromisoformat(day["date"]): day["contributionCount"]
            for week in calendar["weeks"] for day in week["contributionDays"]}


def render(counts):
    end = max(counts)
    dates = [end - timedelta(days=i) for i in reversed(range(28))]
    values = [counts[d] for d in dates]
    peak = max(1, max(values))
    total = sum(values)
    label = f"{total} contribution" + ("" if total == 1 else "s")
    span = f"{dates[0]:%d %b} – {end:%d %b %Y}"
    days = ", ".join(f"{d:%d %b}: {counts[d]}" for d in dates)
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 184" width="840" height="184" role="img" aria-labelledby="title desc">',
        f'<title id="title">{label} · {span}</title>',
        f'<desc id="desc">Daily GitHub contributions. {days}.</desc>',
        '<rect width="840" height="184" rx="16" fill="#111827"/>',
        '<g font-family="Segoe UI, Ubuntu, sans-serif">',
        f'<text x="28" y="39" font-size="24" font-weight="600" fill="#F8FAFC">{label}</text>',
        f'<text x="812" y="38" text-anchor="end" font-size="19" fill="#CBD5E1">{span}</text>',
    ]
    for i, count in enumerate(values):
        week, column = divmod(i, 7)
        x = 28 + week * 200 + column * 27
        h = max(6, round(78 * count / peak)) if count else 4
        color = "#5EEAD4" if count else "#3B4659"
        svg.append(f'<rect x="{x}" y="{134-h}" width="22" height="{h}" rx="2" fill="{color}"><title>{dates[i]:%d %b}: {count}</title></rect>')
        if column == 0:
            svg.append(f'<text x="{x}" y="163" font-size="17" fill="#CBD5E1">{dates[i]:%d %b}</text>')
    return "\n".join(svg + ["</g></svg>", ""])


if __name__ == "__main__":
    Path("dist").mkdir(exist_ok=True)
    Path("dist/activity.svg").write_text(render(daily_counts()), encoding="utf-8")
