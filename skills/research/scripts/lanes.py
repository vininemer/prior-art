"""Search lanes for pa.py: Exa search with per-lane presets, plus GitHub and Hacker News signals.

Exa needs an API key in EXA_API_KEY (on Windows the user-level variable is read too,
so a key saved with setx works before the shell restarts). GitHub repo health comes
from `gh api` when it is installed, else the public API. Hacker News points come from
the keyless Algolia API. Standard library only.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from urllib.parse import quote, urlsplit

# Each lane searches where its kind of answer lives. Code hosts and registries for
# libraries and open-source systems; forums and issue trackers for practitioner talk.
# products and build search the open web. No lane filters by date by default: Exa has
# no publish date for most forum pages, and a one-year filter returned zero Hacker News
# threads where the unfiltered search returned seven on-topic ones. Thread dates come
# from the Hacker News enrichment instead.
CODE_HOSTS = ["github.com", "gitlab.com", "codeberg.org", "sr.ht"]
REGISTRIES = ["npmjs.com", "pypi.org", "crates.io", "pkg.go.dev", "rubygems.org",
              "packagist.org", "nuget.org", "hex.pm", "central.sonatype.com"]
FORUMS = ["news.ycombinator.com", "reddit.com", "lobste.rs", "github.com",
          "stackoverflow.com", "discuss.python.org", "users.rust-lang.org"]
LANE_PRESETS = {
    "libraries": {"include_domains": CODE_HOSTS + REGISTRIES},
    "oss": {"include_domains": CODE_HOSTS},
    "products": {},
    "build": {},
    "discussion": {"include_domains": FORUMS},
}
SINCE_DAYS = {"day": 1, "week": 7, "month": 31, "year": 365}
MAX_RESULTS = 10
ENRICH_LIMIT = 10
TIMEOUT = 60
EXA_URL = "https://api.exa.ai"

# Exa returns no relevance score, so results are kept by how many of the query's words
# their title and highlights contain. In testing, the discussion lane returned Hacker
# News hiring threads that share one tech word with the query; they fall under this.
MIN_OVERLAP = 0.34
NOISE_URL = re.compile(r"github\.com/[^/]+/[^/]+/commit/")  # commit pages match by message, rarely discuss
NOISE_TITLE = re.compile(r"^(ask hn: )?(who is hiring|who wants to be hired|freelancer\? seeking)", re.I)
STOPWORDS = set("""a an and are as at be best by can com do does for from how i in is it of on or
the to vs what when which with without you your x my our open source tool tools library
alternative alternatives experience production using use""".split())

GITHUB_REPO_RE = re.compile(r"^/([\w.-]+)/([\w.-]+)(?:/(?:tree|blob|releases|wiki)(?:/.*)?)?/?$")
GITHUB_NOT_OWNERS = {"topics", "orgs", "search", "collections", "marketplace", "sponsors", "features", "about"}
HN_ITEM_RE = re.compile(r"[?&]id=(\d+)")


class LaneError(RuntimeError):
    pass


def exa_key() -> str | None:
    key = os.environ.get("EXA_API_KEY")
    if not key and sys.platform == "win32":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                key = winreg.QueryValueEx(k, "EXA_API_KEY")[0]
        except OSError:
            key = None
    return (key or "").strip() or None


def _exa(path: str, body: dict) -> dict:
    key = exa_key()
    if not key:
        raise LaneError("EXA_API_KEY is not set. Create a key at https://dashboard.exa.ai/api-keys "
                        "and save it as the EXA_API_KEY environment variable")
    req = urllib.request.Request(EXA_URL + path, data=json.dumps(body).encode("utf-8"), headers={
        "x-api-key": key, "Content-Type": "application/json", "User-Agent": "state-of-the-art-research"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:  # noqa: S310 - fixed https host
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise LaneError(f"Exa {path} failed (HTTP {e.code}): {e.read().decode('utf-8', 'replace')[:300]}") from e
    except (urllib.error.URLError, TimeoutError) as e:
        raise LaneError(f"Exa {path} unreachable: {e}") from e


def _since(days: int) -> str:
    return (_dt.date.today() - _dt.timedelta(days=days)).isoformat() + "T00:00:00.000Z"


def exa_search(query: str, lane: str, *, max_results: int = MAX_RESULTS, time_range: str | None = None,
               include_domains: list[str] | None = None, exclude_domains: list[str] | None = None,
               category: str | None = None) -> dict:
    preset = LANE_PRESETS[lane]
    body = {"query": query, "type": "auto", "numResults": max_results, "contents": {"highlights": True}}
    domains = include_domains if include_domains is not None else preset.get("include_domains")
    if domains:
        body["includeDomains"] = domains
    if exclude_domains:
        body["excludeDomains"] = exclude_domains
    days = SINCE_DAYS.get(time_range) if time_range else preset.get("since_days")
    if days and time_range != "any":
        body["startPublishedDate"] = _since(days)
    if category:
        body["category"] = category
    return _exa("/search", body)


def exa_similar(url: str, lane: str, *, max_results: int = MAX_RESULTS,
                include_domains: list[str] | None = None) -> dict:
    body = {"url": url, "numResults": max_results, "contents": {"highlights": True}}
    domains = include_domains if include_domains is not None else LANE_PRESETS[lane].get("include_domains")
    if domains:
        body["includeDomains"] = domains
    return _exa("/findSimilar", body)


def exa_contents(url: str) -> dict:
    data = _exa("/contents", {"urls": [url], "text": True})
    results = [r for r in data.get("results") or [] if r.get("text")]
    if not results:
        raise LaneError(f"Exa returned no text for {url}: {(data.get('statuses') or [])[:1]}")
    return results[0]


def _tokens(text: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9][a-z0-9.+#-]*", text.lower()) if len(t) > 2 and t not in STOPWORDS}


def overlap(query: str, text: str) -> float:
    """Share of the query's content words that appear in text (1.0 when the query has none)."""
    q = _tokens(query)
    return len(q & _tokens(text)) / len(q) if q else 1.0


