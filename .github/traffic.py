"""Weekly archive of who visits, clones and downloads Tymbal (GitHub keeps traffic for 14 days only).

    GH_TOKEN=...  TRAFFIC_TOKEN=...  python .github/traffic.py <archive folder>

GH_TOKEN (the workflow's own token) reads public numbers: stars, forks, release downloads.
TRAFFIC_TOKEN (a fine-grained token with "Administration: read" on this repository) reads views, clones,
referrers and popular pages; without it those are skipped and the rest is still saved.
Daily rows are merged by date, so overlapping runs never double-count and never leave gaps.
"""
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

REPO = os.environ.get("REPO", "sagistiki/tymbal")


def api(path, token):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}",
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "tymbal-traffic",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def load(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def merge_days(old, new_rows):
    """Daily rows keyed by date; a later run's number for the same day replaces the earlier one."""
    by_day = {row["day"]: row for row in old}
    for row in new_rows:
        by_day[row["timestamp"][:10]] = {"day": row["timestamp"][:10], "count": row["count"], "uniques": row["uniques"]}
    return [by_day[d] for d in sorted(by_day)]


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    public, private = os.environ.get("GH_TOKEN", ""), os.environ.get("TRAFFIC_TOKEN", "")
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    repo = api("", public)
    releases = api("/releases?per_page=100", public)
    downloads = {f"{r['tag_name']}/{a['name']}": a["download_count"] for r in releases for a in r.get("assets", [])}
    snap = {"day": today, "stars": repo["stargazers_count"], "forks": repo["forks_count"],
            "watchers": repo["subscribers_count"], "release_downloads": downloads,
            "release_downloads_total": sum(downloads.values())}

    have_traffic = False
    if private:
        try:
            for kind in ("views", "clones"):
                f = out / f"{kind}.json"
                f.write_text(json.dumps(merge_days(load(f, []), api(f"/traffic/{kind}", private)[kind]), indent=1) + "\n")
            snap["referrers_14d"] = api("/traffic/popular/referrers", private)
            snap["pages_14d"] = [{"path": p["path"], "count": p["count"], "uniques": p["uniques"]}
                                 for p in api("/traffic/popular/paths", private)]
            have_traffic = True
        except urllib.error.HTTPError as e:
            print(f"traffic not readable ({e.code}): check that TRAFFIC_TOKEN has Administration: read on {REPO}")

    snaps = [s for s in load(out / "weekly.json", []) if s["day"] != today] + [snap]
    (out / "weekly.json").write_text(json.dumps(snaps, ensure_ascii=False, indent=1) + "\n")

    views, clones = load(out / "views.json", []), load(out / "clones.json", [])
    lines = ["# Tymbal traffic", "", f"Updated {today}. Kept here because GitHub forgets traffic after 14 days.", "",
             "| | Total so far |", "|---|---|",
             f"| Page views of the repository | {sum(r['count'] for r in views)} |",
             f"| Clones (plugin installs, `npx skills add`, `pip install git+...` and git clones) | {sum(r['count'] for r in clones)} |",
             f"| Release downloads (the site's Download button) | {snap['release_downloads_total']} |",
             f"| Stars | {snap['stars']} |", ""]
    if not have_traffic:
        lines += ["Views and clones are not being collected yet: add the `TRAFFIC_TOKEN` secret.", ""]
    if snap.get("referrers_14d"):
        lines += ["## Where visitors came from (last 14 days)", "", "| Site | Views | Unique |", "|---|---|---|"]
        lines += [f"| {r['referrer']} | {r['count']} | {r['uniques']} |" for r in snap["referrers_14d"]] + [""]
    lines += ["## Week by week", "", "| Day | Stars | Release downloads |", "|---|---|---|"]
    lines += [f"| {s['day']} | {s['stars']} | {s['release_downloads_total']} |" for s in snaps]
    (out / "README.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:9]))


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "traffic"))
