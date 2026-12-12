"""Command line: collect a snapshot, analyze it offline, export SBOMs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import analyze as analysis
from . import report, sbom
from .clients import Fetcher
from .collect import collect_snapshot


def _load_roots(path: Path) -> list[tuple[str, str]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [(system, name) for system, names in data.items() for name in names]


def _write_json(path: Path, obj: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def cmd_collect(args: argparse.Namespace) -> int:
    snapshot = collect_snapshot(
        Fetcher(), _load_roots(Path(args.roots)), workers=args.workers, log=lambda m: print(m, file=sys.stderr)
    )
    _write_json(Path(args.out), snapshot)
    skipped = snapshot["meta"]["skipped_roots"]
    print(f"wrote {args.out}: {len(snapshot['roots'])} roots, {len(snapshot['packages'])} package versions, {len(skipped)} skipped")
    return 0


def cmd_analyze(args: argparse.Namespace) -> int:
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    results = analysis.analyze(snapshot, args.weak_below, args.strong_from)
    out = Path(args.out_dir)
    _write_json(out / "results.json", results)
    (out / "report.md").write_text(report.render(results), encoding="utf-8")
    print(f"wrote {out / 'results.json'} and {out / 'report.md'}")
    return 0


def cmd_sbom(args: argparse.Namespace) -> int:
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    out = Path(args.out_dir)
    for root in snapshot["roots"]:
        safe = root["id"].replace(":", "_").replace("/", "_").replace("@", "_")
        _write_json(out / f"{safe}.cdx.json", sbom.cyclonedx(snapshot, root))
    print(f"wrote {len(snapshot['roots'])} CycloneDX 1.5 SBOMs to {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="bear-pilot", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    c = sub.add_parser("collect", help="query deps.dev, Scorecard and OSV and write a snapshot")
    c.add_argument("--roots", default="roots.json")
    c.add_argument("--out", default="data/snapshot.json")
    c.add_argument("--workers", type=int, default=8)
    c.set_defaults(func=cmd_collect)

    a = sub.add_parser("analyze", help="analyze a snapshot offline")
    a.add_argument("--snapshot", default="data/snapshot.json")
    a.add_argument("--out-dir", default="reports")
    a.add_argument("--weak-below", type=float, default=analysis.WEAK_BELOW)
    a.add_argument("--strong-from", type=float, default=analysis.STRONG_FROM)
    a.set_defaults(func=cmd_analyze)

    s = sub.add_parser("sbom", help="export CycloneDX 1.5 SBOMs from a snapshot")
    s.add_argument("--snapshot", default="data/snapshot.json")
    s.add_argument("--out-dir", default="data/sboms")
    s.set_defaults(func=cmd_sbom)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
