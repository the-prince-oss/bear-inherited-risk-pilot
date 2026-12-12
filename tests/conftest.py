"""Hand-built snapshot used by the offline analysis tests.

Layout
  pypi:a@1  (root, score 8.0)  -> b (direct, 3.0)  -> d (transitive, 2.0, advisory GHSA-d)
                               -> c (direct, 6.0)
                               -> e (transitive, no GitHub repo -> unknown)
  pypi:z@1  (root, score 4.0)  -> d (direct)
  npm:n@1   (root, score 9.0)  -> d2 (direct, same repo as pypi d, so a cross-ecosystem weak repo)
"""

import pytest


def _node(key, relation, depth, errors=0):
    return {"key": key, "relation": relation, "depth": depth, "errors": errors}


@pytest.fixture
def snapshot():
    return {
        "schema": 1,
        "meta": {"collected_at": "2026-01-01T00:00:00Z", "tool_version": "0.1.0", "osv_status": "ok", "skipped_roots": []},
        "roots": [
            {
                "id": "pypi:a@1",
                "system": "pypi",
                "name": "a",
                "version": "1",
                "nodes": [
                    _node("pypi:a@1", "SELF", 0),
                    _node("pypi:b@1", "DIRECT", 1),
                    _node("pypi:c@1", "DIRECT", 1),
                    _node("pypi:d@1", "INDIRECT", 2),
                    _node("pypi:e@1", "INDIRECT", 2),
                ],
                "edges": [["pypi:a@1", "pypi:b@1"], ["pypi:a@1", "pypi:c@1"], ["pypi:b@1", "pypi:d@1"], ["pypi:c@1", "pypi:e@1"]],
            },
            {
                "id": "pypi:z@1",
                "system": "pypi",
                "name": "z",
                "version": "1",
                "nodes": [_node("pypi:z@1", "SELF", 0), _node("pypi:d@1", "DIRECT", 1)],
                "edges": [["pypi:z@1", "pypi:d@1"]],
            },
            {
                "id": "npm:n@1",
                "system": "npm",
                "name": "n",
                "version": "1",
                "nodes": [_node("npm:n@1", "SELF", 0), _node("npm:d2@1", "DIRECT", 1)],
                "edges": [["npm:n@1", "npm:d2@1"]],
            },
        ],
        "packages": {
            "pypi:a@1": {"repo": "github.com/o/a", "repo_status": "ok", "osv": []},
            "pypi:b@1": {"repo": "github.com/o/b", "repo_status": "ok", "osv": []},
            "pypi:c@1": {"repo": "github.com/o/c", "repo_status": "ok", "osv": []},
            "pypi:d@1": {"repo": "github.com/o/d", "repo_status": "ok", "osv": ["GHSA-d"]},
            "pypi:e@1": {"repo": None, "repo_status": "none", "osv": []},
            "pypi:z@1": {"repo": "github.com/o/z", "repo_status": "ok", "osv": []},
            "npm:n@1": {"repo": "github.com/o/n", "repo_status": "ok", "osv": []},
            "npm:d2@1": {"repo": "github.com/o/d", "repo_status": "ok", "osv": []},
        },
        "scorecards": {
            "github.com/o/a": {"status": "ok", "score": 8.0, "checks": {"Code-Review": 9}},
            "github.com/o/b": {"status": "ok", "score": 3.0, "checks": {"Code-Review": 0, "Pinned-Dependencies": 10, "Maintained": -1, "Security-Policy": 0}},
            "github.com/o/c": {"status": "ok", "score": 6.0, "checks": {"Code-Review": 5, "Pinned-Dependencies": 2}},
            "github.com/o/d": {"status": "ok", "score": 2.0, "checks": {"Code-Review": 0, "Pinned-Dependencies": 0}},
            "github.com/o/z": {"status": "ok", "score": 4.0, "checks": {}},
            "github.com/o/n": {"status": "ok", "score": 9.0, "checks": {"Code-Review": 10}},
        },
    }
