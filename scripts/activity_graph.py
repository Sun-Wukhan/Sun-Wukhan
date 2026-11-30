#!/usr/bin/env python3
"""Self-hosted GitHub activity graph for the Sun-Wukhan profile.

Replaces the third-party github-readme-activity-graph Vercel service,
which died with HTTP 402 (DEPLOYMENT_DISABLED) in Nov 2026 — the same
fate as the trophy service before it. This script needs no token and
no third-party service: it reads the public contributions calendar
HTML GitHub serves for the profile and renders an SVG area chart of
the last ~6 months of daily contribution counts.

Run: python3 scripts/activity_graph.py [output.svg]
Used by .github/workflows/activity-graph.yml on a daily schedule.
"""
import html as html_mod
import re
import sys
import urllib.request
from datetime import date

USER = "Sun-Wukhan"
DAYS = 183
OUT = sys.argv[1] if len(sys.argv) > 1 else "assets/activity-graph.svg"

W, H = 800, 240
PAD_L, PAD_R, PAD_T, PAD_B = 36, 12, 14, 24
BG = "#1a1b27"
GRID = "#2a2b3d"
LINE = "#bf91f3"
TEXT = "#a9b1d6"


def fetch_days():
    req = urllib.request.Request(
        f"https://github.com/users/{USER}/contributions",
        headers={"User-Agent": "k67-profile-activity-graph"},
    )
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    cells = {}
    for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})" id="(contribution-day-component-[\d-]+)"', page):
        cells[m.group(2)] = m.group(1)
    tips = {}
    for m in re.finditer(r'for="(contribution-day-component-[\d-]+)"[^>]*>([^<]+)</tool-tip>', page):
        text = html_mod.unescape(m.group(2))
        cm = re.match(r"(\d+) contribution", text)
        tips[m.group(1)] = int(cm.group(1)) if cm else 0
    days = sorted((d, tips.get(cid, 0)) for cid, d in cells.items())
    if len(days) < 30:
        raise SystemExit(f"parsed only {len(days)} days — page format changed?")
    return days[-DAYS:]


def render(days):
    iw = W - PAD_L - PAD_R
    ih = H - PAD_T - PAD_B
    peak = max(c for _, c in days) or 1
    step = iw / (len(days) - 1)
    pts = []
    for i, (_, c) in enumerate(days):
        x = PAD_L + i * step
        y = PAD_T + ih - (c / peak) * ih
        pts.append((x, y))
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = f"{PAD_L},{PAD_T + ih} " + line + f" {PAD_L + iw:.1f},{PAD_T + ih}"
    total = sum(c for _, c in days)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs><linearGradient id=\"ag\" x1=\"0\" y1=\"0\" x2=\"0\" y2=\"1\">"
        f'<stop offset="0%" stop-color="{LINE}" stop-opacity="0.35"/>'
        f'<stop offset="100%" stop-color="{LINE}" stop-opacity="0"/>'
        "</linearGradient></defs>",
        f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
    ]
    # horizontal gridlines at 0 / peak/2 / peak
    for frac, lab in ((0.0, "0"), (0.5, str(round(peak / 2))), (1.0, str(peak))):
        y = PAD_T + ih - frac * ih
        parts.append(f'<line x1="{PAD_L}" y1="{y:.1f}" x2="{PAD_L + iw}" y2="{y:.1f}" stroke="{GRID}" stroke-width="1"/>')
        parts.append(f'<text x="{PAD_L - 6}" y="{y + 3:.1f}" fill="{TEXT}" font-size="9" text-anchor="end" font-family="sans-serif">{lab}</text>')
    parts.append(f'<polygon points="{area}" fill="url(#ag)"/>')
    parts.append(f'<polyline points="{line}" fill="none" stroke="{LINE}" stroke-width="2"/>')
    # month labels along the bottom, first day of each month in range
    seen = set()
    for i, (d, _) in enumerate(days):
        ym = d[:7]
        if d.endswith("-01") or (i == 0):
            if ym not in seen:
                seen.add(ym)
                x = PAD_L + i * step
                parts.append(f'<text x="{x:.1f}" y="{H - 8}" fill="{TEXT}" font-size="9" font-family="sans-serif">{d[:7]}</text>')
    parts.append(f'<text x="{PAD_L + iw}" y="{PAD_T + 2}" fill="{TEXT}" font-size="10" text-anchor="end" font-family="sans-serif">{total} contributions · last {len(days)} days</text>')
    parts.append("</svg>")
    return "".join(parts)


if __name__ == "__main__":
    svg = render(fetch_days())
    with open(OUT, "w") as f:
        f.write(svg)
    print(f"wrote {OUT} ({len(svg)} bytes)")
