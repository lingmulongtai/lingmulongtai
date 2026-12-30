#!/usr/bin/env python3
"""
Fetch live public metadata for the curated profile projects into
data/projects.json so every card on README.md reflects real GitHub data:
stars, forks, primary language, language breakdown, topics, homepage,
description, and last push date.

Standard library only. Run daily by .github/workflows/update-profile-art.yml.

    python scripts/fetch_repos.py
    GITHUB_TOKEN=... python scripts/fetch_repos.py
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

from term import ROOT, USER

OUT_PATH = os.path.join(ROOT, "data", "projects.json")
TOKEN = os.environ.get("GITHUB_TOKEN")
API = "https://api.github.com"

# Curated slots keep each card's visual metaphor matched to the right project,
# while every displayed number, description, language, and timestamp comes from GitHub.
FEATURED = {
    "repo": "InstaFrame",
    "cta_label": "Visit website",
}

CARDS = [
    {
        "repo": "Keylume",
        "theme": "waveform",
        "headline": [
            "Reactive MIDI lighting",
            "and physical-modeling piano",
            "for Launchkey MK4 61.",
        ],
    },
    {
        "repo": "OceanFPV",
        "theme": "stats",
    },
    {
        "repo": "Takibi",
        "theme": "matrix",
        "matrix_lines": ["TAKIBI", "WEBGL2"],
    },
    {
        "repo": "AeroGrid-3D",
        "theme": "orbit",
    },
]

MORE = [
    {"repo": "KUAS-reception", "use_repo_link": True},
    {"repo": "GlassCode", "use_repo_link": True},
    {"repo": "CodexBar-android", "use_repo_link": False},
    {"repo": "VZone", "use_repo_link": True},
    {"repo": "KUAS-Photography-Club", "use_repo_link": False},
    {"repo": "DimToOff-windows", "use_repo_link": True},
]


def warn(msg):
    print(f"::warning::{msg}", file=sys.stderr)


def api_get(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USER}-profile-readme/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(f"{API}{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_homepage(url, use_repo_link=False):
    if use_repo_link or not url:
        return ""
    url = url.strip()
    if url.startswith(("https://", "http://")):
        return url
    return ""


def fetch_repo_entry(spec, fallback=None, include_languages=False):
    name = spec["repo"]
    try:
        r = api_get(f"/repos/{USER}/{name}")
        langs = []
        if include_languages:
            try:
                lang_map = api_get(f"/repos/{USER}/{name}/languages")
                langs = [k for k, _ in sorted(lang_map.items(), key=lambda kv: -kv[1])[:4]]
            except Exception as e:  # noqa: BLE001
                warn(f"languages {name}: {e}")
        if not langs and r.get("language"):
            langs = [r["language"]]

        entry = {
            **spec,
            "name": r["name"],
            "description": (r.get("description") or "").strip(),
            "language": r.get("language") or "",
            "languages": langs,
            "topics": list(r.get("topics") or [])[:4],
            "stars": int(r.get("stargazers_count") or 0),
            "forks": int(r.get("forks_count") or 0),
            "pushed_at": r.get("pushed_at") or "",
            "homepage": clean_homepage(r.get("homepage"), spec.get("use_repo_link", False)),
            "html_url": r["html_url"],
        }
        return entry
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
        warn(f"repo {name}: {e}")
        if fallback:
            return {**fallback, **spec}
        return None


def fetch_profile(fallback_profile):
    profile = dict(fallback_profile or {})
    profile.setdefault("login", USER)
    profile.setdefault("display_name", "Ryuta")
    profile.setdefault("bio", "Studying Engineering in Japan")
    profile.setdefault("location", "Kyoto, Japan")
    profile.setdefault("blog", "")
    profile.setdefault("followers", 0)
    profile.setdefault("public_repos", 0)
    profile.setdefault("x_url", "")
    try:
        u = api_get(f"/users/{USER}")
        profile["login"] = u.get("login") or USER
        profile["display_name"] = (u.get("name") or USER).strip().split()[0]
        profile["bio"] = (u.get("bio") or profile["bio"]).strip()
        profile["location"] = (u.get("location") or profile["location"]).strip()
        blog = clean_homepage(u.get("blog"))
        if blog:
            profile["blog"] = blog
        profile["followers"] = int(u.get("followers") or 0)
        profile["public_repos"] = int(u.get("public_repos") or 0)
    except Exception as e:  # noqa: BLE001
        warn(f"profile {USER}: {e}")

    try:
        socials = api_get(f"/users/{USER}/social_accounts")
        for acc in socials:
            if acc.get("provider") == "twitter" and acc.get("url"):
                profile["x_url"] = acc["url"].strip()
                break
    except Exception as e:  # noqa: BLE001
        warn(f"social_accounts {USER}: {e}")
    return profile


def load_existing():
    if not os.path.exists(OUT_PATH):
        return {}
    try:
        with open(OUT_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return {}


def main():
    existing = load_existing()
    prev_map = {}
    if existing.get("featured"):
        prev_map[existing["featured"]["repo"]] = existing["featured"]
    for group in ("cards", "more"):
        for item in existing.get(group, []):
            prev_map[item["repo"]] = item

    profile = fetch_profile(existing.get("profile"))
    featured = fetch_repo_entry(FEATURED, fallback=prev_map.get(FEATURED["repo"]), include_languages=True)
    cards = [
        e for spec in CARDS
        if (e := fetch_repo_entry(spec, fallback=prev_map.get(spec["repo"]))) is not None
    ]
    more = [
        e for spec in MORE
        if (e := fetch_repo_entry(spec, fallback=prev_map.get(spec["repo"]))) is not None
    ]

    if not featured or len(cards) != len(CARDS):
        sys.exit("failed to assemble required project metadata")

    total_stars = 0
    try:
        repos = api_get(f"/users/{USER}/repos?per_page=100&type=owner")
        total_stars = sum(int(r.get("stargazers_count") or 0) for r in repos if not r.get("private"))
    except Exception as e:  # noqa: BLE001
        warn(f"total_stars: {e}")
        total_stars = int(existing.get("total_stars") or 0)

    out = {
        "username": USER,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "profile": profile,
        "total_stars": total_stars,
        "featured": featured,
        "cards": cards,
        "more": more,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(f"wrote data/projects.json ({1 + len(cards) + len(more)} repos, {total_stars} stars)")


if __name__ == "__main__":
    main()
