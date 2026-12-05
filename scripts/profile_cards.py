#!/usr/bin/env python3
"""Navid's own profile display cards — no third-party card services.

Generates four SVGs in assets/ from live GitHub data:
  skyline.svg     Toronto Contribution Skyline (weekly buildings + CN Tower peak)
  cluster.svg     Sifu's Cluster (recent repos as pods, with Sifu's verdict)
  merge-wall.svg  The Merge Wall (most recently merged PRs + total)
  scoreboard.svg  High Score (merged / open / reviews / issues / streak)
  outfit.svg      Sifu's Outfit of the Day (Toronto forecast, via Open-Meteo)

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


# ---------------- Sifu's Outfit of the Day ----------------
FORECAST_URL = (
    "https://api.open-meteo.com/v1/forecast"
    "?latitude=43.6532&longitude=-79.3832"
    "&daily=temperature_2m_max,temperature_2m_min,weather_code"
    "&timezone=America%2FToronto&forecast_days=1"
)

CONDITIONS = {
    0: "Clear", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Drizzle", 53: "Drizzle", 55: "Drizzle",
    56: "Freezing drizzle", 57: "Freezing drizzle", 61: "Rain", 63: "Rain",
    65: "Rain", 66: "Freezing rain", 67: "Freezing rain", 71: "Snow",
    73: "Snow", 75: "Snow", 77: "Snow", 80: "Rain showers",
    81: "Rain showers", 82: "Rain showers", 85: "Snow showers",
    86: "Snow showers", 95: "Thunderstorm", 96: "Thunderstorm",
    99: "Thunderstorm",
}

RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82}
SNOW_CODES = {71, 73, 75, 77, 85, 86}


def fetch_forecast():
    req = urllib.request.Request(FORECAST_URL, headers={"User-Agent": "profile-cards"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    d = data["daily"]
    return (float(d["temperature_2m_max"][0]),
            float(d["temperature_2m_min"][0]),
            int(d["weather_code"][0]))


def pick_outfit(high, code):
    """Return (art key, outfit label, note) for today's forecast."""
    if code in (95, 96, 99):
        return ("loaf", "Indoor loaf mode",
                "Thunderstorm over Toronto. Sifu reviewed the forecast and declined to participate.")
    if code in RAIN_CODES:
        return ("umbrella", "Umbrella deployed",
                "Rain in Toronto. The umbrella is Sifu's. You may share it if he approves.")
    if code in SNOW_CODES:
        return ("tuque_scarf", "Tuque, scarf, full parka",
                "Snow today. Sifu is dressed like a tiny expedition.")
    if high <= -8:
        return ("parka", "Parka, tuque, scarf, regret",
                "Dangerously cold. Sifu's review of winter: one star.")
    if high <= 0:
        return ("tuque_scarf", "Tuque and a heavy coat",
                "Below zero in Toronto. The tuque is load-bearing.")
    if high <= 7:
        return ("scarf", "Scarf and jacket",
                "Cold enough to justify the scarf. Sifu checked twice.")
    if high <= 13:
        return ("hoodie", "Hoodie weather",
                "Peak hoodie conditions. Sifu is in his element.")
    if high <= 19:
        return ("collar", "Light jacket, collar out",
                "Mild in Toronto. The black and yellow collar is on display.")
    if high <= 25:
        return ("collar", "Tee shirt and the black and yellow collar",
                "Warm today. Collar out, supervision on.")
    return ("shades", "Shades on, collar out",
            "Heat wave rules: shade, water, zero urgency.")


CATFILL = "#9a7b4f"
CATDARK = "#1a1b27"
TABBY = "#4a3826"
CREAM = "#f2ede4"
EYEGREEN = "#b5cc6a"
NOSE = "#b06a52"
EARPINK = "#cf8f76"


