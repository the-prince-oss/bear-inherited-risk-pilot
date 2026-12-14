"""Thin clients for deps.dev, the OpenSSF Scorecard API and OSV.

Every network call goes through a ``Fetcher`` so tests can stub it. A 404 is
returned as ``None`` ("the service answered: nothing there"). Anything else that
fails after retries raises ``FetchError``, so a transient outage is never
recorded as "no data" (see ossf/wg-bear#71).
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any
from urllib.parse import quote

USER_AGENT = "bear-inherited-risk-pilot/0.1 (+https://github.com/the-prince-oss/bear-inherited-risk-pilot)"
DEPS_DEV = "https://api.deps.dev/v3"
SCORECARD = "https://api.securityscorecards.dev"
OSV = "https://api.osv.dev/v1"
GITHUB_API = "https://api.github.com"

OSV_ECOSYSTEM = {"pypi": "PyPI", "npm": "npm", "go": "Go"}


class FetchError(RuntimeError):
    """A request failed for a reason other than 404, after retries."""

    def __init__(
        self,
        message: str,
        *,
        code: int | None = None,
        rate_limited: bool = False,
        response_body: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.rate_limited = rate_limited
        self.response_body = response_body


class Fetcher:
    def __init__(self, retries: int = 4, backoff: float = 1.5, timeout: float = 30.0) -> None:
        self.retries = retries
        self.backoff = backoff
        self.timeout = timeout

    def _send_raw(
        self,
        req: urllib.request.Request,
        *,
        retry_codes: tuple[int, ...] = (429, 500, 502, 503, 504),
    ) -> tuple[int, Any, str | None]:
        last: Exception | None = None
        last_code: int | None = None
        last_rate_limited = False
        last_body: str | None = None
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    return getattr(resp, "status", 200), json.loads(resp.read().decode("utf-8")), None
            except urllib.error.HTTPError as exc:
                body_text = exc.read().decode("utf-8", errors="replace").strip()[:500]
                if exc.code == 404:
                    return 404, None, body_text or None
                last = exc
                last_code = exc.code
                last_body = body_text or None
                remaining = exc.headers.get("X-RateLimit-Remaining") if exc.headers else None
                last_rate_limited = exc.code == 429 or (exc.code == 403 and remaining == "0")
                if exc.code not in retry_codes:
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
                last = exc
                last_code = None
                last_rate_limited = False
                last_body = None
            if attempt < self.retries:
                time.sleep(self.backoff**attempt)
        raise FetchError(
            f"{req.full_url}: {last}",
            code=last_code,
            rate_limited=last_rate_limited,
            response_body=last_body,
        )

    def _send(
        self,
        req: urllib.request.Request,
        *,
        retry_codes: tuple[int, ...] = (429, 500, 502, 503, 504),
    ) -> Any:
        return self._send_raw(req, retry_codes=retry_codes)[1]

    def get_with_status(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        retry_codes: tuple[int, ...] = (429, 500, 502, 503, 504),
    ) -> tuple[int, Any, str | None]:
        merged_headers = {"User-Agent": USER_AGENT, **(headers or {})}
        return self._send_raw(urllib.request.Request(url, headers=merged_headers), retry_codes=retry_codes)

    def request(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        retry_codes: tuple[int, ...] = (429, 500, 502, 503, 504),
    ) -> Any:
        merged_headers = {"User-Agent": USER_AGENT, **(headers or {})}
        return self._send(urllib.request.Request(url, headers=merged_headers), retry_codes=retry_codes)

    def get(self, url: str) -> Any:
        return self.request(url)

    def post(self, url: str, body: dict[str, Any]) -> Any:
        data = json.dumps(body).encode("utf-8")
        req = urllib.request.Request(
            url, data=data, headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"}
        )
        return self._send(req)


# --------------------------------------------------------------------- deps.dev


def _pkg_url(system: str, name: str) -> str:
    return f"{DEPS_DEV}/systems/{system}/packages/{quote(name, safe='')}"


def package_url(system: str, name: str) -> str:
    return _pkg_url(system, name)


def default_version(f: Fetcher, system: str, name: str) -> str | None:
    data = f.get(_pkg_url(system, name))
    if not data or not data.get("versions"):
        return None
    for v in data["versions"]:
        if v.get("isDefault"):
            return v["versionKey"]["version"]
    return data["versions"][-1]["versionKey"]["version"]


def _parse_dependency_graph(data: dict[str, Any]) -> dict[str, Any]:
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


def dependency_graph(f: Fetcher, system: str, name: str, version: str) -> dict[str, Any] | None:
    """Resolved graph: ``nodes`` (system/name/version/relation/errors) and ``edges`` (index pairs)."""
    graph, _ = dependency_graph_with_status(f, system, name, version)
    return graph


def dependency_graph_with_status(
    f: Fetcher, system: str, name: str, version: str
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Return ``(graph, None)`` on success or ``(None, diagnostic)`` when empty/404."""
    endpoint = f"{_pkg_url(system, name)}/versions/{quote(version, safe='')}:dependencies"
    if hasattr(f, "get_with_status"):
        status, data, body = f.get_with_status(endpoint)
    else:
        data = f.get(endpoint)
        status = 200 if data is not None else 404
        body = None
        if data is None and hasattr(f, "not_found_bodies"):
            raw_body = f.not_found_bodies.get(endpoint)
            body = raw_body[:500] if isinstance(raw_body, str) else None
    if not data:
        return None, {"endpoint": endpoint, "http_status": status, "response_body": body}
    return _parse_dependency_graph(data), None


