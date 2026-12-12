import json
import re

from bear_pilot import clients, sbom
from bear_pilot.collect import _depths, collect_snapshot, pkg_key
from bear_pilot.clients import FetchError
from test_clients import FakeFetcher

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
