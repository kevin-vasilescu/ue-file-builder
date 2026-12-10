import json
from pathlib import Path

import pytest

from ue_file import risk
from ue_file.cli import main
from ue_file.loader import DataError, load_project, load_results
from ue_file.stats import discovery_probability, participants_needed, wilson_interval, zero_event_upper_bound
from ue_file.trace import trace_rows
from ue_file.verification import analyse

FX = Path(__file__).parent / "fixtures" / "small"


def test_levels():
    assert risk.level(5 * 3) == "UNACCEPTABLE"  # 15
    assert risk.level(3 * 3) == "TOLERABLE"  # 9
    assert [risk.level(v) for v in (4, 5, 9, 10)] == ["ACCEPTABLE", "TOLERABLE", "TOLERABLE", "UNACCEPTABLE"]
    assert [risk.level(v, 6, 12) for v in (6, 7, 11, 12)] == ["ACCEPTABLE", "TOLERABLE", "TOLERABLE", "UNACCEPTABLE"]


def test_discovery():
    assert discovery_probability(0.1, 15) == pytest.approx(0.794109, abs=1e-6)
    assert discovery_probability(0.31, 5) == pytest.approx(0.843597, abs=1e-6)
    assert discovery_probability(0.5, 1) == 0.5
    for p, c, n in ((0.1, 0.95, 29), (0.31, 0.85, 6), (0.5, 0.5, 1), (0.1, 0.9, 22), (0.25, 0.99, 17), (0.05, 0.95, 59)):
        assert participants_needed(p, c) == n


def test_bounds():
    assert zero_event_upper_bound(15) == pytest.approx(0.1810, abs=5e-5)
    assert zero_event_upper_bound(30) == pytest.approx(0.0950, abs=5e-5)
    assert zero_event_upper_bound(59) == pytest.approx(0.0495, abs=5e-5)
    assert zero_event_upper_bound(58) == pytest.approx(0.0503, abs=5e-5)
    assert zero_event_upper_bound(6) == pytest.approx(0.3930, abs=5e-5)
    assert zero_event_upper_bound(0) is None and wilson_interval(0, 0) is None
    lo, hi = wilson_interval(1, 15)
    assert (round(lo, 4), round(hi, 4)) == (0.0119, 0.2982)
    lo, hi = wilson_interval(1, 6)
    assert (round(lo, 4), round(hi, 4)) == (0.0301, 0.5635)


def _small():
    p = load_project(FX / "penflow.ue.json")
    return p, load_results(FX / "penflow.results.csv", p)


def test_example4():
    p, r = _small()
    a = analyse(p, r)
    h = {x["id"]: x for x in a["hazards"]}
    assert (h["H1"]["initial"], h["H1"]["residual"]) == (15, 10)
    assert (h["H2"]["initial"], h["H2"]["residual"]) == (9, 6)
    assert (h["H3"]["initial"], h["H3"]["residual"]) == (4, 2)
    assert (h["H4"]["initial"], h["H4"]["residual"]) == (12, 8)
    assert a["critical"] == ["T2"]
    assert {m["id"]: m["status"] for m in a["mitigations"]} == {
        "M1": "EVIDENCE_OF_PROBLEMS", "M2": "EVIDENCE_OF_PROBLEMS", "M3": "VERIFIED", "M4": "NOT_VERIFIED"}
    assert len(a["blockers"]) == 4 and not a["ready"]
    assert a["warnings"] == ["H4 has no linked task"]
    assert len(trace_rows(p, r)) == 4


def test_ready():
    p = load_project(FX / "ready.ue.json")
    assert analyse(p, load_results(FX / "ready.results.csv", p))["ready"]


def test_cli(capsys, tmp_path):
    args = [str(FX / "penflow.ue.json"), "--results", str(FX / "penflow.results.csv")]
    assert main(["check", *args]) == 0
    assert "NOT READY. 4 blockers" in capsys.readouterr().out
    assert main(["check", *args, "--fail-on-blocker"]) == 3
    ready = [str(FX / "ready.ue.json"), "--results", str(FX / "ready.results.csv"), "--fail-on-blocker"]
    assert main(["check", *ready]) == 0
    assert main(["plan", "--p", "0.1"]) == 0
    assert "29" in capsys.readouterr().out
    assert main(["bound", "--n", "15"]) == 0
    assert "0.1810" in capsys.readouterr().out
    assert main(["bound", "--n", "15", "--events", "1"]) == 0
    assert "[0.0119, 0.2982]" in capsys.readouterr().out
    assert main(["plan", "--p", "1.5"]) == 2
    assert main(["sample", "--out", str(tmp_path / "s")]) == 0
    assert main(["build", *args, "--out-dir", str(tmp_path / "o")]) == 0
    first = {f.name: f.read_bytes() for f in (tmp_path / "o").iterdir()}
    assert main(["build", *args, "--out-dir", str(tmp_path / "o2")]) == 0
    assert first == {f.name: f.read_bytes() for f in (tmp_path / "o2").iterdir()}
    assert len(first) == 9


def test_invalid(tmp_path):
    good = json.loads((FX / "penflow.ue.json").read_text())
    cases = {}
    for name, edit in {
        "schema": lambda d: d.update(schema=2),
        "severity": lambda d: d["hazards"][0].update(severity=9),
        "residual": lambda d: d["hazards"][0].update(residual_probability=5),
        "task": lambda d: d["hazards"][0].update(tasks=["T9"]),
        "nohaz": lambda d: d.update(hazards=[]),
        "dup": lambda d: d["tasks"][1].update(id="T1"),
    }.items():
        data = json.loads(json.dumps(good))
        edit(data)
        cases[name] = data
    for name, data in cases.items():
        f = tmp_path / f"{name}.json"
        f.write_text(json.dumps(data))
        with pytest.raises(DataError):
            load_project(f)
    f = tmp_path / "x.json"
    f.write_text("{bad")
    assert main(["validate", str(f)]) == 1


def test_results_errors(tmp_path):
    p, _ = _small()
    text = (FX / "penflow.results.csv").read_text()
    for name, t in {
        "outcome": text.replace("use_error", "oops", 1),
        "dup": text + "S1,P01,patient,T1,success,\n",
        "group": text.replace("S1,P01,patient,T1", "S1,P01,other,T1", 1),
    }.items():
        f = tmp_path / f"{name}.csv"
        f.write_text(t)
        with pytest.raises(DataError):
            load_results(f, p)
    bom = tmp_path / "bom.csv"
    bom.write_bytes(b"\xef\xbb\xbf" + text.replace("\n", "\r\n").encode())
    assert len(load_results(bom, p)) == 18