def github_repo(url: str) -> str | None:
    """owner/repo for a repository's own pages (root, files, releases, wiki).

    None for issues and pull requests (they discuss a project; the project may be any
    repo) and for GitHub's own listing pages (topics, search, orgs).
    """
    parts = urlsplit(url if "://" in url else "https://" + url)
    if parts.netloc.lower().removeprefix("www.") != "github.com":
        return None
    m = GITHUB_REPO_RE.match(parts.path)
    if not m or m.group(1).lower() in GITHUB_NOT_OWNERS:
        return None
    return f"{m.group(1)}/{m.group(2).removesuffix('.git')}"


def hn_item(url: str) -> str | None:
    parts = urlsplit(url)
    if parts.netloc.lower() != "news.ycombinator.com":
        return None
    m = HN_ITEM_RE.search("?" + parts.query)
    return m.group(1) if m else None


def _get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "state-of-the-art-research", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310 - fixed https hosts below
        return json.loads(r.read().decode("utf-8"))


def _github_api(path: str):
    """GET a GitHub API path through `gh api` when installed (no 60/hour limit), else the public API."""
    gh = shutil.which("gh")
    try:
        if gh:
            p = subprocess.run([gh, "api", path], capture_output=True, text=True, encoding="utf-8", timeout=30)
            if p.returncode != 0:
                raise LaneError((p.stderr or "gh api failed").strip()[:200])
            return json.loads(p.stdout)
        return _get_json("https://api.github.com/" + path)
    except LaneError:
        raise
    except Exception as e:  # network, rate limit, bad JSON
        raise LaneError(f"GitHub API: {e}"[:200]) from e


def _health(data: dict) -> dict:
    return {
        "stars": data.get("stargazers_count"),
        "pushed": (data.get("pushed_at") or "")[:10],
        "license": (data.get("license") or {}).get("spdx_id") or "none",
        "archived": data.get("archived"),
        "open_issues": data.get("open_issues_count"),
        "fork": data.get("fork"),
        "description": (data.get("description") or "")[:160],
    }


def github_health(repo: str) -> dict:
    try:
        return _health(_github_api(f"repos/{repo}"))
    except LaneError as e:  # health is a signal, not a requirement
        return {"error": str(e)[:120]}


def _repo_item(data: dict, relation: str) -> dict:
    return {
        "url": data.get("html_url") or f"https://github.com/{data.get('full_name')}",
        "title": data.get("full_name") or "",
        "published": (data.get("created_at") or "")[:10],
        "snippet": (data.get("description") or "")[:300],
        "repo": data.get("full_name") or "",
        "relation": relation,
        "health": _health(data),
    }