def sifu_cat(eyes="dot"):
    """Sifu sitting, front view, centred near (672, 100). A mackerel tabby:
    tawny brown coat, dark stripes, white bib and paws, green eyes."""
    p = []
    # tail, curled up the right side, ringed with a dark tip
    p.append(f'<path d="M704 140 Q738 140 736 112" fill="none" stroke="{CATFILL}" stroke-width="8" stroke-linecap="round"/>')
    p.append(f'<path d="M724 134 L732 128 M733 122 L739 118" stroke="{TABBY}" stroke-width="3" stroke-linecap="round"/>')
    p.append(f'<path d="M736 112 L735 104" stroke="{TABBY}" stroke-width="8" stroke-linecap="round"/>')
    # body
    p.append(f'<path d="M634 152 L641 112 Q644 94 672 94 Q700 94 703 112 L710 152 Z" fill="{CATFILL}"/>')
    # mackerel stripes down both sides of the body
    p.append(f'<path d="M650 106 Q647 120 650 134 M694 106 Q697 120 694 134 M643 118 Q641 128 643 140 M701 118 Q703 128 701 140" fill="none" stroke="{TABBY}" stroke-width="3" stroke-linecap="round" opacity="0.75"/>')
    # white bib
    p.append(f'<path d="M672 100 C660 108 658 128 672 143 C686 128 684 108 672 100 Z" fill="{CREAM}"/>')
    # ears
    p.append(f'<polygon points="651,60 647,33 670,49" fill="{CATFILL}"/>')
    p.append(f'<polygon points="693,60 697,33 674,49" fill="{CATFILL}"/>')
    p.append(f'<polygon points="653,54 651,41 664,49" fill="{EARPINK}"/>')
    p.append(f'<polygon points="691,54 693,41 680,49" fill="{EARPINK}"/>')
    # head
    p.append(f'<circle cx="672" cy="76" r="27" fill="{CATFILL}"/>')
    # the tabby M on the forehead
    p.append(f'<path d="M659 57 L661 66 M672 55 L672 65 M685 57 L683 66" stroke="{TABBY}" stroke-width="2.6" stroke-linecap="round" opacity="0.85"/>')
    # cheek stripes
    p.append(f'<path d="M648 84 L657 86 M649 91 L657 91 M696 84 L687 86 M695 91 L687 91" stroke="{TABBY}" stroke-width="2.2" stroke-linecap="round" opacity="0.7"/>')
    # white muzzle and chin
    p.append(f'<ellipse cx="672" cy="88" rx="11" ry="6.5" fill="{CREAM}"/>')
    # face
    if eyes == "squint":
        p.append(f'<path d="M656 76 L668 76 M676 76 L688 76" stroke="{CATDARK}" stroke-width="2.6" stroke-linecap="round"/>')
    elif eyes == "closed":
        p.append(f'<path d="M656 75 Q662 79 668 75 M676 75 Q682 79 688 75" fill="none" stroke="{CATDARK}" stroke-width="2.4" stroke-linecap="round"/>')
    else:
        p.append(f'<circle cx="662" cy="75" r="3.6" fill="{EYEGREEN}"/>')
        p.append(f'<circle cx="682" cy="75" r="3.6" fill="{EYEGREEN}"/>')
        p.append(f'<circle cx="662" cy="75" r="1.7" fill="{CATDARK}"/>')
        p.append(f'<circle cx="682" cy="75" r="1.7" fill="{CATDARK}"/>')
    p.append(f'<polygon points="672,81 668.6,85.4 675.4,85.4" fill="{NOSE}"/>')
    p.append(f'<path d="M672 85.4 Q672 89 667 89.4 M672 85.4 Q672 89 677 89.4" fill="none" stroke="{CATDARK}" stroke-width="1.7" stroke-linecap="round"/>')
    # whiskers, white like his
    p.append(f'<path d="M644 82 L624 77 M645 88 L626 90 M700 82 L720 77 M699 88 L718 90" stroke="{CREAM}" stroke-width="1.8" stroke-linecap="round" opacity="0.9"/>')
    # white paws
    p.append(f'<ellipse cx="657" cy="152" rx="10" ry="4.6" fill="{CREAM}"/>')
    p.append(f'<ellipse cx="687" cy="152" rx="10" ry="4.6" fill="{CREAM}"/>')
    return "".join(p)


