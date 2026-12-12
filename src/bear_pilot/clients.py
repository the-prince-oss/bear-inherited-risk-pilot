"""Thin clients for deps.dev, the OpenSSF Scorecard API and OSV.

Every network call goes through a ``Fetcher`` so tests can stub it. A 404 is
returned as ``None`` ("the service answered: nothing there"). Anything else that
fails after retries raises ``FetchError``, so a transient outage is never
recorded as "no data" (see ossf/wg-bear#71).
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import quote

USER_AGENT = "bear-inherited-risk-pilot/0.1 (+https://github.com/the-prince-oss/bear-inherited-risk-pilot)"
DEPS_DEV = "https://api.deps.dev/v3"
SCORECARD = "https://api.securityscorecards.dev"
OSV = "https://api.osv.dev/v1"

OSV_ECOSYSTEM = {"pypi": "PyPI", "npm": "npm", "go": "Go"}


class FetchError(RuntimeError):
    """A request failed for a reason other than 404, after retries."""


class Fetcher:
    def __init__(self, retries: int = 4, backoff: float = 1.5, timeout: float = 30.0) -> None:
        self.retries = retries
        self.backoff = backoff
        self.timeout = timeout

    def _send(self, req: urllib.request.Request) -> Any:
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as exc:
                if exc.code == 404:
                    return None
                last = exc
                if exc.code not in (429, 500, 502, 503, 504):
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
                last = exc
            time.sleep(self.backoff**attempt)
        raise FetchError(f"{req.full_url}: {last}")

    def get(self, url: str) -> Any:
        return self._send(urllib.request.Request(url, headers={"User-Agent": USER_AGENT}))

    def post(self, url: str, body: dict[str, Any]) -> Any:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url, data=data, headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"}
        )
        return self._send(req)


# --------------------------------------------------------------------- deps.dev


def _pkg_url(system: str, name: str) -> str:
    return f"{DEPS_DEV}/systems/{system}/packages/{quote(name, safe='')}"


def default_version(f: Fetcher, system: str, name: str) -> str | None:
    data = f.get(_pkg_url(system, name))
    if not data or not data.get("versions"):
        return None
    for v in data["versions"]:
        if v.get("isDefault"):
            return v["versionKey"]["version"]
    return data["versions"][-1]["versionKey"]["version"]


def dependency_graph(f: Fetcher, system: str, name: str, version: str) -> dict[str, Any] | None:
    """Resolved graph: ``nodes`` (system/name/version/relation/errors) and ``edges`` (index pairs)."""
    data = f.get(f"{_pkg_url(system, name)}/versions/{quote(version, safe='')}:dependencies")
    if not data:
        return None
    nodes = []
    for n in data.get("nodes", []):
        vk = n["versionKey"]
        nodes.append(
            {
                "system": vk["system"].lower(),
                "name": vk["name"],
                "version": vk["version"],
                "relation": n.get("relation", "INDIRECT"),
                "errors": n.get("errors", []),
            }
        )
    edges = [[e["fromNode"], e["toNode"]] for e in data.get("edges", [])]
    return {"nodes": nodes, "edges": edges}


def normalize_repo(project_id: str) -> str | None:
    pid = project_id.strip().lower()
    if not pid.startswith("github.com/"):
        return None
    parts = pid.split("/")
    if len(parts) < 3 or not parts[1] or not parts[2]:
        return None
    repo = parts[2][:-4] if parts[2].endswith(".git") else parts[2]
    return f"github.com/{parts[1]}/{repo}"


def source_repo(f: Fetcher, system: str, name: str, version: str) -> str | None:
    """The GitHub repository deps.dev links to this version, or None."""
    data = f.get(f"{_pkg_url(system, name)}/versions/{quote(version, safe='')}")
    if not data:
        return None
    related = data.get("relatedProjects") or []
    ordered = sorted(related, key=lambda r: r.get("relationType") != "SOURCE_REPO")
    for r in ordered:
        repo = normalize_repo((r.get("projectKey") or {}).get("id", ""))
        if repo:
            return repo
    return None


# -------------------------------------------------------------------- scorecard


def scorecard(f: Fetcher, repo: str) -> dict[str, Any] | None:
    data = f.get(f"{SCORECARD}/projects/{repo}")
    if not data or data.get("score") is None:
        return None
    return {
        "score": float(data["score"]),
        "date": data.get("date"),
        "checks": {c["name"]: c["score"] for c in data.get("checks", []) if "name" in c},
    }


# -------------------------------------------------------------------------- OSV


def osv_version(system: str, version: str) -> str:
    return version[1:] if system == "go" and version.startswith("v") else version


def osv_batch(f: Fetcher, packages: list[tuple[str, str, str]]) -> list[list[str]]:
    """Advisory ids per ``(system, name, version)``; order matches the input."""
    out: list[list[str]] = []
    for i in range(0, len(packages), 500):
        chunk = packages[i : i + 500]
        queries = [
            {
                "package": {"name": name, "ecosystem": OSV_ECOSYSTEM[system]},
                "version": osv_version(system, version),
            }
            for system, name, version in chunk
        ]
        data = f.post(f"{OSV}/querybatch", {"queries": queries})
        results = (data or {}).get("results", [])
        if len(results) != len(chunk):
            raise FetchError("OSV querybatch returned a different number of results than queries")
        out.extend(sorted({v["id"] for v in r.get("vulns", [])}) for r in results)
    return out
