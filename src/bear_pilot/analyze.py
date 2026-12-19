"""Offline analysis of a snapshot. Nothing here touches the network.

Definitions (all thresholds are parameters, defaults documented in the README):

* weak package   : its source repository has a Scorecard aggregate score < ``weak_below`` (5.0)
* strong root    : the root's own repository scores >= ``strong_from`` (7.0)
* unknown        : no GitHub source repo, no Scorecard result, or a fetch error. Unknowns are
                   reported separately and never counted as weak *or* as healthy.
* advisory       : the exact package version appears in OSV
"""

from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from typing import Any

# Scorecard checks a contributor can usually fix with one PR / config change.
AUTOMATABLE = frozenset(
    {
        "Pinned-Dependencies",
        "Token-Permissions",
        "Security-Policy",
        "SAST",
        "Dependency-Update-Tool",
        "Signed-Releases",
        "Packaging",
        "License",
        "Binary-Artifacts",
        "Dangerous-Workflow",
    }
)
# Checks that mostly reflect how many people maintain the project (BEAR fairness angle:
# a solo maintainer cannot "fix" these with a PR).
CAPACITY = frozenset({"Code-Review", "Maintained", "Contributors", "Branch-Protection", "CI-Tests", "Fuzzing", "CII-Best-Practices"})

WEAK_BELOW = 5.0
STRONG_FROM = 7.0
THRESHOLD_SWEEP = (4.0, 5.0, 6.0)


def check_kind(name: str) -> str:
    if name in AUTOMATABLE:
        return "automatable"
    if name in CAPACITY:
        return "capacity"
    return "other"


def package_info(snapshot: dict[str, Any], key: str) -> dict[str, Any]:
    pkg = snapshot["packages"].get(key, {})
    repo = pkg.get("repo")
    card = snapshot["scorecards"].get(repo) if repo else None
    unknown: str | None = None
    score: float | None = None
    if pkg.get("repo_status") == "error":
        unknown = "fetch_error"
    elif not repo:
        unknown = "no_github_repo"
    elif not card or card.get("status") == "not_found":
        unknown = "no_scorecard"
    elif card.get("status") == "error":
        unknown = "fetch_error"
    else:
        score = card["score"]
    return {
        "key": key,
        "repo": repo,
        "score": score,
        "unknown": unknown,
        "osv": list(pkg.get("osv", [])),
        "checks": (card or {}).get("checks", {}),
    }


def is_weak(info: dict[str, Any], weak_below: float = WEAK_BELOW) -> bool:
    return info["score"] is not None and info["score"] < weak_below


def _system_of(key: str) -> str:
    return key.split(":", 1)[0]


# --------------------------------------------------------------------------- Q1


def failing_checks(snapshot: dict[str, Any], weak_below: float = WEAK_BELOW) -> dict[str, Any]:
    """Which Scorecard checks fail most, per ecosystem, over unique scored repositories."""
    repos_by_system: dict[str, set[str]] = defaultdict(set)
    for root in snapshot["roots"]:
        for n in root["nodes"]:
            info = package_info(snapshot, n["key"])
            if info["repo"] and info["score"] is not None:
                repos_by_system[_system_of(n["key"])].add(info["repo"])

    result: dict[str, Any] = {}
    for system, repos in sorted(repos_by_system.items()):
        fails: Counter[str] = Counter()
        evaluated: Counter[str] = Counter()
        for repo in repos:
            for name, score in snapshot["scorecards"][repo]["checks"].items():
                if score is None or score < 0:  # -1 = check could not be evaluated
                    continue
                evaluated[name] += 1
                if score < weak_below:
                    fails[name] += 1
        rows = [
            {
                "check": name,
                "kind": check_kind(name),
                "failing_repos": fails[name],
                "evaluated_repos": evaluated[name],
                "fail_rate": round(fails[name] / evaluated[name], 4),
            }
            for name in evaluated
        ]
        rows.sort(key=lambda r: (-r["fail_rate"], r["check"]))
        total_fails = sum(fails.values())
        by_kind = Counter()
        for name, n in fails.items():
            by_kind[check_kind(name)] += n
        result[system] = {
            "scored_repos": len(repos),
            "checks": rows,
            "failure_share_by_kind": {
                k: round(v / total_fails, 4) if total_fails else 0.0 for k, v in sorted(by_kind.items())
            },
        }
    return result


# --------------------------------------------------------------------------- Q2


