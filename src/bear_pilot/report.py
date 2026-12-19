"""Render analysis results as Markdown. Numbers only; interpretation lives in the README."""

from __future__ import annotations

from typing import Any


def _pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.1f}%"


def _table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    lines += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(lines)


def render(results: dict[str, Any]) -> str:
    p = results["parameters"]
    out = [
        "# Inherited supply-chain risk pilot: results",
        "",
        f"Snapshot collected: `{results['collected_at']}`. Weak = Scorecard aggregate < {p['weak_below']}; "
        f"strong root = Scorecard aggregate >= {p['strong_from']}. Unknowns are never counted as weak or healthy.",
    ]
    if results.get("osv_warning"):
        out += ["", f"> **Warning:** {results['osv_warning']}"]
    out += [
        "",
        "## Coverage (what could be scored)",
        "",
    ]
    cov = results["coverage"]
    out.append(
        _table(
            ["ecosystem", "package versions", "scored", "no GitHub repo", "no Scorecard", "fetch error", "scored share"],
            [
                [s, c["package_versions"], c.get("scored", 0), c.get("no_github_repo", 0), c.get("no_scorecard", 0), c.get("fetch_error", 0), _pct(c["scored_share"])]
                for s, c in cov.items()
            ],
        )
    )

    out += ["", "## Q1. Which Scorecard checks fail most, and are they fixable with one PR?", ""]
    for system, data in results["q1_failing_checks"].items():
        share = data["failure_share_by_kind"]
        out += [
            f"### {system} ({data['scored_repos']} scored repositories)",
            "",
            "Share of all failing check results: "
            + ", ".join(f"{k} {_pct(v)}" for k, v in share.items()),
            "",
            _table(
                ["check", "kind", "failing repos", "evaluated", "fail rate"],
                [[r["check"], r["kind"], r["failing_repos"], r["evaluated_repos"], _pct(r["fail_rate"])] for r in data["checks"][:8]],
            ),
            "",
        ]

    out += ["## Q2. Do well-scored roots inherit weak dependencies?", ""]
    summary = results["q2_inheritance"]["summary"]
    out.append(
        _table(
            ["group", "roots", "inherit >=1 weak dep", "only via transitive", "median weak share (of scored deps)", "weak deps with no OSV advisory"],
            [
                [
                    name,
                    s["roots_with_dependencies"],
                    s["inherit_weak"],
                    s["inherit_weak_only_via_transitive"],
                    _pct(s["median_weak_share_of_known"]),
                    f"{s['weak_without_any_advisory']}/{s['weak_dependency_versions']} ({_pct(s['weak_without_any_advisory_share'])})",
                ]
                for name, s in summary.items()
            ],
        )
    )
    out += ["", "Per root:", ""]
    out.append(
        _table(
            ["root", "root score", "deps", "direct", "transitive", "unknown", "weak direct", "weak transitive", "with advisory"],
            [
                [
                    r["root"],
                    "unknown" if r["root_score"] is None else r["root_score"],
                    r["dependencies"],
                    r["direct"],
                    r["transitive"],
                    r["unknown"],
                    r["weak_direct"],
                    r["weak_transitive"],
                    r["with_advisory"],
                ]
                for r in results["q2_inheritance"]["per_root"]
            ],
        )
    )

    q3 = results["q3_shared_weak"]
    out += ["", "## Q3. Shared weak dependencies (largest blast radius)", "", f"{q3['weak_package_versions']} weak package versions in total.", ""]
    out.append(
        _table(
            ["package version", "score", "OSV advisories", "roots affected", "ecosystems"],
            [[r["package"], r["score"], r["advisories"], r["roots"], ", ".join(r["systems"])] for r in q3["top_package_versions"]],
        )
    )
    out += ["", "By source repository:", ""]
    out.append(
        _table(
            ["repository", "score", "package versions", "roots affected", "ecosystems"],
            [[r["repo"], r["score"], r["package_versions"], r["roots"], ", ".join(r["systems"])] for r in q3["top_repositories"]],
        )
    )
    if q3["cross_ecosystem_repositories"]:
        out += ["", "Weak repositories reached from more than one ecosystem:", ""]
        out.append(
            _table(
                ["repository", "score", "roots affected", "ecosystems"],
                [[r["repo"], r["score"], r["roots"], ", ".join(r["systems"])] for r in q3["cross_ecosystem_repositories"]],
            )
        )

    depth_rows = results.get("depth_breakdown", [])
    if depth_rows:
        out += ["", "## Depth stratification (how truncation shifts risk)", ""]
        out.append(
            _table(
                ["scope", "cutoff", "paths", "unique deps", "missing Scorecard", "unique weak", "weak w/o OSV", "roots w/ weak", "roots w/ OSV"],
                [
                    [
                        f"{r['scope']} ({r['roots']})",
                        r["cutoff"],
                        r["paths"],
                        r["unique_deps"],
                        _pct(r["missing_share"]),
                        r["unique_weak"],
                        r["weak_without_advisory"],
                        f"{r['roots_with_weak']}/{r['roots']}",
                        f"{r['roots_with_osv']}/{r['roots']}",
                    ]
                    for r in depth_rows
                ],
            )
        )

    thresh = results.get("threshold_sensitivity")
    if thresh and thresh.get("rows"):
        ecos = ", ".join(thresh.get("ecosystems", []))
        note = f" Ecosystems in snapshot: {ecos}."
        if thresh.get("excluded_note"):
            note += f" {thresh['excluded_note']}"
        out += ["", "## Threshold sensitivity (weak_below = 4.0, 5.0, 6.0)", "", note.strip(), ""]
        out.append(
            _table(
                ["weak_below", "unique weak", "all roots w/ weak", "all median share", "weak w/o OSV", "strong roots w/ weak", "strong median share"],
                [
                    [
                        r["weak_below"],
                        r["unique_weak_packages"],
                        f"{r['all_roots']['inherit_weak']}/{r['all_roots']['roots_with_dependencies']}",
                        _pct(r["all_roots"]["median_weak_share_of_known"]),
                        f"{r['all_roots']['weak_without_any_advisory']}/{r['all_roots']['weak_dependency_versions']} ({_pct(r['all_roots']['weak_without_any_advisory_share'])})",
                        f"{r['strong_roots']['inherit_weak']}/{r['strong_roots']['roots_with_dependencies']}",
                        _pct(r["strong_roots"]["median_weak_share_of_known"]),
                    ]
                    for r in thresh["rows"]
                ],
            )
        )
        eco_rows = []
        for sys_name in thresh.get("ecosystems", []):
            for r in thresh["rows"]:
                s = r["strong_roots_by_system"].get(sys_name)
                if s:
                    eco_rows.append(
                        [
                            sys_name,
                            r["weak_below"],
                            f"{s['inherit_weak']}/{s['roots_with_dependencies']}",
                            s["inherit_weak_only_via_transitive"],
                            _pct(s["median_weak_share_of_known"]),
                            f"{s['weak_without_any_advisory']}/{s['weak_dependency_versions']} ({_pct(s['weak_without_any_advisory_share'])})",
                        ]
                    )
        if eco_rows:
            out += ["", "Strong roots by ecosystem:", ""]
            out.append(
                _table(
                    ["ecosystem", "weak_below", "strong roots w/ weak", "only via transitive", "median weak share", "weak w/o OSV"],
                    eco_rows,
                )
            )

    baseline = results.get("baseline_comparison")
    if baseline and baseline.get("by_tier"):
        cutoff = baseline["size_cutoff"]
        out += [
            "",
            "## Baseline & tree-size comparison (WG BEAR #69)",
            "",
            "Root Scorecard tiers side by side (16-root exploratory sample; deep splits are small-n):",
            "",
        ]
        out.append(
            _table(
                ["root tier", "roots", "inherit >=1 weak", "median deps", "weak / scored deps", "median root weak share"],
                [
                    [
                        r["tier"],
                        r["roots"],
                        f"{r['inherit_weak']}/{r['roots_with_dependencies']} ({_pct(r['inherit_weak_share'])})" if r["roots_with_dependencies"] else "0/0",
                        "n/a" if r["median_deps"] is None else r["median_deps"],
                        f"{r['total_weak_deps']}/{r['total_known_deps']} ({_pct(r['per_dep_weak_rate'])})" if r["total_known_deps"] else "0/0",
                        _pct(r["median_weak_share_of_known"]),
                    ]
                    for r in baseline["by_tier"]
                ],
            )
        )
        if baseline.get("by_tree_size"):
            out += ["", f"By tree size (`<={cutoff}` vs `>{cutoff}` deps):", ""]
            out.append(
                _table(
                    ["tree size", "root tier", "roots", "inherit >=1 weak", "median deps", "weak / scored deps"],
                    [
                        [
                            r["bucket"],
                            r["tier"],
                            r["roots"],
                            f"{r['inherit_weak']}/{r['roots_with_dependencies']}",
                            "n/a" if r["median_deps"] is None else r["median_deps"],
                            f"{r['total_weak_deps']}/{r['total_known_deps']} ({_pct(r['per_dep_weak_rate'])})" if r["total_known_deps"] else "0/0",
                        ]
                        for r in baseline["by_tree_size"]
                    ],
                )
            )
    return "\n".join(out) + "\n"
