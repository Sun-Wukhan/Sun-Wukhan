#!/usr/bin/env python3
"""Feed Sifu, driven by GitHub issues.

Protocol: an issue whose title starts with `feed:` (or contains a fish
emoji) feeds Sifu one fish. State lives in sifu/state.json; the card is
rendered to assets/sifu.svg. Every handled issue gets a reply in
sifu/reply.md for the workflow to post before closing the issue.
Titles that start with `feed` but do not match the protocol get a short
usage reply and change nothing.

Run with --render to redraw the card from the current state (used when
seeding or repairing the card by hand).

Standard library only.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE_PATH = ROOT / "sifu" / "state.json"
CARD_PATH = ROOT / "assets" / "sifu.svg"
REPLY_PATH = ROOT / "sifu" / "reply.md"

BG = "#1a1b27"
TEXT = "#a9b1d6"
BRIGHT = "#c0caf5"
GREEN = "#9ece6a"
YELLOW = "#e0af68"
PURPLE = "#bb9af7"
CATFILL = "#9a7b4f"
TABBY = "#4a3826"
CREAM = "#f2ede4"
EYEGREEN = "#b5cc6a"
NOSE = "#b06a52"
EARPINK = "#cf8f76"
CATDARK = "#1a1b27"
BLUE = "#7aa2f7"
FONT = "sans-serif"
MONO = "ui-monospace, Menlo, Consolas, monospace"

# (minimum fish, status label, note)
TIERS = [
    (0, "Unfed", "A tragedy in progress."),
    (1, "Snack secured", "Morale improving."),
    (5, "Content", "The cluster runs smoother already."),
    (10, "Round", "Powerful. Slightly spherical."),
    (25, "Peak cat", "Performance reviews are all fish now."),
    (50, "Legendary", "Mostly fish at this point. Send help, or fish."),
]

MILESTONES = {1, 10, 25, 50, 100, 250, 500, 1000}


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def load_state():
    return json.loads(STATE_PATH.read_text(encoding="utf-8"))


def save_state(state):
    STATE_PATH.write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def tier_for(fish):
    label, note = TIERS[0][1], TIERS[0][2]
    for threshold, tier_label, tier_note in TIERS:
        if fish >= threshold:
            label, note = tier_label, tier_note
    return label, note


def fish_icon(x, y):
    return (
        f'<g transform="translate({x},{y})">'
        f'<path d="M0 0 C 10 -8, 26 -8, 34 0 C 26 8, 10 8, 0 0 Z" fill="{BLUE}"/>'
        f'<path d="M34 0 L47 -8 L47 8 Z" fill="{BLUE}"/>'
        f'<circle cx="9" cy="-1" r="1.8" fill="{BG}"/></g>'
    )


def sifu_mini():
    """Sifu as vector shapes, a mackerel tabby, centred near (78, 92)."""
    p = []
    p.append(f'<path d="M108 122 Q133 122 132 99" fill="none" stroke="{CATFILL}" stroke-width="6.5" stroke-linecap="round"/>')
    p.append(f'<path d="M132 99 L131 92" stroke="{TABBY}" stroke-width="6.5" stroke-linecap="round"/>')
    p.append(f'<path d="M48 128 L53 100 Q55 86 78 86 Q101 86 103 100 L108 128 Z" fill="{CATFILL}"/>')
    p.append(f'<path d="M59 96 Q57 106 59 118 M97 96 Q99 106 97 118" fill="none" stroke="{TABBY}" stroke-width="2.6" stroke-linecap="round" opacity="0.75"/>')
    p.append(f'<path d="M78 92 C69 98 68 112 78 123 C88 112 87 98 78 92 Z" fill="{CREAM}"/>')
    p.append(f'<polygon points="60,55 57,35 75,47" fill="{CATFILL}"/>')
    p.append(f'<polygon points="96,55 99,35 81,47" fill="{CATFILL}"/>')
    p.append(f'<polygon points="62,50 60,41 70,47" fill="{EARPINK}"/>')
    p.append(f'<polygon points="94,50 96,41 86,47" fill="{EARPINK}"/>')
    p.append(f'<circle cx="78" cy="67" r="22" fill="{CATFILL}"/>')
    p.append(f'<path d="M68 51 L69.5 58 M78 49.5 L78 57.5 M88 51 L86.5 58" stroke="{TABBY}" stroke-width="2.2" stroke-linecap="round" opacity="0.85"/>')
    p.append(f'<circle cx="70" cy="66" r="2.9" fill="{EYEGREEN}"/>')
    p.append(f'<circle cx="86" cy="66" r="2.9" fill="{EYEGREEN}"/>')
    p.append(f'<circle cx="70" cy="66" r="1.4" fill="{CATDARK}"/>')
    p.append(f'<circle cx="86" cy="66" r="1.4" fill="{CATDARK}"/>')
    p.append(f'<ellipse cx="78" cy="77" rx="9" ry="5.4" fill="{CREAM}"/>')
    p.append(f'<polygon points="78,71.5 75.4,74.9 80.6,74.9" fill="{NOSE}"/>')
    p.append(f'<path d="M56 72 L41 68 M57 78 L43 80 M100 72 L115 68 M99 78 L113 80" stroke="{CREAM}" stroke-width="1.6" stroke-linecap="round" opacity="0.9"/>')
    p.append(f'<ellipse cx="66" cy="128" rx="8.5" ry="4" fill="{CREAM}"/>')
    p.append(f'<ellipse cx="90" cy="128" rx="8.5" ry="4" fill="{CREAM}"/>')
    return "".join(p)


def render_card(state):
    fish = int(state.get("fish", 0))
    label, note = tier_for(fish)
    feeders = state.get("feeders") or {}
    top = sorted(feeders.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    W, H = 800, 168
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        f'<rect width="{W}" height="{H}" rx="8" fill="{BG}"/>',
        f'<text x="24" y="34" fill="{BRIGHT}" font-size="15" font-weight="bold" font-family="{FONT}">Feed Sifu</text>',
    ]
    parts.append(sifu_mini())
    if fish > 0:
        parts.append(fish_icon(140, 92))
    parts.append(
        f'<text x="196" y="86" fill="{GREEN}" font-size="30" font-weight="bold" font-family="{FONT}">{fish} fish</text>'
    )
    parts.append(
        f'<text x="196" y="114" fill="{TEXT}" font-size="12.5" font-family="{FONT}">Status: {esc(label)}. {esc(note)}</text>'
    )
    last_by = state.get("last_fed_by")
    if last_by:
        last_line = f"Last fed by @{last_by} on {state.get('last_fed_at', '')}"
    else:
        last_line = "Never fed. You could be the first."
    parts.append(
        f'<text x="24" y="148" fill="{TEXT}" font-size="10.5" font-family="{FONT}">{esc(last_line)}</text>'
    )
    if top:
        parts.append(
            f'<text x="560" y="52" fill="{BRIGHT}" font-size="11.5" font-weight="bold" font-family="{FONT}">Top feeders</text>'
        )
        ty = 74
        for user, count in top:
            parts.append(
                f'<text x="560" y="{ty}" fill="{TEXT}" font-size="11.5" font-family="{MONO}">@{esc(user)} &#183; {count}</text>'
            )
            ty += 19
    parts.append("</svg>")
    return "".join(parts)


def write_card(state):
    CARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    CARD_PATH.write_text(render_card(state), encoding="utf-8")


def write_reply(text):
    REPLY_PATH.write_text(text + "\n", encoding="utf-8")


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        state = load_state()
        write_card(state)
        print(f"Rendered {CARD_PATH} from state ({state.get('fish', 0)} fish)")
        return 0

    title = os.environ.get("ISSUE_TITLE", "")
    user = os.environ.get("ISSUE_USER", "someone")
    stripped = title.strip()
    is_feed = stripped.lower().startswith("feed:") or "\U0001F41F" in stripped
    if not is_feed:
        if stripped.lower().startswith("feed"):
            write_reply(
                "That title does not match the feeding protocol. To feed Sifu, "
                "open an issue titled exactly `feed: \U0001F41F`. He accepts fish "
                "only. No exceptions; he checked."
            )
        # Not a feeding issue: never touch state or the card.
        return 0

    state = load_state()
    state["fish"] = int(state.get("fish", 0)) + 1
    feeders = state.setdefault("feeders", {})
    feeders[user] = int(feeders.get(user, 0)) + 1
    state["last_fed_by"] = user
    state["last_fed_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    save_state(state)
    write_card(state)

    label, note = tier_for(state["fish"])
    reply = (
        f"\U0001F41F Fish accepted from @{user}. "
        f"Sifu has now eaten {state['fish']} fish.\n\nStatus: {label}. {note}"
    )
    if state["fish"] in MILESTONES:
        reply += f"\n\nMilestone: {state['fish']} fish. The feeder board on the profile has been updated."
    write_reply(reply)
    return 0


if __name__ == "__main__":
    sys.exit(main())
