"""Markdown documents."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from ue_file.stats import cell_stats
from ue_file.trace import trace_rows
from ue_file.verification import analyse, summative_ids

FOOTER = (
    "This is an organizing and analysis aid. It does not make a device compliant with IEC 62366-1, "
    "ISO 14971, or any FDA or EU requirement, and it does not replace a quality-system process, "
    "qualified human factors and risk-management judgment, or regulatory advice. Risk-acceptance "
    "thresholds are illustrative defaults that each manufacturer must define. Sample devices are FICTIONAL."
)


def _fmt(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.4f}"


def _table(head: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join("---" for _ in head) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def _control(project: dict[str, Any], doc_no: int, title: str, source: Path) -> str:
    dev = project["device"]
    slug = "".join(c if c.isalnum() else "-" for c in dev["name"].upper()).strip("-")
    digest = hashlib.sha256(source.read_bytes()).hexdigest()[:12]
    return _table(["Field", "Value"], [
        ["Document id", f"{slug}-UEF-{doc_no:02d}"], ["Title", title],
        ["Device", f"{dev['name']} {dev['version']}"], ["Document version", "1.0"], ["Status", "DRAFT"],
        ["Source", f"{source.name} (sha256 {digest})"], ["Fictional", str(bool(dev.get("fictional"))).lower()],
    ])


def _doc(project: dict[str, Any], no: int, title: str, body: str, source: Path) -> str:
    return f"# {title}\n\n{_control(project, no, title, source)}\n\n{body}\n\n---\n\n{FOOTER}\n"


def result_rows(project: dict[str, Any], results: list[dict[str, str]]) -> list[list[str]]:
    """Per-task summative statistics rows."""
    summ = summative_ids(project)
    rows = []
    for t in sorted(project["tasks"], key=lambda x: x["id"]):
        st = cell_stats([r for r in results if r["task"] == t["id"] and r["study"] in summ])
        iv = "n/a" if st["interval"] is None else f"[{st['interval'][0]:.4f}, {st['interval'][1]:.4f}]"
        rows.append([t["id"], t["name"], str(st["n"]), _fmt(st["success_rate"]), _fmt(st["use_error_rate"]), iv, st["method"]])
    return rows


def build_markdown(project: dict[str, Any], results: list[dict[str, str]], source: Path) -> dict[str, str]:
    """Return file name -> Markdown text."""
    a = analyse(project, results)
    dev = project["device"]
    verdict = "READY" if a["ready"] else "NOT READY"
    fic = " (fictional)" if dev.get("fictional") else ""
    bl = "\n".join(f"- {b}" for b in a["blockers"]) or "- none"
    wl = "\n".join(f"- {b}" for b in a["warnings"]) or "- none"
    hz = [[h["id"], h["description"], f"{h['initial']} {h['initial_level']}", f"{h['residual']} {h['residual_level']}"] for h in a["hazards"]]
    tr = [[r["hazard"], r["task"], r["mitigation"], r["verification"], r["outcomes"]] for r in trace_rows(project, results)]
    docs = {
        "00-index": ("Index", f"**Verdict: {verdict}**{fic}\n\n- Blockers: {len(a['blockers'])}\n- Warnings: {len(a['warnings'])}\n- Hazards: {len(a['hazards'])}\n- Tasks: {len(project['tasks'])}\n- Critical tasks: {', '.join(a['critical']) or 'none'}"),
        "01-use-specification": ("Use Specification", f"Intended use: {dev['intended_use']}\n\nIntended users: {dev['intended_users']}\n\nUse environment: {dev['use_environment']}"),
        "02-user-groups": ("User Groups", _table(["Id", "Name", "Description"], [[g["id"], g["name"], g["description"]] for g in project["user_groups"]])),
        "03-task-analysis": ("Task Analysis", "\n\n".join(f"## {t['id']} {t['name']}\n\n{t['scenario']}\n\n" + "\n".join(f"{i}. {s}" for i, s in enumerate(t["steps"], 1)) + f"\n\nSuccess criteria: {t['success_criteria']}" for t in project["tasks"])),
        "04-use-related-risk-analysis": ("Use-Related Risk Analysis", _table(["Hazard", "Description", "Initial", "Residual"], hz)),
        "06-traceability-matrix": ("Traceability Matrix", _table(["Hazard", "Task", "Mitigation", "Verification", "Outcomes"], tr)),
        "08-results-summary": ("Results Summary", _table(["Task", "Name", "n", "Success rate", "Use-error rate", "Interval", "Method"], result_rows(project, results))),
        "09-verification-status": ("Verification Status", _table(["Mitigation", "Hazard", "Status", "Verified by"], [[m["id"], m["hazard"], m["status"], ", ".join(m["verified_by"]) or "none"] for m in a["mitigations"]])),
        "10-readiness-summary": ("Readiness Summary", f"**Verdict: {verdict}**\n\n## Blockers\n\n{bl}\n\n## Warnings\n\n{wl}"),
    }
    return {f"{k}.md": _doc(project, int(k[:2]), t, b, source) for k, (t, b) in docs.items()}
