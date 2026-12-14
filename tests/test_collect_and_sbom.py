import json
import re

from bear_pilot import clients, sbom
from bear_pilot.collect import _depths, collect_snapshot, pkg_key
from bear_pilot.clients import FetchError, Fetcher
from test_clients import FakeFetcher, _Resp, _http_error

DEPS = clients.DEPS_DEV


def _graph_url(system, name, version):
    return f"{DEPS}/systems/{system}/packages/{name}/versions/{version}:dependencies"


def _fake_world(fail_scorecard_for=None):
    gets = {
        f"{DEPS}/systems/pypi/packages/root": {"versions": [{"versionKey": {"version": "1.0"}, "isDefault": True}]},
        _graph_url("pypi", "root", "1.0"): {
            "nodes": [
                {"versionKey": {"system": "PYPI", "name": "root", "version": "1.0"}, "relation": "SELF"},
                {"versionKey": {"system": "PYPI", "name": "mid", "version": "2.0"}, "relation": "DIRECT"},
                {"versionKey": {"system": "PYPI", "name": "leaf", "version": "3.0"}, "relation": "INDIRECT"},
            ],
            "edges": [{"fromNode": 0, "toNode": 1}, {"fromNode": 1, "toNode": 2}],
        },
        f"{DEPS}/systems/pypi/packages/root/versions/1.0": {"relatedProjects": [{"projectKey": {"id": "github.com/o/root"}, "relationType": "SOURCE_REPO"}]},
        f"{DEPS}/systems/pypi/packages/mid/versions/2.0": {"relatedProjects": [{"projectKey": {"id": "github.com/o/mid"}, "relationType": "SOURCE_REPO"}]},
        f"{DEPS}/systems/pypi/packages/leaf/versions/3.0": {"relatedProjects": []},
        f"{clients.SCORECARD}/projects/github.com/o/root": {"score": 8.1, "checks": [{"name": "Code-Review", "score": 9}]},
        f"{clients.SCORECARD}/projects/github.com/o/mid": {"score": 3.2, "checks": [{"name": "Code-Review", "score": 0}]},
    }

    class World(FakeFetcher):
        def get(self, url):
            if fail_scorecard_for and url.endswith(fail_scorecard_for):
                raise FetchError("boom")
            return super().get(url)

    def post(url, body):
        return {"results": [{"vulns": [{"id": "GHSA-1"}]} if q["package"]["name"] == "mid" else {} for q in body["queries"]]}

    return World(gets, post)


def test_depths_follow_shortest_path_and_mark_unreachable():
    assert _depths(4, [[0, 1], [1, 2], [0, 2]]) == [0, 1, 1, None]


def test_collect_builds_snapshot_end_to_end():
    snap = collect_snapshot(_fake_world(), [("pypi", "root")], workers=2, now=None)

    root = snap["roots"][0]
    assert root["id"] == "pypi:root@1.0"
    assert [(n["key"], n["relation"], n["depth"]) for n in root["nodes"]] == [
        ("pypi:root@1.0", "SELF", 0),
        ("pypi:mid@2.0", "DIRECT", 1),
        ("pypi:leaf@3.0", "INDIRECT", 2),
    ]
    assert snap["packages"]["pypi:mid@2.0"]["repo"] == "github.com/o/mid"
    assert snap["packages"]["pypi:mid@2.0"]["osv"] == ["GHSA-1"]
    assert snap["packages"]["pypi:leaf@3.0"]["repo_status"] == "none"
    assert snap["scorecards"]["github.com/o/mid"]["score"] == 3.2
    assert snap["scorecards"]["github.com/o/mid"]["checks"] == {"Code-Review": 0}
    assert snap["meta"]["skipped_roots"] == []


def test_collect_records_fetch_failures_instead_of_pretending_there_was_no_data():
    snap = collect_snapshot(_fake_world(fail_scorecard_for="github.com/o/mid"), [("pypi", "root")], workers=1)

    assert snap["scorecards"]["github.com/o/mid"]["status"] == "error"
    assert snap["scorecards"]["github.com/o/root"]["status"] == "ok"