def root_inheritance(
    snapshot: dict[str, Any], weak_below: float = WEAK_BELOW, strong_from: float = STRONG_FROM
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    for root in snapshot["roots"]:
        self_info = package_info(snapshot, root["id"])
        deps = [n for n in root["nodes"] if n["relation"] != "SELF"]
        stats = Counter()
        weak_with_advisory = 0
        for n in deps:
            info = package_info(snapshot, n["key"])
            direct = n["relation"] == "DIRECT"
            stats["direct" if direct else "transitive"] += 1
            if info["unknown"]:
                stats["unknown"] += 1
            elif is_weak(info, weak_below):
                stats["weak_direct" if direct else "weak_transitive"] += 1
                if info["osv"]:
                    weak_with_advisory += 1
            if info["osv"]:
                stats["with_advisory"] += 1
        weak = stats["weak_direct"] + stats["weak_transitive"]
        known = len(deps) - stats["unknown"]
        rows.append(
            {
                "root": root["id"],
                "system": root["system"],
                "root_score": self_info["score"],
                "root_unknown": self_info["unknown"],
                "strong": self_info["score"] is not None and self_info["score"] >= strong_from,
                "dependencies": len(deps),
                "direct": stats["direct"],
                "transitive": stats["transitive"],
                "unknown": stats["unknown"],
                "weak_direct": stats["weak_direct"],
                "weak_transitive": stats["weak_transitive"],
                "weak_share_of_known": round(weak / known, 4) if known else None,
                "with_advisory": stats["with_advisory"],
                "weak_without_advisory": weak - weak_with_advisory,
            }
        )

    def summarize(subset: list[dict[str, Any]]) -> dict[str, Any]:
        with_deps = [r for r in subset if r["dependencies"]]
        inheriting = [r for r in with_deps if r["weak_direct"] + r["weak_transitive"] > 0]
        only_transitive = [r for r in inheriting if r["weak_direct"] == 0]
        shares = [r["weak_share_of_known"] for r in with_deps if r["weak_share_of_known"] is not None]
        weak_total = sum(r["weak_direct"] + r["weak_transitive"] for r in subset)
        weak_no_adv = sum(r["weak_without_advisory"] for r in subset)
        return {
            "roots": len(subset),
            "roots_with_dependencies": len(with_deps),
            "inherit_weak": len(inheriting),
            "inherit_weak_only_via_transitive": len(only_transitive),
            "median_weak_share_of_known": round(statistics.median(shares), 4) if shares else None,
            "weak_dependency_versions": weak_total,
            "weak_without_any_advisory": weak_no_adv,
            "weak_without_any_advisory_share": round(weak_no_adv / weak_total, 4) if weak_total else None,
        }

    summary: dict[str, Any] = {"all_roots": summarize(rows), "strong_roots": summarize([r for r in rows if r["strong"]])}
    for system in sorted({r["system"] for r in rows}):
        summary[f"strong_roots/{system}"] = summarize([r for r in rows if r["strong"] and r["system"] == system])
    return {"per_root": rows, "summary": summary}


def _tier_of(score: float | None, strong_from: float = STRONG_FROM) -> str:
    if score is None:
        return "unknown"
    if score >= strong_from:
        return f"{strong_from:g}+"
    if score >= 5.0:
        return f"5 to <{strong_from:g}"
    return "<5"


def baseline_and_tree_size(
    snapshot: dict[str, Any],
    weak_below: float = WEAK_BELOW,
    strong_from: float = STRONG_FROM,
    size_cutoff: int = 15,
) -> dict[str, Any]:
    """Compare weak-dep inheritance across root Scorecard tiers and tree sizes (WG BEAR #69)."""
    per_root = root_inheritance(snapshot, weak_below=weak_below, strong_from=strong_from)["per_root"]
    tiers = [f"{strong_from:g}+", f"5 to <{strong_from:g}", "<5", "unknown"]

    def summarize_group(subset: list[dict[str, Any]]) -> dict[str, Any]:
        with_deps = [r for r in subset if r["dependencies"] > 0]
        inheriting = [r for r in with_deps if r["weak_direct"] + r["weak_transitive"] > 0]
        dep_counts = [r["dependencies"] for r in subset]
        shares = [r["weak_share_of_known"] for r in with_deps if r["weak_share_of_known"] is not None]
        total_deps = sum(dep_counts)
        total_known = sum(r["dependencies"] - r["unknown"] for r in subset)
        total_weak = sum(r["weak_direct"] + r["weak_transitive"] for r in subset)
        return {
            "roots": len(subset),
            "roots_with_dependencies": len(with_deps),
            "inherit_weak": len(inheriting),
            "inherit_weak_share": round(len(inheriting) / len(with_deps), 4) if with_deps else None,
            "median_deps": statistics.median(dep_counts) if dep_counts else None,
            "total_deps": total_deps,
            "total_known_deps": total_known,
            "total_weak_deps": total_weak,
            "per_dep_weak_rate": round(total_weak / total_known, 4) if total_known else None,
            "median_weak_share_of_known": round(statistics.median(shares), 4) if shares else None,
        }

    by_tier = [{"tier": t, **summarize_group([r for r in per_root if _tier_of(r["root_score"], strong_from) == t])} for t in tiers]

    buckets = [
        (f"<={size_cutoff} deps", lambda r: r["dependencies"] <= size_cutoff),
        (f">{size_cutoff} deps", lambda r: r["dependencies"] > size_cutoff),
    ]
    by_tree_size: list[dict[str, Any]] = []
    for bucket_label, pred in buckets:
        for t in tiers:
            subset = [r for r in per_root if pred(r) and _tier_of(r["root_score"], strong_from) == t]
            if subset:
                by_tree_size.append({"bucket": bucket_label, "tier": t, **summarize_group(subset)})

    return {
        "size_cutoff": size_cutoff,
        "by_tier": by_tier,
        "by_tree_size": by_tree_size,
    }


# --------------------------------------------------------------------------- Q3


def shared_weak_dependencies(
    snapshot: dict[str, Any], weak_below: float = WEAK_BELOW, top: int = 10
) -> dict[str, Any]:
    roots_of: dict[str, set[str]] = defaultdict(set)
    for root in snapshot["roots"]:
        for n in root["nodes"]:
            if n["relation"] != "SELF":
                roots_of[n["key"]].add(root["id"])

    rows = []
    for key, roots in roots_of.items():
        info = package_info(snapshot, key)
        if is_weak(info, weak_below):
            rows.append(
                {
                    "package": key,
                    "repo": info["repo"],
                    "score": info["score"],
                    "advisories": len(info["osv"]),
                    "roots": len(roots),
                    "systems": sorted({r.split(":", 1)[0] for r in roots}),
                }
            )
    rows.sort(key=lambda r: (-r["roots"], r["score"], r["package"]))

    by_repo: dict[str, dict[str, Any]] = {}
    for r in rows:
        agg = by_repo.setdefault(r["repo"], {"repo": r["repo"], "score": r["score"], "packages": set(), "root_ids": set()})
        agg["packages"].add(r["package"])
    for key, roots in roots_of.items():
        info = package_info(snapshot, key)
        if info["repo"] in by_repo and is_weak(info, weak_below):
            by_repo[info["repo"]]["root_ids"] |= roots
    repo_rows = sorted(
        (
            {
                "repo": a["repo"],
                "score": a["score"],
                "package_versions": len(a["packages"]),
                "roots": len(a["root_ids"]),
                "systems": sorted({r.split(":", 1)[0] for r in a["root_ids"]}),
            }
            for a in by_repo.values()
        ),
        key=lambda r: (-r["roots"], r["score"], r["repo"]),
    )
    return {
        "weak_package_versions": len(rows),
        "top_package_versions": rows[:top],
        "top_repositories": repo_rows[:top],
        "cross_ecosystem_repositories": [r for r in repo_rows if len(r["systems"]) > 1][:top],
    }


# ------------------------------------------------------------------- depth


def depth_breakdown(
    snapshot: dict[str, Any], weak_below: float = WEAK_BELOW
) -> list[dict[str, Any]]:
    """Measure how max-depth cutoffs shift coverage, weak deps, and OSV hits (WG BEAR #73)."""
    cutoffs: list[tuple[str, int | None]] = [
        ("d<=1", 1),
        ("d<=2", 2),
        ("d<=3", 3),
        ("d<=4", 4),
        ("full", None),
    ]
    systems = sorted({r["system"] for r in snapshot["roots"]})
    scopes: list[tuple[str, list[dict[str, Any]]]] = [("all", snapshot["roots"])] + [
        (sys_name, [r for r in snapshot["roots"] if r["system"] == sys_name]) for sys_name in systems
    ]
    rows: list[dict[str, Any]] = []
    for scope_name, roots in scopes:
        for label, max_depth in cutoffs:
            paths = 0
            osv_hits = 0
            seen_deps: set[str] = set()
            unknown_deps: set[str] = set()
            weak_deps: set[str] = set()
            weak_no_osv: set[str] = set()
            roots_with_weak: set[str] = set()
            roots_with_osv: set[str] = set()
            for root in roots:
                for n in root["nodes"]:
                    if n["relation"] == "SELF":
                        continue
                    depth = n.get("depth")
                    if max_depth is not None and (depth is None or depth > max_depth):
                        continue
                    paths += 1
                    key = n["key"]
                    seen_deps.add(key)
                    info = package_info(snapshot, key)
                    if info["unknown"]:
                        unknown_deps.add(key)
                    elif is_weak(info, weak_below):
                        weak_deps.add(key)
                        roots_with_weak.add(root["id"])
                        if not info["osv"]:
                            weak_no_osv.add(key)
                    if info["osv"]:
                        osv_hits += 1
                        roots_with_osv.add(root["id"])
            rows.append(
                {
                    "scope": scope_name,
                    "roots": len(roots),
                    "cutoff": label,
                    "paths": paths,
                    "unique_deps": len(seen_deps),
                    "missing_scorecard": len(unknown_deps),
                    "missing_share": round(len(unknown_deps) / len(seen_deps), 4) if seen_deps else 0.0,
                    "unique_weak": len(weak_deps),
                    "weak_without_advisory": len(weak_no_osv),
                    "roots_with_weak": len(roots_with_weak),
                    "roots_with_osv": len(roots_with_osv),
                    "osv_path_hits": osv_hits,
                }
            )
    return rows


# ------------------------------------------------------------------- coverage


def coverage(snapshot: dict[str, Any]) -> dict[str, Any]:
    """How much of the graph we could actually score (BEAR: be explicit about unknowns)."""
    out: dict[str, Any] = {}
    seen: set[str] = set()
    for root in snapshot["roots"]:
        for n in root["nodes"]:
            seen.add(n["key"])
    by_system: dict[str, Counter[str]] = defaultdict(Counter)
    for key in seen:
        info = package_info(snapshot, key)
        by_system[_system_of(key)][info["unknown"] or "scored"] += 1
    for system, c in sorted(by_system.items()):
        total = sum(c.values())
        out[system] = {"package_versions": total, **{k: c[k] for k in sorted(c)}, "scored_share": round(c["scored"] / total, 4)}
    return out


def threshold_sensitivity(
    snapshot: dict[str, Any],
    thresholds: tuple[float, ...] = THRESHOLD_SWEEP,
    strong_from: float = STRONG_FROM,
) -> dict[str, Any]:
    """Compare Q2/Q3 inheritance sensitivity across multiple weak_below cutoffs (WG BEAR #69)."""
    systems = sorted({r["system"] for r in snapshot["roots"]})
    rows: list[dict[str, Any]] = []
    for t in thresholds:
        q2 = root_inheritance(snapshot, weak_below=t, strong_from=strong_from)["summary"]
        q3 = shared_weak_dependencies(snapshot, weak_below=t)
        by_system = {
            sys_name: q2[f"strong_roots/{sys_name}"]
            for sys_name in systems
            if f"strong_roots/{sys_name}" in q2
        }
        rows.append(
            {
                "weak_below": t,
                "unique_weak_packages": q3["weak_package_versions"],
                "all_roots": q2["all_roots"],
                "strong_roots": q2["strong_roots"],
                "strong_roots_by_system": by_system,
            }
        )
    return {
        "ecosystems": systems,
        "excluded_note": "crates.io is not included in this snapshot." if "crates" not in systems and "cargo" not in systems else None,
        "rows": rows,
    }


def analyze(snapshot: dict[str, Any], weak_below: float = WEAK_BELOW, strong_from: float = STRONG_FROM) -> dict[str, Any]:
    results: dict[str, Any] = {
        "parameters": {"weak_below": weak_below, "strong_from": strong_from},
        "collected_at": snapshot["meta"]["collected_at"],
        "coverage": coverage(snapshot),
        "q1_failing_checks": failing_checks(snapshot, weak_below),
        "q2_inheritance": root_inheritance(snapshot, weak_below, strong_from),
        "q3_shared_weak": shared_weak_dependencies(snapshot, weak_below),
        "depth_breakdown": depth_breakdown(snapshot, weak_below),
        "threshold_sensitivity": threshold_sensitivity(snapshot, strong_from=strong_from),
        "baseline_comparison": baseline_and_tree_size(snapshot, weak_below=weak_below, strong_from=strong_from),
    }
    osv_status = snapshot.get("meta", {}).get("osv_status")
    if osv_status != "ok":
        status_label = osv_status if osv_status else "missing"
        results["osv_status"] = status_label
        results["osv_warning"] = (
            f"OSV advisory data is unavailable or incomplete (osv_status={status_label}); "
            "0-advisory counts must not be interpreted as confirmed absence of vulnerabilities."
        )
    return results