def acc_umbrella():
    p = []
    # rain dashes
    for x, y in [(588, 44), (574, 74), (756, 40), (764, 72), (606, 96), (742, 98)]:
        p.append(f'<line x1="{x}" y1="{y}" x2="{x - 5}" y2="{y + 11}" stroke="{BLUE}" stroke-width="2.4" stroke-linecap="round" opacity="0.65"/>')
    # pole, behind the cat, with its hook showing at the right paw
    p.append(f'<path d="M672 16 L672 128 Q672 140 660 138" fill="none" stroke="{YELLOW}" stroke-width="3.4" stroke-linecap="round"/>')
    # canopy: dome with a scalloped hem
    p.append(f'<path d="M596 62 A76 54 0 0 1 748 62 Q738.5 52 729 62 Q719.5 52 710 62 Q700.5 52 691 62 Q681.5 52 672 62 Q662.5 52 653 62 Q643.5 52 634 62 Q624.5 52 615 62 Q605.5 52 596 62 Z" fill="{BLUE}"/>')
    p.append(f'<circle cx="672" cy="13" r="3.6" fill="{YELLOW}"/>')
    return "".join(p)


def acc_tuque():
    p = []
    p.append(f'<path d="M645 58 A27 25 0 0 1 699 58 L699 50 L645 50 Z" fill="{BLUE}"/>')
    p.append(f'<rect x="643" y="52" width="58" height="10" rx="5" fill="{BLUE}"/>')
    p.append(f'<circle cx="672" cy="27" r="7" fill="{YELLOW}"/>')
    return "".join(p)


def acc_scarf():
    p = []
    p.append(f'<rect x="639" y="97" width="66" height="13" rx="6.5" fill="{PINK}"/>')
    p.append(f'<rect x="688" y="104" width="12" height="27" rx="4" fill="{PINK}"/>')
    p.append(f'<path d="M691 131 L691 136 M697 131 L697 136" stroke="{PINK}" stroke-width="2.2" stroke-linecap="round"/>')
    return "".join(p)


def acc_hoodie():
    p = []
    p.append(f'<circle cx="672" cy="74" r="36" fill="{YELLOW}"/>')
    p.append(f'<path d="M664 100 L661 112 M680 100 L683 112" stroke="{YELLOW}" stroke-width="3" stroke-linecap="round"/>')
    return "".join(p)


def acc_collar():
    p = []
    p.append(f'<rect x="646" y="95" width="52" height="10" rx="5" fill="#2a2b3d" stroke="{YELLOW}" stroke-width="1.6"/>')
    p.append(f'<circle cx="672" cy="109" r="4.6" fill="{YELLOW}"/>')
    return "".join(p)


def acc_shades():
    p = []
    p.append(f'<path d="M648 68 L638 58 M696 68 L706 58" stroke="{CATDARK}" stroke-width="3" stroke-linecap="round"/>')
    p.append(f'<rect x="645" y="65" width="23" height="15" rx="5" fill="{CATDARK}"/>')
    p.append(f'<rect x="676" y="65" width="23" height="15" rx="5" fill="{CATDARK}"/>')
    p.append(f'<path d="M668 70 L676 70" stroke="{CATDARK}" stroke-width="3"/>')
    return "".join(p)


