from datetime import date
from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parent.parent / "sample_data"
TODAY = date(2026, 12, 21)  # fixed so date rules give the same answer every day


@pytest.fixture(autouse=True)
def _demo_mode(monkeypatch, tmp_path):
    """Tests never touch the network or the real .cache/."""
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    monkeypatch.setattr("qc.ai_review.CACHE_DIR", tmp_path / "cache", raising=False)
