#!/usr/bin/env python3
"""Navid's own profile display cards — no third-party card services.

Generates four SVGs in assets/ from live GitHub data:
  skyline.svg     Toronto Contribution Skyline (weekly buildings + CN Tower peak)
  cluster.svg     Sifu's Cluster (recent repos as pods, with Sifu's verdict)
  merge-wall.svg  The Merge Wall (most recently merged PRs + total)
  scoreboard.svg  High Score (merged / open / reviews / issues / streak)

Data: the public contributions calendar (no token) + the GitHub
search API (uses GH_TOKEN/GITHUB_TOKEN when present, e.g. in Actions).
Run: python3 scripts/profile_cards.py
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from activity_graph import fetch_days  # noqa: E402

USER = "Sun-Wukhan"
BG = "#1a1b27"
PANEL = "#24283b"
GRID = "#2a2b3d"
TEXT = "#a9b1d6"
BRIGHT = "#c0caf5"
GREEN = "#9ece6a"
YELLOW = "#e0af68"
PURPLE = "#bb9af7"
BLUE = "#7aa2f7"
PINK = "#f7768e"
FONT = "sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def search(query, per_page=1, sort=None):
    q = urllib.parse.quote(query)
    url = f"https://api.github.com/search/issues?q={q}&per_page={per_page}"
    if sort:
        url += f"&sort={sort}&order=desc"
    req = urllib.request.Request(url, headers={"User-Agent": "profile-cards", "Accept": "application/vnd.github+json"})
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", f"Bearer {tok}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def days_ago(iso):
    then = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return max(0, (datetime.now(timezone.utc) - then).days)


def streaks(days):
    cur = 0
    for _, c in reversed(days):
        if c > 0:
            cur += 1
        elif cur == 0:
            continue  # today may not have contributions yet
        else:
            break
    return cur


# ---------------- Skyline ----------------
def skyline(days):
    W, H, base = 800, 260, 214
    weeks = []
    tail = days[-182:]
    for i in range(0, len(tail), 7):
        chunk = tail[i:i + 7]
        weeks.append(sum(c for _, c in chunk))
    peak_day, peak_count = max(days[-182:], key=lambda kv: kv[1])
    peak_week = max(range(len(weeks)), key=lambda i: weeks[i])
    peak = max(weeks) or 1
    x0, bw, gap = 46, 24, 4.2
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
             f'<text x="24" y="30" fill="{BRIGHT}" font-size="15" font-weight="bold" font-family="{FONT}">Toronto Contribution Skyline</text>',
             f'<text x="24" y="50" fill="{TEXT}" font-size="11" font-family="{FONT}">{sum(weeks)} contributions · last {len(weeks)} weeks · one building per week</text>']
    for i, w in enumerate(weeks):
        x = x0 + i * (bw + gap)
        h = 12 + (w / peak) * 138
        y = base - h
        parts.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{bw}" height="{h:.0f}" fill="{PANEL}" stroke="{GRID}"/>')
        # lit windows: deterministic pattern, denser for busier weeks
        rows = int(h // 14)
        for r in range(rows):
            for cidx in range(3):
                if (i * 31 + r * 7 + cidx * 13) % 10 < 3 + (w / peak) * 5:
                    wx = x + 4 + cidx * 7
                    wy = y + 5 + r * 14
                    parts.append(f'<rect x="{wx:.0f}" y="{wy:.0f}" width="4" height="6" fill="{YELLOW}" opacity="0.85"/>')
        if i == peak_week:
            tx = x + bw / 2
            parts.append(f'<line x1="{tx:.0f}" y1="{y:.0f}" x2="{tx:.0f}" y2="{y - 34:.0f}" stroke="{PURPLE}" stroke-width="2"/>')
            parts.append(f'<circle cx="{tx:.0f}" cy="{y - 16:.0f}" r="7" fill="none" stroke="{PURPLE}" stroke-width="2"/>')
            parts.append(f'<text x="{tx - 12:.0f}" y="{y - 42:.0f}" fill="{PURPLE}" font-size="10.5" text-anchor="end" font-family="{FONT}">CN Tower · peak day {peak_count} · {peak_day[5:]}</text>')
    parts.append(f'<line x1="24" y1="{base}" x2="{W - 24}" y2="{base}" stroke="{GRID}" stroke-width="2"/>')
    parts.append(f'<text x="24" y="{H - 14}" fill="{TEXT}" font-size="10" font-family="{FONT}">The taller the week, the more shipped.</text>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------- Sifu's Cluster ----------------
def cluster(items):
    repos = {}
    for it in items:
        repo = it["repository_url"].rsplit("/repos/", 1)[-1]
        if repo not in repos or it["updated_at"] > repos[repo]:
            repos[repo] = it["updated_at"]
    pods = sorted(repos.items(), key=lambda kv: kv[1], reverse=True)[:7]
    running = sum(1 for _, u in pods if days_ago(u) <= 7)
    quiet = len(pods) - running
    W, H = 800, 308
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
             f'<text x="24" y="30" fill="{BRIGHT}" font-size="15" font-weight="bold" font-family="{FONT}">Sifu&#8217;s Cluster</text>',
             f'<text x="24" y="50" fill="{TEXT}" font-size="10.5" font-family="{FONT}">namespace: github.com/{USER} · watched by the cat</text>']
    y = 76
    for repo, upd in pods:
        ago = days_ago(upd)
        if ago <= 7:
            st, col = "Running", GREEN
        elif ago <= 30:
            st, col = "Idle", YELLOW
        else:
            st, col = "Pending", TEXT
        when = "today" if ago == 0 else f"{ago}d ago"
        parts.append(f'<circle cx="34" cy="{y - 4}" r="5" fill="{col}"/>')
        parts.append(f'<text x="50" y="{y}" fill="{BRIGHT}" font-size="12.5" font-family="{MONO}">{esc(repo)}</text>')
        parts.append(f'<text x="455" y="{y}" fill="{col}" font-size="12" font-family="{MONO}">{st}</text>')
        parts.append(f'<text x="540" y="{y}" fill="{TEXT}" font-size="11" font-family="{MONO}">active {when}</text>')
        y += 28
    verdict = "All pods purring." if quiet == 0 else f"{running} of {len(pods)} repos active this week."
    sub = "Nothing needs a human. A rare configuration." if quiet == 0 else "The rest are napping, not broken."
    cat = ["/\\_/\\", "( o.o )", " > ^ <"]
    cx, cy = 690, 62
    for i, line in enumerate(cat):
        parts.append(f'<text x="{cx}" y="{cy + i * 16}" fill="{PURPLE}" font-size="14" font-family="{MONO}">{esc(line)}</text>')
    parts.append(f'<rect x="470" y="252" width="306" height="46" rx="8" fill="{PANEL}" stroke="{GRID}"/>')
    parts.append(f'<text x="484" y="272" fill="{BRIGHT}" font-size="11.5" font-family="{FONT}">Sifu says: {esc(verdict)}</text>')
    parts.append(f'<text x="484" y="288" fill="{TEXT}" font-size="11" font-family="{FONT}">{esc(sub)}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------- Merge Wall ----------------
def merge_wall(total, items):
    tiles = []
    for it in items:
        repo = it["repository_url"].rsplit("/repos/", 1)[-1]
        merged = (it.get("pull_request") or {}).get("merged_at") or it["updated_at"]
        tiles.append((repo, it["number"], merged[:10]))
    tiles = tiles[:12]
    W = 800
    rows = (len(tiles) + 3) // 4
    H = 64 + rows * 62 + 10
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
             f'<text x="24" y="32" fill="{BRIGHT}" font-size="15" font-weight="bold" font-family="{FONT}">The Merge Wall</text>',
             f'<text x="{W - 24}" y="32" fill="{GREEN}" font-size="13" text-anchor="end" font-family="{FONT}">{total} merged PRs and counting</text>']
    for i, (repo, num, date) in enumerate(tiles):
        x = 24 + (i % 4) * 190
        y = 52 + (i // 4) * 62
        owner, name = repo.split("/", 1) if "/" in repo else ("", repo)
        parts.append(f'<rect x="{x}" y="{y}" width="178" height="52" rx="6" fill="{PANEL}" stroke="{GRID}"/>')
        tl = ' textLength="112" lengthAdjust="spacingAndGlyphs"' if len(name) > 16 else ''
        parts.append(f'<text x="{x + 10}" y="{y + 20}" fill="{BRIGHT}" font-size="11" font-weight="bold" font-family="{MONO}"{tl}>{esc(name)[:20]}</text>')
        parts.append(f'<text x="{x + 10}" y="{y + 38}" fill="{TEXT}" font-size="10" font-family="{MONO}">{esc(owner)[:16]}</text>')
        parts.append(f'<text x="{x + 168}" y="{y + 20}" fill="{GREEN}" font-size="11.5" text-anchor="end" font-family="{MONO}">#{num}</text>')
        parts.append(f'<text x="{x + 168}" y="{y + 38}" fill="{TEXT}" font-size="10" text-anchor="end" font-family="{MONO}">{date[5:]}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ---------------- High Score ----------------
def scoreboard(stats):
    W, H = 800, 132
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" rx="8" fill="#16161e"/>',
             f'<text x="{W // 2}" y="30" fill="{YELLOW}" font-size="15" font-weight="bold" text-anchor="middle" font-family="{MONO}">&#9733; HIGH SCORE &#9733;</text>']
    cols = [("MERGED", stats["merged"], GREEN), ("OPEN PRS", stats["open"], BLUE),
            ("REVIEWS", stats["reviews"], PURPLE), ("ISSUES", stats["issues"], PINK),
            ("STREAK", f'{stats["streak"]}d', YELLOW)]
    for i, (label, val, col) in enumerate(cols):
        x = 80 + i * 160
        parts.append(f'<text x="{x}" y="72" fill="{col}" font-size="26" font-weight="bold" text-anchor="middle" font-family="{MONO}">{val}</text>')
        parts.append(f'<text x="{x}" y="96" fill="{TEXT}" font-size="10.5" text-anchor="middle" font-family="{MONO}">{label}</text>')
    parts.append(f'<rect x="{W // 2 - 6}" y="106" width="12" height="14" fill="{GREEN}"><animate attributeName="opacity" values="1;0;1" dur="1.2s" repeatCount="indefinite"/></rect>')
    parts.append("</svg>")
    return "".join(parts)


def main():
    days = fetch_days()
    merged = search(f"author:{USER} type:pr is:merged", per_page=12, sort="updated")
    open_ = search(f"author:{USER} type:pr is:open", per_page=1)
    reviews = search(f"reviewed-by:{USER} type:pr", per_page=1)
    issues = search(f"author:{USER} type:issue", per_page=1)
    recent = search(f"author:{USER} type:pr", per_page=30, sort="updated")
    out = {
        "skyline.svg": skyline(days),
        "cluster.svg": cluster(recent["items"]),
        "merge-wall.svg": merge_wall(merged["total_count"], merged["items"]),
        "scoreboard.svg": scoreboard({
            "merged": merged["total_count"], "open": open_["total_count"],
            "reviews": reviews["total_count"], "issues": issues["total_count"],
            "streak": streaks(days)}),
    }
    os.makedirs("assets", exist_ok=True)
    for name, svg in out.items():
        with open(f"assets/{name}", "w") as f:
            f.write(svg)
        print(f"wrote assets/{name} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
