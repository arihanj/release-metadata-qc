"""Runs the checker on every sample release and compares it with its ANSWER_KEY.md."""
import time

import pytest

from conftest import SAMPLES, TODAY
from qc.ai_review import review
from qc.check import run_checks
from qc.loader import load_release


def answer_key(name: str) -> list[dict]:
    rows = []
    for line in (SAMPLES / name / "ANSWER_KEY.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells[0].isdigit():
            rows.append({"n": int(cells[0]), "location": cells[1], "field": cells[2], "rule": cells[3]})
    return rows


def found(name: str, ai: bool = False):
    release, tracks = load_release(SAMPLES / name)
    issues = run_checks(release, tracks, today=TODAY)
    return issues + (review(release, tracks).issues if ai else [])


def test_answer_keys_are_complete():
    assert [r["n"] for r in answer_key("messy_album")] == list(range(1, 16))
    assert len(answer_key("single")) == 2
    assert answer_key("clean_ep") == []


@pytest.mark.parametrize("name,ai", [("messy_album", False), ("single", True)])
def test_every_planted_error_is_found(name, ai):
    issues = {(i.rule_id, i.location, i.field) for i in found(name, ai)}
    missing = [r for r in answer_key(name) if (r["rule"], r["location"], r["field"]) not in issues]
    assert missing == []


def test_messy_album_has_nothing_unplanted():
    assert len(found("messy_album")) == 15


def test_clean_ep_has_zero_errors_and_zero_warnings():
    assert found("clean_ep", ai=True) == []


def test_single_is_clean_for_rules_and_ai_never_blocks():
    assert found("single") == []
    assert {i.severity for i in found("single", ai=True)} <= {"note", "warning"}


def test_full_check_without_ai_is_under_two_seconds():
    start = time.perf_counter()
    found("messy_album")
    assert time.perf_counter() - start < 2.0
