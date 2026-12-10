"""Command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from ue_file import __version__
from ue_file.loader import DataError, load_project, load_results
from ue_file.report.markdown import build_markdown
from ue_file.samples import write_samples
from ue_file.stats import discovery_probability, participants_needed, wilson_interval, zero_event_upper_bound
from ue_file.verification import analyse


def _load(args: argparse.Namespace) -> tuple[dict[str, Any], list[dict[str, str]]]:
    project = load_project(Path(args.project))
    return project, load_results(Path(args.results), project)


def _headline(project: dict[str, Any], a: dict[str, Any]) -> str:
    d = project["device"]
    fic = " (fictional)" if d.get("fictional") else ""
    head = f"{d['name']} v{d['version']}{fic}: "
    if a["ready"]:
        return head + "READY. 0 blockers."
    return head + f"NOT READY. {len(a['blockers'])} blockers: " + "; ".join(a["blockers"])


def cmd_check(args: argparse.Namespace) -> int:
    project, results = _load(args)
    a = analyse(project, results)
    print(_headline(project, a))
    print("Blockers:")
    for b in a["blockers"] or ["none"]:
        print(f"  - {b}")
    print("Warnings:")
    for b in a["warnings"] or ["none"]:
        print(f"  - {b}")
    return 3 if args.fail_on_blocker and a["blockers"] else 0


def cmd_build(args: argparse.Namespace) -> int:
    project, results = _load(args)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    docs = build_markdown(project, results, Path(args.project))
    for name, text in docs.items():
        (out / name).write_text(text, encoding="utf-8", newline="\n")
    print(_headline(project, analyse(project, results)))
    print(f"Wrote {len(docs)} files to {out}")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    if not 0 < args.p < 1 or not 0 < args.confidence < 1:
        print("error: --p and --confidence must be in (0, 1)", file=sys.stderr)
        return 2
    n = participants_needed(args.p, args.confidence)
    print(f"Participants needed per group: {n}")
    print(f"Total for {args.groups} group(s): {n * args.groups}")
    for k in (5, 10, 15, 20, 30):
        print(f"  n={k}: discovery probability {discovery_probability(args.p, k):.6f}")
    return 0


def cmd_bound(args: argparse.Namespace) -> int:
    if args.n < 1 or not 0 <= args.events <= args.n:
        print("error: need n >= 1 and 0 <= events <= n", file=sys.stderr)
        return 2
    if args.events == 0:
        b = zero_event_upper_bound(args.n, args.confidence)
        print(f"Exact upper bound for 0 events in {args.n}: {b:.4f}")
    else:
        lo, hi = wilson_interval(args.events, args.n, args.confidence) or (0.0, 0.0)
        print(f"Wilson interval for {args.events} of {args.n}: [{lo:.4f}, {hi:.4f}]")
    if args.target is not None:
        print(f"Participants needed for bound <= {args.target}: {participants_needed(args.target, args.confidence)}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    project = load_project(Path(args.project))
    if args.results:
        load_results(Path(args.results), project)
    print("OK: no problems found")
    return 0


def cmd_sample(args: argparse.Namespace) -> int:
    for p in write_samples(Path(args.out)):
        print(f"wrote {p}")
    return 0


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="uefile", description="Usability engineering document set and readiness verdict.")
    ap.add_argument("--version", action="version", version=f"uefile {__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("build", cmd_build)):
        p = sub.add_parser(name)
        p.add_argument("project")
        p.add_argument("--results", required=True)
        if name == "check":
            p.add_argument("--fail-on-blocker", action="store_true")
        else:
            p.add_argument("--out-dir", required=True)
        p.set_defaults(fn=fn)
    p = sub.add_parser("plan")
    p.add_argument("--p", type=float, required=True)
    p.add_argument("--confidence", type=float, default=0.95)
    p.add_argument("--groups", type=int, default=1)
    p.set_defaults(fn=cmd_plan)
    p = sub.add_parser("bound")
    p.add_argument("--n", type=int, required=True)
    p.add_argument("--events", type=int, default=0)
    p.add_argument("--confidence", type=float, default=0.95)
    p.add_argument("--target", type=float)
    p.set_defaults(fn=cmd_bound)
    p = sub.add_parser("validate")
    p.add_argument("project")
    p.add_argument("--results")
    p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("sample")
    p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_sample)
    return ap


def main(argv: list[str] | None = None) -> int:
    """Entry point; returns the exit code."""
    try:
        args = parser().parse_args(argv)
    except SystemExit as exc:
        return int(exc.code) if isinstance(exc.code, int) else 2
    try:
        return int(args.fn(args))
    except DataError as exc:
        for p in exc.problems:
            print(f"error: {p}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