def find_variants(name: str, repo: str | None = None, host: str | None = None,
                  max_results: int = MAX_RESULTS) -> dict:
    """Versions of a named tool: repositories that name it (ports, adaptations) and forks of its repo.

    A port to another host is usually a new repository, not a GitHub fork, so the name search
    matters more than the fork list. With --host, repositories naming both come first.
    """
    items: dict[str, dict] = {}
    queries = ([f"{name} {host}"] if host else []) + [name]
    for q in queries:
        path = f"search/repositories?q={quote(q + ' in:name,description,readme')}&sort=stars&per_page={max_results}"
        for r in _github_api(path).get("items") or []:
            if r.get("full_name") and r["full_name"] != repo:
                items.setdefault(r["full_name"], _repo_item(r, f"names '{q}'"))
    if repo:
        forks = _github_api(f"repos/{repo}/forks?sort=stargazers&per_page=100") or []
        # A fork's pushed_at starts at its parent's last push, before the fork existed;
        # a later push means someone changed it.
        changed = [f for f in forks if (f.get("pushed_at") or "") > (f.get("created_at") or "")]
        changed.sort(key=lambda f: (f.get("stargazers_count") or 0, f.get("pushed_at") or ""), reverse=True)
        for f in changed[:max_results]:
            items.setdefault(f["full_name"], _repo_item(f, f"fork of {repo}, changed after forking"))
        unchanged = len(forks) - len(changed)
    else:
        unchanged = 0
    results = list(items.values())
    return {
        "query": " | ".join(queries) + (f" | forks of {repo}" if repo else ""),
        "lane": "oss",
        "similar_to": None,
        "results": results,
        "dropped": [{"url": "", "why": f"{unchanged} forks with no push after forking"}] if unchanged else [],
        "repos": [r["repo"] for r in results],
        "cost_usd": None,
    }


def hn_signal(item_id: str) -> dict:
    try:
        data = _get_json(f"https://hn.algolia.com/api/v1/items/{item_id}")
    except Exception as e:
        return {"error": str(e)[:120]}
    return {
        "type": data.get("type"),
        "points": data.get("points"),
        "replies": len(data.get("children") or []),
        "date": (data.get("created_at") or "")[:10],
    }


def run_search(query: str, lane: str, *, similar_to: str | None = None, enrich: bool = True, **kw) -> dict:
    """Search one lane (or find pages like a URL), drop off-topic results, attach repo health and HN points."""
    if similar_to:
        data = exa_similar(similar_to, lane, max_results=kw.get("max_results", MAX_RESULTS),
                           include_domains=kw.get("include_domains"))
    else:
        data = exa_search(query, lane, **kw)
    kept, dropped = [], []
    for r in data.get("results") or []:
        highlights = " ".join(r.get("highlights") or [])
        item = {
            "url": r.get("url", ""),
            "title": (r.get("title") or "")[:160],
            "published": (r.get("publishedDate") or "")[:10],
            "snippet": re.sub(r"\s+", " ", highlights)[:700],
        }
        if NOISE_TITLE.search(item["title"]):
            dropped.append({"url": item["url"], "why": "recurring hiring thread"})
        elif NOISE_URL.search(item["url"]):
            dropped.append({"url": item["url"], "why": "commit page"})
        elif not similar_to and overlap(query, item["title"] + " " + highlights) < MIN_OVERLAP:
            dropped.append({"url": item["url"], "why": "shares too few words with the query"})
        else:
            kept.append(item)
    repos = []
    budget = ENRICH_LIMIT if enrich else 0
    for item in kept:
        repo = github_repo(item["url"])
        if repo:
            item["repo"] = repo
            if repo not in repos:
                repos.append(repo)
            if budget > 0:
                item["health"] = github_health(repo)
                budget -= 1
        hn = hn_item(item["url"])
        if hn and budget > 0:
            item["hn"] = hn_signal(hn)
            item["published"] = item["published"] or item["hn"].get("date") or ""
            budget -= 1
    return {
        "query": query,
        "lane": lane,
        "similar_to": similar_to,
        "results": kept,
        "dropped": dropped,
        "repos": repos,
        "cost_usd": (data.get("costDollars") or {}).get("total"),
    }
