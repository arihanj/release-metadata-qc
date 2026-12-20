"""Data model: a Release, its Tracks and their Writers, plus the Issue every check returns."""
from datetime import date
from typing import Literal

from pydantic import BaseModel

Severity = Literal["error", "warning", "note"]


class Writer(BaseModel):
    name: str
    role: str = ""
    split_percent: float


class Track(BaseModel):
    track_number: int | None = None
    title: str = ""
    primary_artists: list[str] = []
    featured_artists: list[str] = []
    isrc: str = ""
    explicit: bool = False
    duration_seconds: int | None = None
    writers: list[Writer] = []
    producers: list[str] = []


class Release(BaseModel):
    title: str = ""
    primary_artist: str = ""
    label: str = ""
    upc: str = ""
    release_date: date | None = None
    genre: str = ""
    explicit: bool = False
    cover_art_path: str = ""


class Issue(BaseModel):
    rule_id: str
    severity: Severity
    location: str  # "release" or "track 3"
    field: str
    message: str
    suggestion: str = ""
