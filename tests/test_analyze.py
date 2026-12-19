from bear_pilot import analyze as an


def test_package_info_explains_every_kind_of_unknown(snapshot):
    snapshot["packages"]["pypi:f@1"] = {"repo": "github.com/o/f", "repo_status": "ok", "osv": []}
    snapshot["scorecards"]["github.com/o/f"] = {"status": "not_found"}
    snapshot["packages"]["pypi:g@1"] = {"repo": None, "repo_status": "error", "osv": []}
    snapshot["packages"]["pypi:h@1"] = {"repo": "github.com/o/h", "repo_status": "ok", "osv": []}
    snapshot["scorecards"]["github.com/o/h"] = {"status": "error"}

    assert an.package_info(snapshot, "pypi:e@1")["unknown"] == "no_github_repo"
    assert an.package_info(snapshot, "pypi:f@1")["unknown"] == "no_scorecard"
    assert an.package_info(snapshot, "pypi:g@1")["unknown"] == "fetch_error"
    assert an.package_info(snapshot, "pypi:h@1")["unknown"] == "fetch_error"
    assert an.package_info(snapshot, "pypi:b@1")["unknown"] is None
    assert an.package_info(snapshot, "pypi:b@1")["score"] == 3.0


def test_unknown_is_neither_weak_nor_healthy(snapshot):
    info = an.package_info(snapshot, "pypi:e@1")
    assert info["score"] is None
    assert not an.is_weak(info)


def test_failing_checks_exclude_inconclusive_results_and_split_by_kind(snapshot):
    q1 = an.failing_checks(snapshot)["pypi"]
    by_check = {r["check"]: r for r in q1["checks"]}

    assert "Maintained" not in by_check  # -1 means "could not be evaluated"
    # repos scored in pypi: a, b, c, d, z -> Code-Review evaluated for a, b, c, d
    assert by_check["Code-Review"]["evaluated_repos"] == 4
    assert by_check["Code-Review"]["failing_repos"] == 2  # b (0) and d (0)
    assert by_check["Code-Review"]["kind"] == "capacity"
    assert by_check["Security-Policy"]["kind"] == "automatable"
    assert set(q1["failure_share_by_kind"]) == {"automatable", "capacity"}
    assert abs(sum(q1["failure_share_by_kind"].values()) - 1.0) < 1e-3


def test_root_inheritance_counts_direct_transitive_and_unknown(snapshot):
    rows = {r["root"]: r for r in an.root_inheritance(snapshot)["per_root"]}
    a = rows["pypi:a@1"]

    assert (a["dependencies"], a["direct"], a["transitive"], a["unknown"]) == (4, 2, 2, 1)
    assert (a["weak_direct"], a["weak_transitive"]) == (1, 1)
    assert a["with_advisory"] == 1
    assert a["weak_without_advisory"] == 1
    assert a["weak_share_of_known"] == round(2 / 3, 4)
    assert a["strong"] is True
    assert rows["pypi:z@1"]["strong"] is False


def test_strong_root_summary(snapshot):
    summary = an.root_inheritance(snapshot)["summary"]
    strong = summary["strong_roots"]

    assert strong["roots"] == 2  # a (8.0) and n (9.0); z (4.0) is not strong
    assert strong["inherit_weak"] == 2
    assert strong["inherit_weak_only_via_transitive"] == 0
    assert summary["strong_roots/pypi"]["roots"] == 1
    assert summary["strong_roots/npm"]["roots"] == 1


def test_strong_root_that_inherits_only_through_transitive_dependencies(snapshot):
    # Make b healthy so a's only weak dependency (d) sits two levels down.
    snapshot["scorecards"]["github.com/o/b"]["score"] = 7.5
    summary = an.root_inheritance(snapshot)["summary"]["strong_roots/pypi"]

    assert summary["inherit_weak"] == 1
    assert summary["inherit_weak_only_via_transitive"] == 1


def test_shared_weak_dependencies_rank_by_blast_radius(snapshot):
    q3 = an.shared_weak_dependencies(snapshot)
    top = q3["top_package_versions"][0]

    assert top["package"] == "pypi:d@1"
    assert top["roots"] == 2  # a (transitively) and z (directly)
    assert top["advisories"] == 1


def test_weak_repository_reached_from_two_ecosystems(snapshot):
    q3 = an.shared_weak_dependencies(snapshot)
    cross = q3["cross_ecosystem_repositories"]

    assert [r["repo"] for r in cross] == ["github.com/o/d"]
    assert cross[0]["roots"] == 3
    assert cross[0]["systems"] == ["npm", "pypi"]


def test_coverage_reports_scored_share(snapshot):
    cov = an.coverage(snapshot)

    assert cov["pypi"]["package_versions"] == 6
    assert cov["pypi"]["no_github_repo"] == 1
    assert cov["pypi"]["scored"] == 5
    assert cov["pypi"]["scored_share"] == round(5 / 6, 4)


