"""Run every check on a release and sort the issues: errors first, then by location."""
from datetime import date

from .consistency import run_consistency
from .models import Issue, Release, Track
from .rules import run_rules

SEVERITY_ORDER = {"error": 0, "warning": 1, "note": 2}


def _location_key(loc: str):
    return (0, 0) if loc == "release" else (1, int(loc.split()[-1]) if loc.split()[-1].isdigit() else 0)


def sort_issues(issues: list[Issue]) -> list[Issue]:
    return sorted(issues, key=lambda i: (SEVERITY_ORDER[i.severity], _location_key(i.location), i.rule_id))


def run_checks(release: Release, tracks: list[Track], today: date | None = None) -> list[Issue]:
    """Rules + consistency checks (no AI): free, offline, deterministic."""
    return sort_issues(run_rules(release, tracks, today=today) + run_consistency(release, tracks))
