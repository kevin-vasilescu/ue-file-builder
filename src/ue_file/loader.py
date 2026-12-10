"""Loading and validation of project and results files."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

from ue_file.stats import OUTCOMES

ID_RE = re.compile(r"^[A-Za-z0-9_.-]+$")
KINDS = ("inherent_safety", "protective_measure", "information_for_safety")
DEFAULTS = {"min_participants_per_group": 15, "acceptable_max": 4, "unacceptable_min": 10}


class DataError(Exception):
    """Raised with a list of human-readable problems."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def _read(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        raise DataError([f"{path.name}: cannot read as UTF-8 ({exc})"]) from exc


def _ids(items: Any, label: str, name: str, errs: list[str]) -> set[str]:
    seen: set[str] = set()
    for it in items:
        i = it.get("id") if isinstance(it, dict) else None
        if not isinstance(i, str) or not ID_RE.match(i):
            errs.append(f"{name}: bad id {i!r} in {label}")
        elif i in seen:
            errs.append(f"{name}: duplicate id {i!r} in {label}")
        else:
            seen.add(i)
    return seen


def load_project(path: Path) -> dict[str, Any]:
    """Load and validate a project file."""
    name = path.name
    text = _read(path)
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DataError([f"{name}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"]) from exc
    if not isinstance(data, dict):
        raise DataError([f"{name}: top level must be an object"])
    errs: list[str] = []
    if data.get("schema") != 1:
        errs.append(f"{name}: schema must be 1")
    for key in ("user_groups", "tasks", "hazards", "studies"):
        if not isinstance(data.get(key), list):
            errs.append(f"{name}: {key} must be a list")
    if not isinstance(data.get("device"), dict):
        errs.append(f"{name}: device must be an object")
    if errs:
        raise DataError(errs)
    if not data["tasks"]:
        errs.append(f"{name}: no tasks")
    if not data["hazards"]:
        errs.append(f"{name}: no hazards")
    s = {**DEFAULTS, **data.get("settings", {})}
    data["settings"] = s
    if not 1 <= s["acceptable_max"] < s["unacceptable_min"] <= 25 or s["min_participants_per_group"] < 1:
        errs.append(f"{name}: settings must satisfy 1 <= acceptable_max < unacceptable_min <= 25")
    groups = _ids(data["user_groups"], "user_groups", name, errs)
    tasks = _ids(data["tasks"], "tasks", name, errs)
    _ids(data["hazards"], "hazards", name, errs)
    _ids(data["studies"], "studies", name, errs)
    for t in data["tasks"]:
        for g in t.get("user_groups", []):
            if g not in groups:
                errs.append(f"{name}: task {t.get('id')} references unknown group {g!r}")
    mids: set[str] = set()
    for h in data["hazards"]:
        hid = h.get("id")
        sev, prob = h.get("severity"), h.get("probability")
        for label, v in (("severity", sev), ("probability", prob)):
            if not isinstance(v, int) or not 1 <= v <= 5:
                errs.append(f"{name}: hazard {hid} {label} must be 1 to 5")
        h.setdefault("tasks", [])
        h.setdefault("mitigations", [])
        for t in h["tasks"]:
            if t not in tasks:
                errs.append(f"{name}: hazard {hid} references unknown task {t!r}")
        if "residual_probability" not in h:
            if h["mitigations"]:
                errs.append(f"{name}: hazard {hid} has mitigations but no residual_probability")
            h["residual_probability"] = prob
        res = h["residual_probability"]
        if not isinstance(res, int) or not 1 <= res <= 5:
            errs.append(f"{name}: hazard {hid} residual_probability must be 1 to 5")
        elif isinstance(prob, int) and res > prob:
            errs.append(f"{name}: hazard {hid} residual_probability exceeds probability")
        for m in h["mitigations"]:
            mid = m.get("id")
            if not isinstance(mid, str) or not ID_RE.match(mid) or mid in mids:
                errs.append(f"{name}: bad or duplicate mitigation id {mid!r}")
            mids.add(str(mid))
            if m.get("type") not in KINDS:
                errs.append(f"{name}: mitigation {mid} has invalid type")
            m.setdefault("verified_by", [])
            for t in m["verified_by"]:
                if t not in tasks:
                    errs.append(f"{name}: mitigation {mid} references unknown task {t!r}")
    if errs:
        raise DataError(errs)
    return data


def load_results(path: Path, project: dict[str, Any]) -> list[dict[str, str]]:
    """Load and validate a results file against a project."""
    name = path.name
    text = _read(path)
    reader = csv.DictReader(text.splitlines())
    cols = {"study", "participant", "group", "task", "outcome", "note"}
    if set(reader.fieldnames or []) != cols:
        raise DataError([f"{name}:1: header must be study,participant,group,task,outcome,note"])
    studies = {s["id"] for s in project["studies"]}
    groups = {g["id"] for g in project["user_groups"]}
    tasks = {t["id"] for t in project["tasks"]}
    rows: list[dict[str, str]] = []
    errs: list[str] = []
    member: dict[tuple[str, str], str] = {}
    seen: set[tuple[str, str, str]] = set()
    for line, row in enumerate(reader, start=2):
        row = {k: (v or "").strip() for k, v in row.items()}
        for key, known in (("study", studies), ("group", groups), ("task", tasks)):
            if row[key] not in known:
                errs.append(f"{name}:{line}: unknown {key} {row[key]!r}")
        if row["outcome"] not in OUTCOMES:
            errs.append(f"{name}:{line}: invalid outcome {row['outcome']!r}")
        pk = (row["study"], row["participant"])
        if member.setdefault(pk, row["group"]) != row["group"]:
            errs.append(f"{name}:{line}: participant {row['participant']} is in two groups")
        rk = (*pk, row["task"])
        if rk in seen:
            errs.append(f"{name}:{line}: duplicate row for {rk}")
        seen.add(rk)
        row["line"] = str(line)
        rows.append(row)
    if errs:
        raise DataError(errs)
    return rows
