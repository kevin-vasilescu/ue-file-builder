"""Traceability rows."""

from __future__ import annotations

from typing import Any

from ue_file.stats import cell_stats
from ue_file.verification import analyse, summative_ids


def trace_rows(project: dict[str, Any], results: list[dict[str, str]]) -> list[dict[str, str]]:
    """Hazard -> task -> mitigation -> verification rows with explicit none markers."""
    status = {m["id"]: m["status"] for m in analyse(project, results)["mitigations"]}
    summ = summative_ids(project)
    out: list[dict[str, str]] = []
    for h in sorted(project["hazards"], key=lambda x: x["id"]):
        tasks = sorted(h["tasks"]) or ["none"]
        mits = sorted(h["mitigations"], key=lambda x: x["id"]) or [None]
        for t in tasks:
            for m in mits:
                ver = "none"
                if m is not None and m["verified_by"]:
                    ver = status[m["id"]]
                outc = "none"
                if t != "none":
                    rows = [r for r in results if r["task"] == t and r["study"] in summ]
                    if rows:
                        c = cell_stats(rows)["counts"]
                        outc = ", ".join(f"{k}={v}" for k, v in c.items() if v)
                out.append({"hazard": h["id"], "task": t, "mitigation": m["id"] if m else "none",
                            "verification": ver, "outcomes": outc})
    return out