def test_thresholds_are_parameters(snapshot):
    strict = an.analyze(snapshot, weak_below=7.0)["q2_inheritance"]["per_root"]
    rows = {r["root"]: r for r in strict}
    # With weak_below=7.0, c (6.0) is weak too.
    assert rows["pypi:a@1"]["weak_direct"] == 2


def test_depth_breakdown_captures_transitive_risk(snapshot):
    rows = an.depth_breakdown(snapshot)
    pypi_rows = {r["cutoff"]: r for r in rows if r["scope"] == "pypi"}
    # At d<=1, only pypi:z reaches d@1 (with GHSA-d); e@1 (unknown) is at depth 2.
    assert pypi_rows["d<=1"]["roots_with_osv"] == 1
    assert pypi_rows["d<=1"]["missing_scorecard"] == 0
    # At d<=2, pypi:a also reaches d@1 (OSV) and e@1 (unknown) transitively.
    assert pypi_rows["d<=2"]["roots_with_osv"] == 2
    assert pypi_rows["d<=2"]["missing_scorecard"] == 1
    assert pypi_rows["full"]["paths"] > pypi_rows["d<=1"]["paths"]


def test_threshold_sensitivity_reuses_metrics_and_respects_boundaries(snapshot):
    # Add a boundary package scoring exactly 4.0 (strict < 4.0 excludes it; < 5.0 includes it).
    snapshot["scorecards"]["github.com/o/b"]["score"] = 4.0
    sens = an.threshold_sensitivity(snapshot)

    assert sens["ecosystems"] == ["npm", "pypi"]
    assert "crates.io" in sens["excluded_note"]
    by_t = {r["weak_below"]: r for r in sens["rows"]}

    # At weak_below=4.0, github.com/o/b (score 4.0) is NOT weak -> only pypi:d@1 and npm:d2@1.
    assert by_t[4.0]["unique_weak_packages"] == 2
    assert by_t[4.0]["all_roots"]["inherit_weak"] == 3
    assert by_t[4.0]["strong_roots"]["inherit_weak_only_via_transitive"] == 1

    # At weak_below=5.0, github.com/o/b (score 4.0) IS weak -> 3 unique weak packages.
    assert by_t[5.0]["unique_weak_packages"] == 3
    assert by_t[5.0]["strong_roots"]["inherit_weak_only_via_transitive"] == 0

    # At weak_below=6.0, github.com/o/c (score 6.0) is still NOT weak (strict < 6.0).
    assert by_t[6.0]["unique_weak_packages"] == 3
    assert by_t[6.0]["strong_roots_by_system"]["pypi"]["inherit_weak"] == 1
    assert by_t[6.0]["strong_roots_by_system"]["npm"]["inherit_weak"] == 1


def test_osv_status_visibility_in_analyze_and_report(snapshot):
    from bear_pilot import report

    ok_res = an.analyze(snapshot)
    assert "osv_status" not in ok_res
    assert "osv_warning" not in ok_res
    assert "Warning:" not in report.render(ok_res)

    snapshot["meta"]["osv_status"] = "error: 503 Service Unavailable"
    err_res = an.analyze(snapshot)
    assert err_res["osv_status"] == "error: 503 Service Unavailable"
    assert "unavailable or incomplete" in err_res["osv_warning"]
    assert "0-advisory counts must not be interpreted" in err_res["osv_warning"]
    rendered_err = report.render(err_res)
    assert "> **Warning:**" in rendered_err
    assert "error: 503 Service Unavailable" in rendered_err

    del snapshot["meta"]["osv_status"]
    missing_res = an.analyze(snapshot)
    assert missing_res["osv_status"] == "missing"
    assert "osv_status=missing" in missing_res["osv_warning"]
    assert "> **Warning:**" in report.render(missing_res)


def test_baseline_and_tree_size_compares_tiers_and_per_dep_rates(snapshot):
    from bear_pilot import report

    res = an.analyze(snapshot)
    baseline = res["baseline_comparison"]
    by_tier = {r["tier"]: r for r in baseline["by_tier"]}

    # Snapshot fixture roots: pypi:a (8.0, 4 deps), npm:n (9.0, 1 dep) -> 7+; pypi:z (4.0, 1 dep) -> <5.
    assert by_tier["7+"]["roots"] == 2
    assert by_tier["7+"]["inherit_weak"] == 2
    assert by_tier["7+"]["median_deps"] == 2.5
    assert by_tier["7+"]["per_dep_weak_rate"] == round(3 / 4, 4)
    assert by_tier["5 to <7"]["roots"] == 0
    assert by_tier["<5"]["roots"] == 1
    assert by_tier["<5"]["inherit_weak"] == 1
    assert by_tier["<5"]["per_dep_weak_rate"] == 1.0

    # All fixture roots have <= 15 deps.
    assert len(baseline["by_tree_size"]) == 2
    assert all(r["bucket"] == "<=15 deps" for r in baseline["by_tree_size"])

    rendered = report.render(res)
    assert "## Baseline & tree-size comparison (WG BEAR #69)" in rendered
    assert "By tree size (`<=15` vs `>15` deps):" in rendered
