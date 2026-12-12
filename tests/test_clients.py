import io
import json
import urllib.error

import pytest

from bear_pilot import clients
from bear_pilot.clients import FetchError, Fetcher


class FakeFetcher:
    def __init__(self, gets=None, post_fn=None):
        self.gets = gets or {}
        self.post_fn = post_fn
        self.get_calls = []

    def get(self, url):
        self.get_calls.append(url)
        return self.gets.get(url)

    def post(self, url, body):
        return self.post_fn(url, body)


def test_normalize_repo():
    assert clients.normalize_repo("github.com/Psf/Requests") == "github.com/psf/requests"
    assert clients.normalize_repo("github.com/o/r.git") == "github.com/o/r"
    assert clients.normalize_repo("gitlab.com/o/r") is None
    assert clients.normalize_repo("github.com/onlyowner") is None


def test_default_version_prefers_flagged_default():
    f = FakeFetcher(
        {
            f"{clients.DEPS_DEV}/systems/pypi/packages/x": {
                "versions": [
                    {"versionKey": {"version": "1.0"}, "isDefault": False},
                    {"versionKey": {"version": "2.0"}, "isDefault": True},
                    {"versionKey": {"version": "3.0b1"}},
                ]
            }
        }
    )
    assert clients.default_version(f, "pypi", "x") == "2.0"


def test_go_module_paths_are_url_encoded():
    f = FakeFetcher({})
    clients.default_version(f, "go", "github.com/spf13/cobra")
    assert f.get_calls == [f"{clients.DEPS_DEV}/systems/go/packages/github.com%2Fspf13%2Fcobra"]


def test_dependency_graph_parses_nodes_and_edges():
    url = f"{clients.DEPS_DEV}/systems/npm/packages/%40scope%2Fpkg/versions/1.0.0:dependencies"
    f = FakeFetcher(
        {
            url: {
                "nodes": [
                    {"versionKey": {"system": "NPM", "name": "@scope/pkg", "version": "1.0.0"}, "relation": "SELF"},
                    {"versionKey": {"system": "NPM", "name": "dep", "version": "2.0.0"}, "relation": "DIRECT", "errors": ["x"]},
                ],
                "edges": [{"fromNode": 0, "toNode": 1}],
            }
        }
    )
    graph = clients.dependency_graph(f, "npm", "@scope/pkg", "1.0.0")

    assert graph["nodes"][0]["system"] == "npm"
    assert graph["nodes"][1]["errors"] == ["x"]
    assert graph["edges"] == [[0, 1]]


def test_source_repo_prefers_source_repo_relation():
    url = f"{clients.DEPS_DEV}/systems/pypi/packages/x/versions/1"
    f = FakeFetcher(
        {
            url: {
                "relatedProjects": [
                    {"projectKey": {"id": "github.com/other/fork"}, "relationType": "ISSUE_TRACKER"},
                    {"projectKey": {"id": "github.com/Real/Repo"}, "relationType": "SOURCE_REPO"},
                ]
            }
        }
    )
    assert clients.source_repo(f, "pypi", "x", "1") == "github.com/real/repo"


def test_source_repo_none_when_no_github_project():
    url = f"{clients.DEPS_DEV}/systems/pypi/packages/x/versions/1"
    f = FakeFetcher({url: {"relatedProjects": [{"projectKey": {"id": "gitlab.com/a/b"}}]}})
    assert clients.source_repo(f, "pypi", "x", "1") is None


def test_scorecard_maps_checks_and_treats_missing_score_as_absent():
    f = FakeFetcher(
        {
            f"{clients.SCORECARD}/projects/github.com/o/r": {
                "score": 6.4,
                "date": "2026-11-30",
                "checks": [{"name": "Code-Review", "score": 3}, {"name": "Maintained", "score": -1}],
            },
            f"{clients.SCORECARD}/projects/github.com/o/empty": {"score": None},
        }
    )
    assert clients.scorecard(f, "github.com/o/r") == {"score": 6.4, "date": "2026-11-30", "checks": {"Code-Review": 3, "Maintained": -1}}
    assert clients.scorecard(f, "github.com/o/empty") is None
    assert clients.scorecard(f, "github.com/o/missing") is None


def test_osv_batch_keeps_order_strips_go_prefix_and_chunks():
    seen = []

    def post(url, body):
        seen.append(body["queries"])
        return {"results": [{"vulns": [{"id": f"ID-{q['package']['name']}"}]} if q["package"]["name"] != "clean" else {} for q in body["queries"]]}

    f = FakeFetcher(post_fn=post)
    out = clients.osv_batch(f, [("go", "mod/x", "v1.2.3"), ("pypi", "clean", "1.0"), ("npm", "y", "2.0.0")])

    assert out == [["ID-mod/x"], [], ["ID-y"]]
    assert seen[0][0] == {"package": {"name": "mod/x", "ecosystem": "Go"}, "version": "1.2.3"}
    assert seen[0][1]["package"]["ecosystem"] == "PyPI"

    seen.clear()
    clients.osv_batch(f, [("npm", f"p{i}", "1.0.0") for i in range(1100)])
    assert [len(c) for c in seen] == [500, 500, 100]


def test_osv_batch_refuses_misaligned_response():
    f = FakeFetcher(post_fn=lambda url, body: {"results": []})
    with pytest.raises(FetchError):
        clients.osv_batch(f, [("npm", "y", "1.0.0")])


class _Resp:
    def __init__(self, payload):
        self._payload = payload

    def read(self):
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _http_error(code):
    return urllib.error.HTTPError("http://x", code, "err", {}, io.BytesIO(b""))


def test_fetcher_maps_404_to_none(monkeypatch):
    def fake_urlopen(req, timeout):
        raise _http_error(404)

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    assert Fetcher(retries=0).get("http://x") is None


def test_fetcher_retries_transient_errors_then_succeeds(monkeypatch):
    attempts = {"n": 0}

    def fake_urlopen(req, timeout):
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise _http_error(503)
        return _Resp({"ok": True})

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    assert Fetcher(retries=4, backoff=0).get("http://x") == {"ok": True}
    assert attempts["n"] == 3


def test_fetcher_raises_instead_of_reporting_no_data_when_service_keeps_failing(monkeypatch):
    def fake_urlopen(req, timeout):
        raise _http_error(500)

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    with pytest.raises(FetchError):
        Fetcher(retries=2, backoff=0).get("http://x")


def test_fetcher_does_not_retry_client_errors(monkeypatch):
    attempts = {"n": 0}

    def fake_urlopen(req, timeout):
        attempts["n"] += 1
        raise _http_error(400)

    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)
    with pytest.raises(FetchError):
        Fetcher(retries=3, backoff=0).get("http://x")
    assert attempts["n"] == 1
