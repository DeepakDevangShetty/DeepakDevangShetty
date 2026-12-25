"""Draws profile-stats.svg from the GitHub contribution calendar.
Private contributions are included as anonymous daily counts."""
import datetime as dt
import json
import os
import urllib.request

QUERY = """query($u:String!,$f:DateTime,$t:DateTime){user(login:$u){createdAt
contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def fetch(user, token, start=None, end=None):
    body = json.dumps({"query": QUERY, "variables": {"u": user, "f": start, "t": end}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body,
                                 {"Authorization": f"bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if "errors" in data:
        raise SystemExit(data["errors"])
    return data["data"]["user"]


def all_days(user, token, today):
    first_year = int(fetch(user, token)["createdAt"][:4])
    days = {}
    for year in range(first_year, today.year + 1):
        end = min(dt.date(year, 12, 31), today)
        u = fetch(user, token, f"{year}-01-01T00:00:00Z", f"{end}T23:59:59Z")
        for week in u["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in week["contributionDays"]:
                days[dt.date.fromisoformat(d["date"])] = d["contributionCount"]
    return days


def summarise(days, today):
    longest = run = 0
    for day in sorted(d for d in days if d <= today):
        run = run + 1 if days[day] else 0
        longest = max(longest, run)
    # a day that isn't over yet shouldn't break the current streak
    day = today if days.get(today) else today - dt.timedelta(1)
    current = 0
    while days.get(day):
        current += 1
        day -= dt.timedelta(1)
    year_ago = today - dt.timedelta(365)
    return {
        "Total contributions": sum(n for d, n in days.items() if d <= today),
        "Last 12 months": sum(n for d, n in days.items() if year_ago < d <= today),
        "Current streak": current,
        "Longest streak": longest,
    }


def svg(stats):
    cols = "".join(
        f'<text x="{90 + i * 180}" y="68" class="n">{value:,}</text>'
        f'<text x="{90 + i * 180}" y="100" class="l">{label}</text>'
        for i, (label, value) in enumerate(stats.items()))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="720" height="130" viewBox="0 0 720 130">'
            '<style>text{font-family:Segoe UI,Ubuntu,sans-serif;text-anchor:middle}'
            '.n{font-size:34px;font-weight:700;fill:#70a5fd}.l{font-size:14px;fill:#38bdae}</style>'
            f'<rect width="720" height="130" rx="8" fill="#1a1b27"/>{cols}</svg>')


if __name__ == "__main__":
    today = dt.datetime.now(dt.timezone.utc).date()
    days = all_days(os.environ["USERNAME"], os.environ["GITHUB_TOKEN"], today)
    with open("profile-stats.svg", "w") as f:
        f.write(svg(summarise(days, today)))