def test_collect_skips_roots_that_do_not_resolve():
    snap = collect_snapshot(_fake_world(), [("pypi", "root"), ("pypi", "ghost")])

    assert [r["name"] for r in snap["roots"]] == ["root"]
    assert snap["meta"]["skipped_roots"][0]["name"] == "ghost"
    assert snap["meta"]["skipped_roots"][0]["stage"] == "package_lookup"


def test_collect_preserves_go_dependency_graph_404_diagnostics():
    cobra_pkg_url = f"{DEPS}/systems/go/packages/github.com%2Fspf13%2Fcobra"
    cobra_dep_url = f"{cobra_pkg_url}/versions/v1.10.2:dependencies"

    world = _fake_world()
    world.gets[cobra_pkg_url] = {
        "versions": [{"versionKey": {"version": "v1.10.2"}, "isDefault": True}]
    }
    world.not_found_bodies = {cobra_dep_url: "dependencies not found"}

    snap = collect_snapshot(world, [("pypi", "root"), ("go", "github.com/spf13/cobra"), ("pypi", "ghost")], workers=1)

    assert [r["id"] for r in snap["roots"]] == ["pypi:root@1.0"]
    skipped = snap["meta"]["skipped_roots"]
    assert len(skipped) == 2

    go_skip = skipped[0]
    assert go_skip == {
        "system": "go",
        "name": "github.com/spf13/cobra",
        "version": "v1.10.2",
        "purl": "pkg:golang/github.com/spf13/cobra@v1.10.2",
        "stage": "dependency_graph",
        "endpoint": cobra_dep_url,
        "http_status": 404,
        "response_body": "dependencies not found",
        "reason": "dependency graph unavailable (HTTP 404)",
    }

    ghost_skip = skipped[1]
    assert ghost_skip["stage"] == "package_lookup"
    assert ghost_skip["name"] == "ghost"


