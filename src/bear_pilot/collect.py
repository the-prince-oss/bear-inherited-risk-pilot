"""Collect a replayable snapshot: dependency graphs, source repos, Scorecard, OSV."""

from __future__ import annotations

import datetime as dt
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable

from . import __version__, clients
from .clients import FetchError, Fetcher

SNAPSHOT_SCHEMA = 1


def pkg_key(system: str, name: str, version: str) -> str:
    return f"{system}:{name}@{version}"


def _depths(n_nodes: int, edges: list[list[int]]) -> list[int | None]:
    adj: dict[int, list[int]] = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
    depth: list[int | None] = [None] * n_nodes
    if n_nodes:
        depth[0] = 0
    queue = deque([0] if n_nodes else [])
    while queue:
        cur = queue.popleft()
        for nxt in adj.get(cur, []):
            if depth[nxt] is None:
                depth[nxt] = (depth[cur] or 0) + 1
                queue.append(nxt)
    return depth


def _pmap(fn: Callable[[Any], Any], items: list[Any], workers: int) -> list[Any]:
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fn, items))


def collect_snapshot(
    fetcher: Fetcher,
    roots: list[tuple[str, str]],
    workers: int = 8,
    log: Callable[[str], None] | None = None,
    now: dt.datetime | None = None,
    github_token: str | None = None,
) -> dict[str, Any]:
    log = log or (lambda _m: None)
    stamp = (now or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ")

    root_entries: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for system, name in roots:
        try:
            version = clients.default_version(fetcher, system, name)
            graph = clients.dependency_graph(fetcher, system, name, version) if version else None
        except FetchError as exc:
            skipped.append({"system": system, "name": name, "reason": f"fetch error: {exc}"})
            continue
        if not version or not graph or not graph["nodes"]:
            skipped.append({"system": system, "name": name, "reason": "no resolved dependency graph"})
            continue
        depths = _depths(len(graph["nodes"]), graph["edges"])
        keys = [pkg_key(n["system"], n["name"], n["version"]) for n in graph["nodes"]]
        root_entries.append(
            {
                "id": keys[0],
                "system": system,
                "name": name,
                "version": version,
                "nodes": [
                    {
                        "key": keys[i],
                        "relation": n["relation"],
                        "depth": depths[i],
                        "errors": len(n["errors"]),
                    }
                    for i, n in enumerate(graph["nodes"])
                ],
                "edges": [[keys[a], keys[b]] for a, b in graph["edges"]],
            }
        )
        log(f"graph  {keys[0]}: {len(keys)} nodes")

    unique: dict[str, tuple[str, str, str]] = {}
    for r in root_entries:
        for n in r["nodes"]:
            system, rest = n["key"].split(":", 1)
            name, version = rest.rsplit("@", 1)
            unique[n["key"]] = (system, name, version)
    keys = sorted(unique)
    log(f"{len(keys)} unique package versions across {len(root_entries)} roots")

    def meta(key: str) -> dict[str, Any]:
        system, name, version = unique[key]
        try:
            pair = clients.source_repo_pair(fetcher, system, name, version)
        except FetchError as exc:
            return {"repo": None, "raw_repo": None, "repo_status": "error", "repo_error": str(exc)[:200]}
        if not pair:
            return {"repo": None, "raw_repo": None, "repo_status": "none"}
        canonical, raw = pair
        return {"repo": canonical, "raw_repo": raw, "repo_status": "ok"}

    packages: dict[str, dict[str, Any]] = dict(zip(keys, _pmap(meta, keys, workers)))

    repo_candidates: dict[str, set[str]] = {}
    for p in packages.values():
        canonical = p["repo"]
        if not canonical:
            continue
        candidates = repo_candidates.setdefault(canonical, set())
        raw = p.get("raw_repo")
        parsed = clients.parse_github_repo(raw) if isinstance(raw, str) else None
        if parsed and parsed[0] == canonical:
            candidates.add(parsed[1])
        else:
            candidates.add(canonical)

    repos = sorted(repo_candidates)
    # Prefer mixed-case raw_repo deterministically when multiple package versions share one canonical repo.
    deps_lookup_repos = [
        min(repo_candidates[c], key=lambda cand: (cand == c, cand))
        for c in repos
    ]
    log(f"{len(repos)} unique GitHub repositories")

    gh_infos = _pmap(lambda c: clients.github_repo_info(fetcher, c, token=github_token), repos, workers)

    def card(item: tuple[str, str, dict[str, Any]]) -> dict[str, Any]:
        canonical, deps_lookup_repo, gh_info = item
        gh_status = gh_info["github_api_status"]
        gh_full_name = gh_info.get("github_full_name")
        if gh_status == "ok" and gh_full_name:
            primary_repo = gh_full_name
            casing_source = "github_api"
        else:
            primary_repo = deps_lookup_repo
            casing_source = "deps_dev_raw" if deps_lookup_repo != canonical else "deps_dev_canonical"

        prov: dict[str, Any] = {
            "github_api_status": gh_status,
            "github_full_name": gh_full_name,
            "identity_relation": gh_info.get("identity_relation", "unknown"),
            "casing_source": casing_source,
            "queried_repo": primary_repo,
            "canonical_fallback": False,
        }
        if "github_error" in gh_info:
            prov["github_error"] = gh_info["github_error"]

        try:
            data = clients.scorecard(fetcher, primary_repo)
        except FetchError as exc:
            return {
                **prov,
                "status": "error",
                "error": str(exc)[:200],
            }
        if data is not None:
            return {
                **data,
                **prov,
                "status": "ok",
            }
        if primary_repo != canonical:
            try:
                fallback_data = clients.scorecard(fetcher, canonical)
            except FetchError as exc:
                return {
                    **prov,
                    "status": "error",
                    "error": str(exc)[:200],
                    "queried_repo": canonical,
                    "primary_queried_repo": primary_repo,
                    "canonical_fallback": True,
                }
            if fallback_data is not None:
                return {
                    **fallback_data,
                    **prov,
                    "status": "ok",
                    "queried_repo": canonical,
                    "primary_queried_repo": primary_repo,
                    "canonical_fallback": True,
                }
            return {
                **prov,
                "status": "not_found",
                "queried_repo": canonical,
                "primary_queried_repo": primary_repo,
                "canonical_fallback": True,
            }
        return {
            **prov,
            "status": "not_found",
        }

    scorecards: dict[str, dict[str, Any]] = dict(
        zip(repos, _pmap(card, list(zip(repos, deps_lookup_repos, gh_infos)), workers))
    )

    osv_status = "ok"
    try:
        found = clients.osv_batch(fetcher, [unique[k] for k in keys])
    except FetchError as exc:
        found = [[] for _ in keys]
        osv_status = f"error: {str(exc)[:200]}"
    for k, ids in zip(keys, found):
        packages[k]["osv"] = ids

    return {
        "schema": SNAPSHOT_SCHEMA,
        "meta": {
            "collected_at": stamp,
            "tool_version": __version__,
            "sources": {
                "dependency_graph": "https://api.deps.dev/v3 (resolved graph, default version of each root)",
                "scorecard": "https://api.securityscorecards.dev",
                "advisories": "https://api.osv.dev/v1/querybatch",
            },
            "osv_status": osv_status,
            "skipped_roots": skipped,
        },
        "roots": root_entries,
        "packages": packages,
        "scorecards": scorecards,
    }
