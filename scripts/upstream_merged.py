#!/usr/bin/env python3
"""Regenerate the 'Upstream, Merged' section of the profile README.

Queries the GitHub search API for merged PRs authored by Sun-Wukhan in
repositories he does not own, then rewrites the count badge and the
project table in README.md. Everything outside that section is left
byte-identical. Uses GH_TOKEN when available (GitHub Actions provides
it); falls back to unauthenticated search for local runs.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

USER = "Sun-Wukhan"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")

# Badge metadata for known projects: repo -> (label, colour, simple-icons logo or None).
# Known projects render first, in this order; any new repo is appended
# alphabetically with a generic badge so fresh merges show up on their own.
META = {
    "kubernetes-sigs/external-dns": ("external-dns", "326CE5", "kubernetes"),
    "argoproj/argo-cd": ("Argo CD", "EF7B4D", "argo"),
    "emissary-ingress/emissary": ("Emissary", "A8252F", None),
    "rclone/rclone": ("rclone", "3ABBF0", "rclone"),
    "prometheus/prometheus": ("Prometheus", "E6522C", "prometheus"),
    "prometheus-operator/prometheus-operator": ("Prometheus Operator", "E6522C", "prometheus"),
    "storybookjs/storybook": ("Storybook", "FF4785", "storybook"),
    "nrwl/nx": ("Nx", "143055", "nx"),
    "jaegertracing/jaeger": ("Jaeger", "66CFE3", "jaeger"),
    "expo/expo": ("Expo", "000020", "expo"),
    "scadastrangelove/awesome-ai-security-tools": ("AI Security Tools", "4B275F", None),
}
ORDER = list(META.keys())


def esc(text):
    return text.replace("-", "--").replace(" ", "_")


def fetch_merged():
    by_repo = {}
    page = 1
    while True:
        q = urllib.parse.quote(f"author:{USER} type:pr is:merged")
        url = f"https://api.github.com/search/issues?q={q}&per_page=100&page={page}"
        req = urllib.request.Request(
            url,
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "upstream-merged-script"},
        )
        token = os.environ.get("GH_TOKEN")
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.load(resp)
        for item in data["items"]:
            repo = item["repository_url"].split("repos/")[1]
            if repo.startswith(USER + "/"):
                continue
            by_repo.setdefault(repo, []).append(item["number"])
        if len(data["items"]) < 100:
            return by_repo
        page += 1


def build_table(by_repo):
    repos = [r for r in ORDER if r in by_repo] + sorted(
        r for r in by_repo if r not in META
    )
    lines = ["| Project | Merged PRs |", "| --- | --- |"]
    for repo in repos:
        numbers = sorted(by_repo[repo])
        label, colour, logo = META.get(repo, (repo.split("/")[1], "555555", None))
        badge = (
            f"https://img.shields.io/badge/{esc(label)}-{len(numbers)}_merged-{colour}"
            "?style=flat-square"
        )
        if logo:
            badge += f"&logo={logo}&logoColor=white"
        prs = " · ".join(
            f"[#{n}](https://github.com/{repo}/pull/{n})" for n in numbers
        )
        lines.append(f"| [![{label}]({badge})](https://github.com/{repo}) | {prs} |")
    return lines


def main():
    by_repo = fetch_merged()
    total = sum(len(v) for v in by_repo.values())
    with open(README) as fh:
        lines = fh.read().split("\n")
    out = []
    i = 0
    replaced = False
    while i < len(lines):
        line = lines[i]
        if "Upstream_PRs_merged-" in line:
            line = re.sub(
                r"Upstream_PRs_merged-\d+%2B",
                f"Upstream_PRs_merged-{total}%2B",
                line,
            )
        if line.strip() == "| Project | Merged PRs |":
            out.extend(build_table(by_repo))
            i += 1
            # Skip the old separator and rows.
            while i < len(lines) and lines[i].startswith("|"):
                i += 1
            replaced = True
            continue
        out.append(line)
        i += 1
    if not replaced:
        print("ERROR: merged PR table not found in README", file=sys.stderr)
        return 1
    with open(README, "w") as fh:
        fh.write("\n".join(out))
    print(f"upstream merged: {total} PRs across {len(by_repo)} repos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