def test_collect_preserves_5xx_fetch_error_bodies_and_empty_200_graph(monkeypatch):
    pkg_5xx_url = f"{DEPS}/systems/pypi/packages/badpkg"
    dep_5xx_pkg_url = f"{DEPS}/systems/npm/packages/baddep"
    dep_5xx_url = f"{dep_5xx_pkg_url}/versions/1.0.0:dependencies"
    empty_pkg_url = f"{DEPS}/systems/go/packages/github.com%2Fo%2Fempty"
    empty_dep_url = f"{empty_pkg_url}/versions/v1.0.0:dependencies"

    def fake_urlopen(req, timeout):
        url = req.full_url
        if url == pkg_5xx_url:
            raise _http_error(503, body=b"upstream package service unavailable")
        if url == dep_5xx_pkg_url:
            return _Resp({"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]})
        if url == dep_5xx_url:
            raise _http_error(500, body=b"internal dependency resolver error")
        if url == empty_pkg_url:
            return _Resp({"versions": [{"versionKey": {"version": "v1.0.0"}, "isDefault": True}]})
        if url == empty_dep_url:
            return _Resp({"nodes": [], "edges": []})
        raise AssertionError(f"unexpected URL: {url}")

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    snap = collect_snapshot(
        Fetcher(retries=0, backoff=0),
        [("pypi", "badpkg"), ("npm", "baddep"), ("go", "github.com/o/empty")],
        workers=1,
    )

    assert snap["roots"] == []
    skipped = snap["meta"]["skipped_roots"]
    assert len(skipped) == 3

    pkg_err, dep_err, empty_skip = skipped
    assert pkg_err["stage"] == "package_lookup"
    assert pkg_err["http_status"] == 503
    assert pkg_err["response_body"] == "upstream package service unavailable"
    assert pkg_err["endpoint"] == pkg_5xx_url

    assert dep_err["stage"] == "dependency_graph"
    assert dep_err["version"] == "1.0.0"
    assert dep_err["purl"] == "pkg:npm/baddep@1.0.0"
    assert dep_err["http_status"] == 500
    assert dep_err["response_body"] == "internal dependency resolver error"
    assert dep_err["endpoint"] == dep_5xx_url

    assert empty_skip == {
        "system": "go",
        "name": "github.com/o/empty",
        "version": "v1.0.0",
        "purl": "pkg:golang/github.com/o/empty@v1.0.0",
        "stage": "dependency_graph",
        "endpoint": empty_dep_url,
        "http_status": 200,
        "response_body": None,
        "reason": "no resolved dependency graph",
    }


def test_collect_preserves_cased_scorecard_lookup_and_deduplicates_mixed_case():
    gets = {
        f"{DEPS}/systems/npm/packages/app/versions/1.0.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/o/app"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/app": {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]},
        _graph_url("npm", "app", "1.0.0"): {
            "nodes": [
                {"versionKey": {"system": "NPM", "name": "app", "version": "1.0.0"}, "relation": "SELF"},
                {"versionKey": {"system": "NPM", "name": "tslib", "version": "2.8.1"}, "relation": "DIRECT"},
                {"versionKey": {"system": "NPM", "name": "tslib", "version": "2.9.1"}, "relation": "INDIRECT"},
                {"versionKey": {"system": "NPM", "name": "color-convert", "version": "2.0.1"}, "relation": "DIRECT"},
                {"versionKey": {"system": "NPM", "name": "buffer-from", "version": "1.1.2"}, "relation": "DIRECT"},
            ],
            "edges": [
                {"fromNode": 0, "toNode": 1},
                {"fromNode": 0, "toNode": 2},
                {"fromNode": 0, "toNode": 3},
                {"fromNode": 0, "toNode": 4},
            ],
        },
        # Mixed-case vs lowercase across two versions of tslib -> must deduplicate to 1 cased lookup
        f"{DEPS}/systems/npm/packages/tslib/versions/2.8.1": {
            "relatedProjects": [{"projectKey": {"id": "github.com/microsoft/tslib"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/tslib/versions/2.9.1": {
            "relatedProjects": [{"projectKey": {"id": "github.com/Microsoft/tslib"}, "relationType": "SOURCE_REPO"}]
        },
        # When deps.dev returns lowercase, collect keeps lowercase without inventing casing
        f"{DEPS}/systems/npm/packages/color-convert/versions/2.0.1": {
            "relatedProjects": [{"projectKey": {"id": "github.com/qix-/color-convert"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/buffer-from/versions/1.1.2": {
            "relatedProjects": [{"projectKey": {"id": "github.com/linusu/buffer-from"}, "relationType": "SOURCE_REPO"}]
        },
        f"{clients.SCORECARD}/projects/github.com/o/app": {"score": 7.5, "date": "2026-12-01", "checks": []},
        f"{clients.SCORECARD}/projects/github.com/Microsoft/tslib": {"score": 8.1, "date": "2026-12-01", "checks": []},
        f"{clients.SCORECARD}/projects/github.com/qix-/color-convert": {"score": 4.4, "date": "2022-08-15", "checks": []},
        f"{clients.SCORECARD}/projects/github.com/linusu/buffer-from": {"score": 4.8, "date": "2022-08-15", "checks": []},
    }
    f = FakeFetcher(gets, post_fn=lambda url, body: {"results": [{} for _ in body["queries"]]})
    snap = collect_snapshot(f, [("npm", "app")], workers=1, now=None)

    assert snap["packages"]["npm:tslib@2.8.1"]["repo"] == "github.com/microsoft/tslib"
    assert snap["packages"]["npm:tslib@2.9.1"]["repo"] == "github.com/microsoft/tslib"
    assert snap["packages"]["npm:tslib@2.9.1"]["raw_repo"] == "github.com/Microsoft/tslib"

    tslib_card = snap["scorecards"]["github.com/microsoft/tslib"]
    assert tslib_card["score"] == 8.1
    assert tslib_card["queried_repo"] == "github.com/Microsoft/tslib"
    assert tslib_card["canonical_fallback"] is False

    # Lowercase deps.dev responses stay lowercase and are not flagged as canonical_fallback
    assert snap["scorecards"]["github.com/qix-/color-convert"]["queried_repo"] == "github.com/qix-/color-convert"
    assert snap["scorecards"]["github.com/qix-/color-convert"]["canonical_fallback"] is False
    assert snap["scorecards"]["github.com/linusu/buffer-from"]["queried_repo"] == "github.com/linusu/buffer-from"

    scorecard_calls = [u for u in f.get_calls if u.startswith(clients.SCORECARD)]
    assert scorecard_calls.count(f"{clients.SCORECARD}/projects/github.com/Microsoft/tslib") == 1
    assert f"{clients.SCORECARD}/projects/github.com/microsoft/tslib" not in scorecard_calls


def test_collect_explicit_canonical_fallback_and_error_cases():
    def run_case(scorecard_responses, fail_urls=None):
        gets = {
            f"{DEPS}/systems/npm/packages/app": {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]},
            _graph_url("npm", "app", "1.0.0"): {
                "nodes": [
                    {"versionKey": {"system": "NPM", "name": "app", "version": "1.0.0"}, "relation": "SELF"},
                    {"versionKey": {"system": "NPM", "name": "tslib", "version": "2.9.1"}, "relation": "DIRECT"},
                ],
                "edges": [{"fromNode": 0, "toNode": 1}],
            },
            f"{DEPS}/systems/npm/packages/app/versions/1.0.0": {"relatedProjects": []},
            f"{DEPS}/systems/npm/packages/tslib/versions/2.9.1": {
                "relatedProjects": [{"projectKey": {"id": "github.com/Microsoft/tslib"}, "relationType": "SOURCE_REPO"}]
            },
            **scorecard_responses,
        }

        class CaseFetcher(FakeFetcher):
            def get(self, url):
                if fail_urls and url in fail_urls:
                    raise FetchError("boom")
                return super().get(url)

        return collect_snapshot(
            CaseFetcher(gets, post_fn=lambda url, body: {"results": [{}, {}]}),
            [("npm", "app")],
            workers=1,
            now=None,
        )

    # 1. Cased 404 -> explicit canonical fallback succeeds
    snap_fb = run_case({f"{clients.SCORECARD}/projects/github.com/microsoft/tslib": {"score": 5.5, "date": "2022-08-15", "checks": []}})
    card_fb = snap_fb["scorecards"]["github.com/microsoft/tslib"]
    assert card_fb["status"] == "ok"
    assert card_fb["score"] == 5.5
    assert card_fb["queried_repo"] == "github.com/microsoft/tslib"
    assert card_fb["primary_queried_repo"] == "github.com/Microsoft/tslib"
    assert card_fb["canonical_fallback"] is True

    # 2. Both cased and canonical 404 -> not_found with explicit fallback metadata
    snap_404 = run_case({})
    assert snap_404["scorecards"]["github.com/microsoft/tslib"] == {
        "status": "not_found",
        "queried_repo": "github.com/microsoft/tslib",
        "primary_queried_repo": "github.com/Microsoft/tslib",
        "canonical_fallback": True,
        "github_api_status": "skipped_no_token",
        "github_full_name": None,
        "identity_relation": "unknown",
        "casing_source": "deps_dev_raw",
    }

    # 3. Primary FetchError -> error without fallback
    snap_err = run_case({}, fail_urls={f"{clients.SCORECARD}/projects/github.com/Microsoft/tslib"})
    assert snap_err["scorecards"]["github.com/microsoft/tslib"]["status"] == "error"
    assert snap_err["scorecards"]["github.com/microsoft/tslib"]["queried_repo"] == "github.com/Microsoft/tslib"
    assert snap_err["scorecards"]["github.com/microsoft/tslib"]["canonical_fallback"] is False

    # 4. Primary 404 + fallback FetchError -> error with canonical_fallback=True
    snap_fb_err = run_case({}, fail_urls={f"{clients.SCORECARD}/projects/github.com/microsoft/tslib"})
    assert snap_fb_err["scorecards"]["github.com/microsoft/tslib"]["status"] == "error"
    assert snap_fb_err["scorecards"]["github.com/microsoft/tslib"]["queried_repo"] == "github.com/microsoft/tslib"
    assert snap_fb_err["scorecards"]["github.com/microsoft/tslib"]["primary_queried_repo"] == "github.com/Microsoft/tslib"
    assert snap_fb_err["scorecards"]["github.com/microsoft/tslib"]["canonical_fallback"] is True


def test_collect_provenance_fields_cannot_be_overwritten_by_scorecard_payload(monkeypatch):
    def fake_scorecard(fetcher, repo):
        if repo == "github.com/Microsoft/tslib":
            return None
        return {
            "score": 5.5,
            "date": "2022-08-15",
            "checks": {},
            "status": "spoofed",
            "queried_repo": "github.com/evil/spoofed",
            "primary_queried_repo": "github.com/evil/primary",
            "canonical_fallback": False,
        }

    monkeypatch.setattr(clients, "scorecard", fake_scorecard)
    gets = {
        f"{DEPS}/systems/npm/packages/app": {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]},
        _graph_url("npm", "app", "1.0.0"): {
            "nodes": [
                {"versionKey": {"system": "NPM", "name": "app", "version": "1.0.0"}, "relation": "SELF"},
                {"versionKey": {"system": "NPM", "name": "tslib", "version": "2.9.1"}, "relation": "DIRECT"},
            ],
            "edges": [{"fromNode": 0, "toNode": 1}],
        },
        f"{DEPS}/systems/npm/packages/app/versions/1.0.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/o/app"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/tslib/versions/2.9.1": {
            "relatedProjects": [{"projectKey": {"id": "github.com/Microsoft/tslib"}, "relationType": "SOURCE_REPO"}]
        },
    }
    snap = collect_snapshot(
        FakeFetcher(gets, post_fn=lambda url, body: {"results": [{}, {}]}),
        [("npm", "app")],
        workers=1,
        now=None,
    )

    app_card = snap["scorecards"]["github.com/o/app"]
    assert app_card["status"] == "ok"
    assert app_card["queried_repo"] == "github.com/o/app"
    assert app_card["canonical_fallback"] is False

    tslib_card = snap["scorecards"]["github.com/microsoft/tslib"]
    assert tslib_card["status"] == "ok"
    assert tslib_card["queried_repo"] == "github.com/microsoft/tslib"
    assert tslib_card["primary_queried_repo"] == "github.com/Microsoft/tslib"
    assert tslib_card["canonical_fallback"] is True


def test_collect_with_github_api_recovery_transfers_dedup_and_errors():
    gets = {
        f"{DEPS}/systems/npm/packages/app": {"versions": [{"versionKey": {"version": "1.0.0"}, "isDefault": True}]},
        _graph_url("npm", "app", "1.0.0"): {
            "nodes": [
                {"versionKey": {"system": "NPM", "name": "app", "version": "1.0.0"}, "relation": "SELF"},
                {"versionKey": {"system": "NPM", "name": "color-convert", "version": "2.0.1"}, "relation": "DIRECT"},
                {"versionKey": {"system": "NPM", "name": "color-convert", "version": "3.1.3"}, "relation": "INDIRECT"},
                {"versionKey": {"system": "NPM", "name": "events", "version": "3.3.0"}, "relation": "DIRECT"},
                {"versionKey": {"system": "NPM", "name": "ghost-gh", "version": "1.0.0"}, "relation": "DIRECT"},
                {"versionKey": {"system": "NPM", "name": "rl-gh", "version": "1.0.0"}, "relation": "DIRECT"},
                {"versionKey": {"system": "NPM", "name": "fb-gh", "version": "1.0.0"}, "relation": "DIRECT"},
            ],
            "edges": [{"fromNode": 0, "toNode": i} for i in range(1, 7)],
        },
        f"{DEPS}/systems/npm/packages/app/versions/1.0.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/o/app"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/color-convert/versions/2.0.1": {
            "relatedProjects": [{"projectKey": {"id": "github.com/qix-/color-convert"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/color-convert/versions/3.1.3": {
            "relatedProjects": [{"projectKey": {"id": "github.com/qix-/color-convert"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/events/versions/3.3.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/gozala/events"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/ghost-gh/versions/1.0.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/o/ghost-gh"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/rl-gh/versions/1.0.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/o/rl-gh"}, "relationType": "SOURCE_REPO"}]
        },
        f"{DEPS}/systems/npm/packages/fb-gh/versions/1.0.0": {
            "relatedProjects": [{"projectKey": {"id": "github.com/o/fb-gh"}, "relationType": "SOURCE_REPO"}]
        },
        # GitHub API responses
        f"{clients.GITHUB_API}/repos/o/app": {"full_name": "o/app"},
        f"{clients.GITHUB_API}/repos/qix-/color-convert": {"full_name": "Qix-/color-convert"},
        f"{clients.GITHUB_API}/repos/gozala/events": {"full_name": "browserify/events"},
        f"{clients.GITHUB_API}/repos/o/fb-gh": {"full_name": "O/fb-gh"},
        # Scorecard responses
        f"{clients.SCORECARD}/projects/github.com/o/app": {"score": 7.5, "date": "2026-12-01", "checks": []},
        f"{clients.SCORECARD}/projects/github.com/Qix-/color-convert": {"score": 3.3, "date": "2026-11-30", "checks": []},
        f"{clients.SCORECARD}/projects/github.com/browserify/events": {"score": 3.5, "date": "2026-11-30", "checks": []},
        f"{clients.SCORECARD}/projects/github.com/o/rl-gh": {"score": 6.0, "date": "2026-12-01", "checks": []},
        # fb-gh: recovered O/fb-gh returns Scorecard 404 -> falls back to canonical o/fb-gh
        f"{clients.SCORECARD}/projects/github.com/o/fb-gh": {"score": 4.1, "date": "2022-08-15", "checks": []},
    }

    class GHWorld(FakeFetcher):
        def get(self, url):
            if url == f"{clients.GITHUB_API}/repos/o/rl-gh":
                raise FetchError("rate limit", code=429, rate_limited=True)
            return super().get(url)

    f = GHWorld(gets, post_fn=lambda url, body: {"results": [{} for _ in body["queries"]]})
    snap = collect_snapshot(f, [("npm", "app")], workers=1, now=None, github_token="tok")

    # Deduplication: only 1 GitHub API call for color-convert despite 2 versions
    gh_calls = [u for u in f.get_calls if u.startswith(clients.GITHUB_API)]
    assert gh_calls.count(f"{clients.GITHUB_API}/repos/qix-/color-convert") == 1

    # Casing-only recovery
    cc = snap["scorecards"]["github.com/qix-/color-convert"]
    assert cc["status"] == "ok" and cc["score"] == 3.3
    assert cc["github_api_status"] == "ok"
    assert cc["github_full_name"] == "github.com/Qix-/color-convert"
    assert cc["identity_relation"] == "casing_only"
    assert cc["casing_source"] == "github_api"
    assert cc["queried_repo"] == "github.com/Qix-/color-convert"
    assert cc["canonical_fallback"] is False

    # Repository transfer preserves canonical key
    ev = snap["scorecards"]["github.com/gozala/events"]
    assert snap["packages"]["npm:events@3.3.0"]["repo"] == "github.com/gozala/events"
    assert ev["status"] == "ok" and ev["score"] == 3.5
    assert ev["github_full_name"] == "github.com/browserify/events"
    assert ev["identity_relation"] == "transferred"
    assert ev["queried_repo"] == "github.com/browserify/events"
    assert ev["canonical_fallback"] is False

    # GitHub 404 does NOT set canonical_fallback=True
    gh404 = snap["scorecards"]["github.com/o/ghost-gh"]
    assert gh404["github_api_status"] == "not_found"
    assert gh404["status"] == "not_found"
    assert gh404["canonical_fallback"] is False
    assert gh404["casing_source"] == "deps_dev_canonical"

    # GitHub 429 records rate_limited and queries deps_dev_canonical
    rl = snap["scorecards"]["github.com/o/rl-gh"]
    assert rl["github_api_status"] == "rate_limited"
    assert rl["status"] == "ok" and rl["score"] == 6.0
    assert rl["canonical_fallback"] is False

    # Scorecard 404 on recovered casing -> explicit canonical fallback
    fb = snap["scorecards"]["github.com/o/fb-gh"]
    assert fb["github_api_status"] == "ok"
    assert fb["github_full_name"] == "github.com/O/fb-gh"
    assert fb["status"] == "ok" and fb["score"] == 4.1
    assert fb["primary_queried_repo"] == "github.com/O/fb-gh"
    assert fb["queried_repo"] == "github.com/o/fb-gh"
    assert fb["canonical_fallback"] is True


def test_snapshot_is_json_serializable():
    json.dumps(collect_snapshot(_fake_world(), [("pypi", "root")]))


# ------------------------------------------------------------------------ SBOM


def test_purl_forms():
    assert sbom.purl("pypi", "Foo_Bar", "1.0") == "pkg:pypi/foo-bar@1.0"
    assert sbom.purl("npm", "@scope/pkg", "1.2.3") == "pkg:npm/%40scope/pkg@1.2.3"
    assert sbom.purl("npm", "plain", "1.0.0") == "pkg:npm/plain@1.0.0"
    assert sbom.purl("go", "github.com/spf13/cobra", "v1.8.0") == "pkg:golang/github.com/spf13/cobra@v1.8.0"


def test_cyclonedx_document_shape(snapshot):
    doc = sbom.cyclonedx(snapshot, snapshot["roots"][0])

    assert doc["bomFormat"] == "CycloneDX" and doc["specVersion"] == "1.5"
    assert re.fullmatch(r"urn:uuid:[0-9a-f-]{36}", doc["serialNumber"])
    assert doc["metadata"]["component"]["purl"] == "pkg:pypi/a@1"
    purls = {c["purl"] for c in doc["components"]}
    assert purls == {"pkg:pypi/b@1", "pkg:pypi/c@1", "pkg:pypi/d@1", "pkg:pypi/e@1"}

    refs = {c["bom-ref"] for c in doc["components"]} | {doc["metadata"]["component"]["bom-ref"]}
    for dep in doc["dependencies"]:
        assert dep["ref"] in refs
        assert set(dep["dependsOn"]) <= refs
    by_ref = {d["ref"]: d["dependsOn"] for d in doc["dependencies"]}
    assert by_ref["pkg:pypi/a@1"] == ["pkg:pypi/b@1", "pkg:pypi/c@1"]


def test_cyclonedx_carries_scorecard_and_advisory_properties(snapshot):
    doc = sbom.cyclonedx(snapshot, snapshot["roots"][0])
    props = {c["name"]: {p["name"]: p["value"] for p in c["properties"]} for c in doc["components"]}

    assert props["d"]["openssf:scorecard-score"] == "2.0"
    assert props["d"]["osv:advisories"] == "GHSA-d"
    assert props["e"]["openssf:scorecard-unknown"] == "no_github_repo"
    assert props["b"]["bear:relation"] == "direct"


def test_pkg_key():
    assert pkg_key("npm", "@s/p", "1.0.0") == "npm:@s/p@1.0.0"
