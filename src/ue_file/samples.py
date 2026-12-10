"""Bundled fictional sample devices."""

from __future__ import annotations

from importlib import resources
from pathlib import Path

SLUGS = ("penflow",)


def write_samples(out: Path) -> list[Path]:
    """Write bundled sample files to out and return their paths."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    base = resources.files("ue_file").joinpath("data/samples")
    for slug in SLUGS:
        for suffix in (".ue.json", ".results.csv"):
            target = out / f"{slug}{suffix}"
            target.write_bytes(base.joinpath(f"{slug}{suffix}").read_bytes())
            written.append(target)
    return written