def parse_github_repo(project_id: str) -> tuple[str, str] | None:
    """Return ``(canonical_lowercase, raw_cased)`` for a GitHub project ID, or ``None``."""
    pid = project_id.strip()
    if not pid.lower().startswith("github.com/"):
        return None
    parts = pid.split("/")
    if len(parts) != 3 or not parts[1] or not parts[2]:
        return None
    owner = parts[1]
    repo = parts[2][:-4] if parts[2].lower().endswith(".git") else parts[2]
    if not repo:
        return None
    raw = f"github.com/{owner}/{repo}"
    return raw.lower(), raw


def normalize_repo(project_id: str) -> str | None:
    parsed = parse_github_repo(project_id)
    return parsed[0] if parsed else None


def source_repo_pair(f: Fetcher, system: str, name: str, version: str) -> tuple[str, str] | None:
    """Return ``(canonical_lowercase, raw_cased)`` for the GitHub repository deps.dev links to this version."""
    data = f.get(f"{_pkg_url(system, name)}/versions/{quote(version, safe='')}")
    if not data:
        return None
    related = data.get("relatedProjects") or []
    ordered = sorted(related, key=lambda r: r.get("relationType") != "SOURCE_REPO")
    for r in ordered:
        parsed = parse_github_repo((r.get("projectKey") or {}).get("id", ""))
        if parsed:
            return parsed
    return None


def source_repo(f: Fetcher, system: str, name: str, version: str) -> str | None:
    """The canonical lowercase GitHub repository deps.dev links to this version, or None."""
    parsed = source_repo_pair(f, system, name, version)
    return parsed[0] if parsed else None


# ----------------------------------------------------------------------- GitHub


def resolve_github_token(token: str | None = None) -> str:
    raw = token if token is not None else (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "")
    return raw.strip()


def github_repo_info(f: Fetcher, canonical_repo: str, token: str | None = None) -> dict[str, Any]:
    """Resolve canonical GitHub ``full_name`` and relation without overwriting the deps.dev key."""
    parsed = parse_github_repo(canonical_repo)
    if not parsed:
        return {
            "github_api_status": "error",
            "github_full_name": None,
            "identity_relation": "unknown",
            "github_error": "invalid_canonical_repo",
        }
    canonical = parsed[0]
    resolved_token = resolve_github_token(token)
    if not resolved_token:
        return {
            "github_api_status": "skipped_no_token",
            "github_full_name": None,
            "identity_relation": "unknown",
        }

    owner_repo = canonical.removeprefix("github.com/")
    url = f"{GITHUB_API}/repos/{owner_repo}"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {resolved_token}",
    }
    try:
        if hasattr(f, "request"):
            data = f.request(url, headers=headers, retry_codes=(500, 502, 503, 504))
        else:
            data = f.get(url)
    except FetchError as exc:
        if exc.rate_limited or exc.code == 429:
            return {
                "github_api_status": "rate_limited",
                "github_full_name": None,
                "identity_relation": "unknown",
                "github_error": str(exc)[:200],
            }
        if exc.code == 403:
            return {
                "github_api_status": "forbidden",
                "github_full_name": None,
                "identity_relation": "unknown",
                "github_error": str(exc)[:200],
            }
        return {
            "github_api_status": "error",
            "github_full_name": None,
            "identity_relation": "unknown",
            "github_error": str(exc)[:200],
        }

    if data is None:
        return {
            "github_api_status": "not_found",
            "github_full_name": None,
            "identity_relation": "unknown",
        }

    full_name = data.get("full_name") if isinstance(data, dict) else None
    parsed_fn = parse_github_repo(f"github.com/{full_name}") if isinstance(full_name, str) else None
    if not parsed_fn or parsed_fn[1].removeprefix("github.com/") != full_name:
        return {
            "github_api_status": "error",
            "github_full_name": None,
            "identity_relation": "unknown",
            "github_error": "invalid_full_name",
        }

    fn_canon, fn_raw = parsed_fn
    if fn_raw == canonical:
        relation = "unchanged"
    elif fn_canon == canonical:
        relation = "casing_only"
    else:
        relation = "transferred"
    return {
        "github_api_status": "ok",
        "github_full_name": fn_raw,
        "identity_relation": relation,
    }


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
