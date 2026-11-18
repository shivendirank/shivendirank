"""Fetch the contribution calendar and featured-repo metadata into data/profile.json.

Uses the GitHub GraphQL API with GH_TOKEN or GITHUB_TOKEN from the environment.
Standard library only, so the GitHub Action needs no pip install.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from config import FEATURED, LOGIN  # noqa: E402

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(privacy: PUBLIC, ownerAffiliations: OWNER) { totalCount }
  }
}
"""

REPO_FIELDS = "stargazerCount pushedAt primaryLanguage { name color } url"


def graphql(query, variables, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": "bearer " + token, "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = json.load(resp)
    if body.get("errors"):
        raise SystemExit("GraphQL error: %s" % body["errors"])
    return body["data"]


def main():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GH_TOKEN or GITHUB_TOKEN")

    user = graphql(QUERY, {"login": LOGIN}, token)["user"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [
        {"date": d["date"], "count": d["contributionCount"]}
        for w in cal["weeks"]
        for d in w["contributionDays"]
    ]

    parts = []
    for i, repo in enumerate(FEATURED):
        parts.append('r%d: repository(owner: "%s", name: "%s") { %s }' % (i, LOGIN, repo["repo"], REPO_FIELDS))
    repos_raw = graphql("query { %s }" % " ".join(parts), {}, token)
    repos = {}
    for i, repo in enumerate(FEATURED):
        r = repos_raw.get("r%d" % i) or {}
        lang = r.get("primaryLanguage") or {}
        repos[repo["repo"]] = {
            "stars": r.get("stargazerCount", 0),
            "pushed_at": r.get("pushedAt"),
            "language": lang.get("name"),
            "language_color": lang.get("color"),
            "url": r.get("url"),
        }

    out = {
        "login": LOGIN,
        "total": cal["totalContributions"],
        "public_repos": user["repositories"]["totalCount"],
        "days": days,
        "repos": repos,
    }
    path = ROOT / "data" / "profile.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=1) + "\n")
    print("wrote %s: %d contributions, %d days" % (path.name, out["total"], len(days)))


if __name__ == "__main__":
    main()