def sifu_loaf():
    p = []
    p.append(f'<rect x="604" y="106" width="136" height="42" rx="19" fill="{CATFILL}"/>')
    # mackerel stripes across the loaf's back
    p.append(f'<path d="M664 108 L664 120 M688 108 L688 121 M712 109 L711 120" stroke="{TABBY}" stroke-width="3.4" stroke-linecap="round" opacity="0.75"/>')
    p.append(f'<polygon points="614,96 612,76 632,88" fill="{CATFILL}"/>')
    p.append(f'<polygon points="640,92 646,73 656,90" fill="{CATFILL}"/>')
    p.append(f'<polygon points="617,91 616,82 627,88" fill="{EARPINK}"/>')
    p.append(f'<circle cx="630" cy="104" r="21" fill="{CATFILL}"/>')
    p.append(f'<path d="M620 88 L621 95 M631 86 L631 94" stroke="{TABBY}" stroke-width="2.2" stroke-linecap="round" opacity="0.85"/>')
    p.append(f'<path d="M616 103 Q621 107 626 103 M634 103 Q639 107 644 103" fill="none" stroke="{CATDARK}" stroke-width="2.2" stroke-linecap="round"/>')
    p.append(f'<ellipse cx="630" cy="112" rx="8" ry="4.6" fill="{CREAM}"/>')
    p.append(f'<polygon points="630,110 627.4,113.2 632.6,113.2" fill="{NOSE}"/>')
    p.append(f'<path d="M610 112 L598 109 M611 118 L600 119" stroke="{CREAM}" stroke-width="1.8" stroke-linecap="round" opacity="0.9"/>')
    # one white front paw tucked out
    p.append(f'<ellipse cx="664" cy="148" rx="11" ry="4.6" fill="{CREAM}"/>')
    # tail wrapped along the front, dark tip
    p.append(f'<path d="M700 148 Q736 146 740 128" fill="none" stroke="{CATFILL}" stroke-width="7" stroke-linecap="round"/>')
    p.append(f'<path d="M740 128 L742 121" stroke="{TABBY}" stroke-width="7" stroke-linecap="round"/>')
    p.append(f'<text x="706" y="88" fill="{PURPLE}" font-size="13" font-family="{FONT}">z</text>')
    p.append(f'<text x="722" y="68" fill="{PURPLE}" font-size="18" font-family="{FONT}">z</text>')
    return "".join(p)


def sifu_art(key):
    if key == "loaf":
        return sifu_loaf()
    if key == "umbrella":
        return acc_umbrella() + sifu_cat()
    if key == "tuque_scarf":
        return sifu_cat() + acc_tuque() + acc_scarf()
    if key == "parka":
        return sifu_cat(eyes="squint") + acc_tuque() + acc_scarf()
    if key == "scarf":
        return sifu_cat() + acc_scarf()
    if key == "hoodie":
        return acc_hoodie() + sifu_cat()
    if key == "collar":
        return sifu_cat() + acc_collar()
    if key == "shades":
        return sifu_cat() + acc_collar() + acc_shades()
    return sifu_cat()


def outfit(high, low, code):
    key, label, note = pick_outfit(high, code)
    condition = CONDITIONS.get(code, "Unknown")
    W, H = 800, 168
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
             f'<text x="24" y="34" fill="{BRIGHT}" font-size="15" font-weight="bold" font-family="{FONT}">Sifu&#8217;s Outfit of the Day</text>',
             f'<text x="24" y="62" fill="{TEXT}" font-size="12.5" font-family="{FONT}">Toronto today: high {high:.0f}&#176;C &#183; low {low:.0f}&#176;C &#183; {esc(condition)}</text>',
             f'<text x="24" y="92" fill="{YELLOW}" font-size="13.5" font-weight="bold" font-family="{FONT}">Sifu wears: {esc(label)}</text>',
             f'<text x="24" y="116" fill="{TEXT}" font-size="11.5" font-family="{FONT}">{esc(note)}</text>',
             f'<text x="24" y="148" fill="{TEXT}" font-size="10" font-family="{FONT}">Picked from the morning forecast. The cat does not negotiate.</text>',
             sifu_art(key),
             "</svg>"]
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
    try:
        hi, lo, code = fetch_forecast()
        out["outfit.svg"] = outfit(hi, lo, code)
    except Exception as exc:  # a forecast outage must not kill the other cards
        print(f"outfit card skipped: {exc}")
    os.makedirs("assets", exist_ok=True)
    for name, svg in out.items():
        with open(f"assets/{name}", "w") as f:
            f.write(svg)
        print(f"wrote assets/{name} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
