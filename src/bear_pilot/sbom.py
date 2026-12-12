"""CycloneDX 1.5 SBOMs from a snapshot (one per root), ingestible by tools such as GUAC."""

from __future__ import annotations

import uuid
from typing import Any
from urllib.parse import quote

from .analyze import package_info

_PURL_TYPE = {"pypi": "pypi", "npm": "npm", "go": "golang"}


def purl(system: str, name: str, version: str) -> str:
    kind = _PURL_TYPE[system]
    if system == "pypi":
        name = name.lower().replace("_", "-").replace(".", "-")
    if system == "npm" and name.startswith("@"):
        scope, _, rest = name.partition("/")
        path = f"{quote(scope, safe='')}/{quote(rest, safe='')}"
    else:
        path = "/".join(quote(part, safe="") for part in name.split("/"))
    return f"pkg:{kind}/{path}@{quote(version, safe='')}"


def _split(key: str) -> tuple[str, str, str]:
    system, rest = key.split(":", 1)
    name, version = rest.rsplit("@", 1)
    return system, name, version


def cyclonedx(snapshot: dict[str, Any], root: dict[str, Any]) -> dict[str, Any]:
    refs = {n["key"]: purl(*_split(n["key"])) for n in root["nodes"]}
    components = []
    for n in root["nodes"][1:]:
        system, name, version = _split(n["key"])
        info = package_info(snapshot, n["key"])
        props = [{"name": "bear:relation", "value": n["relation"].lower()}]
        if n.get("depth") is not None:
            props.append({"name": "bear:depth", "value": str(n["depth"])})
        if info["repo"]:
            props.append({"name": "bear:source-repo", "value": info["repo"]})
        if info["score"] is not None:
            props.append({"name": "openssf:scorecard-score", "value": str(info["score"])})
        else:
            props.append({"name": "openssf:scorecard-unknown", "value": info["unknown"] or "unknown"})
        if info["osv"]:
            props.append({"name": "osv:advisories", "value": ",".join(info["osv"])})
        components.append(
            {"type": "library", "bom-ref": refs[n["key"]], "name": name, "version": version, "purl": refs[n["key"]], "properties": props}
        )

    depends: dict[str, list[str]] = {ref: [] for ref in refs.values()}
    for a, b in root["edges"]:
        if refs[b] not in depends[refs[a]]:
            depends[refs[a]].append(refs[b])

    system, name, version = _split(root["id"])
    root_ref = refs[root["id"]]
    return {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "serialNumber": f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, root['id'] + snapshot['meta']['collected_at'])}",
        "version": 1,
        "metadata": {
            "timestamp": snapshot["meta"]["collected_at"],
            "tools": {"components": [{"type": "application", "name": "bear-inherited-risk-pilot", "version": snapshot["meta"]["tool_version"]}]},
            "component": {"type": "library", "bom-ref": root_ref, "name": name, "version": version, "purl": root_ref},
        },
        "components": components,
        "dependencies": [{"ref": ref, "dependsOn": sorted(deps)} for ref, deps in sorted(depends.items())],
    }
