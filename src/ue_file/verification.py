"""Mitigation verification and readiness."""

from __future__ import annotations

from typing import Any

from ue_file import risk
from ue_file.stats import cell_stats

NOT_VERIFIED = "NOT_VERIFIED"
INSUFFICIENT = "INSUFFICIENT_SAMPLE"
PROBLEMS = "EVIDENCE_OF_PROBLEMS"
VERIFIED = "VERIFIED"


def summative_ids(project: dict[str, Any]) -> set[str]:
    """Ids of summative studies."""
    return {s["id"] for s in project["studies"] if s["type"] == "summative"}


def _rows(results: list[dict[str, str]], studies: set[str], task: str, group: str | None = None) -> list[dict[str, str]]:
    return [r for r in results if r["study"] in studies and r["task"] == task and (group is None or r["group"] == group)]


def mitigation_status(project: dict[str, Any], results: list[dict[str, str]], mit: dict[str, Any]) -> str:
    """Status of one mitigation, by precedence."""
    summ = summative_ids(project)
    tasks = {t["id"]: t for t in project["tasks"]}
    vb = mit["verified_by"]
    if not vb or not any(_rows(results, summ, t) for t in vb):
        return NOT_VERIFIED
    need = project["settings"]["min_participants_per_group"]
    for t in vb:
        for g in tasks[t]["user_groups"]:
            for s in summ:
                n = cell_stats([r for r in results if r["study"] == s and r["task"] == t and r["group"] == g])["n"]
                if n < need:
                    return INSUFFICIENT
    for t in vb:
        st = cell_stats(_rows(results, summ, t))
        if st["use_error_events"] > 0 or st["counts"]["close_call"] > 0:
            return PROBLEMS
    return VERIFIED


def analyse(project: dict[str, Any], results: list[dict[str, str]]) -> dict[str, Any]:
    """Compute hazard levels, mitigation statuses, blockers and warnings."""
    s = project["settings"]
    am, um = s["acceptable_max"], s["unacceptable_min"]
    crit = risk.critical_tasks(project["hazards"])
    summ = summative_ids(project)
    hz, blockers, warnings = [], [], []
    mits = []
    for h in sorted(project["hazards"], key=lambda x: x["id"]):
        i = risk.score(h["severity"], h["probability"])
        r = risk.score(h["severity"], h["residual_probability"])
        row = {"id": h["id"], "description": h["description"], "initial": i, "initial_level": risk.level(i, am, um),
               "residual": r, "residual_level": risk.level(r, am, um)}
        hz.append(row)
        if row["residual_level"] == risk.UNACCEPTABLE:
            blockers.append(f"{h['id']} residual risk is UNACCEPTABLE")
        if not h["tasks"]:
            warnings.append(f"{h['id']} has no linked task")
        if h["mitigations"] and h["residual_probability"] == h["probability"]:
            warnings.append(f"{h['id']} residual equals initial although mitigations exist")
        for m in sorted(h["mitigations"], key=lambda x: x["id"]):
            st = mitigation_status(project, results, m)
            mits.append({"id": m["id"], "hazard": h["id"], "status": st, "verified_by": m["verified_by"]})
            if st != VERIFIED:
                blockers.append(f"{m['id']} is {st}")
    linked = {t for h in project["hazards"] for t in h["tasks"]}
    for t in sorted(project["tasks"], key=lambda x: x["id"]):
        if t["id"] not in linked:
            warnings.append(f"{t['id']} is linked to no hazard")
        if t["id"] in crit and not _rows(results, summ, t["id"]):
            blockers.append(f"{t['id']} is a CRITICAL task with no summative data")
    for g in project["user_groups"]:
        if not any(r["group"] == g["id"] and r["study"] in summ for r in results):
            warnings.append(f"user group {g['id']} has no summative participants")
    for r in results:
        if r["outcome"] not in ("success", "not_attempted") and not r["note"]:
            warnings.append(f"results line {r['line']}: non-success outcome without note")
    if not summ:
        warnings.append("formative-only evidence")
    return {"critical": sorted(crit), "hazards": hz, "mitigations": mits, "blockers": blockers,
            "warnings": warnings, "ready": not blockers}
