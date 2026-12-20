from pathlib import Path

import pytest

from qc import config
from qc.loader import load_release, parse_writers

TINY = Path(__file__).parent / "fixtures" / "tiny"


def test_parse_writers():
    writers = parse_writers("Ada Example:Composer:60; Ben Sample:Lyricist:40%")
    assert [(w.name, w.role, w.split_percent) for w in writers] == [
        ("Ada Example", "Composer", 60.0),
        ("Ben Sample", "Lyricist", 40.0),
    ]
    assert parse_writers("") == []


def test_parse_writers_rejects_bad_format():
    with pytest.raises(ValueError):
        parse_writers("Ada Example 60")


def test_load_tiny_release():
    release, tracks = load_release(TINY)
    assert release.primary_artist == "Ada Example"
    assert str(release.release_date) == "2030-01-01"
    assert release.explicit is False
    assert release.cover_art_path.endswith("cover.jpg")
    assert [t.track_number for t in tracks] == [1, 2]
    assert tracks[1].featured_artists == ["Cy Demo"]
    assert tracks[1].producers == ["Ben Sample", "Cy Demo"]
    assert tracks[1].explicit is True


def test_config_defaults(monkeypatch):
    monkeypatch.delenv("DEMO_MODE", raising=False)
    monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    assert config.demo_mode() is True
    assert config.model() == "claude-haiku-5-5"
    monkeypatch.setenv("DEMO_MODE", "false")
    assert config.demo_mode() is False
