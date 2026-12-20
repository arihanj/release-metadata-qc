"""Read release.csv and tracks.csv into models.

List fields use ";" between names. Writers are "Name:Role:Percent; Name:Role:Percent".
"""
import sys
from pathlib import Path

import pandas as pd

from .models import Release, Track, Writer

TRUE_WORDS = {"yes", "y", "true", "1", "explicit"}


def read_rows(path) -> list[dict]:
    """CSV rows as dicts of raw strings (no NaN, no type guessing)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False).to_dict("records")


def split_list(value: str) -> list[str]:
    return [part.strip() for part in value.split(";") if part.strip()]


def parse_writers(value: str) -> list[Writer]:
    writers = []
    for part in split_list(value):
        bits = [b.strip() for b in part.rsplit(":", 2)]
        if len(bits) != 3:
            raise ValueError(f"Writer '{part}' must look like Name:Role:Percent")
        name, role, percent = bits
        writers.append(Writer(name=name, role=role, split_percent=float(percent.rstrip("%"))))
    return writers


def _bool(value: str) -> bool:
    return value.strip().lower() in TRUE_WORDS


def _int(value: str) -> int | None:
    return int(float(value)) if value.strip() else None


def parse_release(row: dict, folder: Path) -> Release:
    cover = row.get("cover_art_path", "").strip()
    if cover and not Path(cover).is_absolute():
        cover = str(folder / cover)
    return Release(
        title=row.get("title", ""),
        primary_artist=row.get("primary_artist", ""),
        label=row.get("label", ""),
        upc=row.get("upc", "").strip(),
        release_date=row.get("release_date", "").strip() or None,
        genre=row.get("genre", ""),
        explicit=_bool(row.get("explicit", "")),
        cover_art_path=cover,
    )


def parse_track(row: dict) -> Track:
    return Track(
        track_number=_int(row.get("track_number", "")),
        title=row.get("title", ""),
        primary_artists=split_list(row.get("primary_artists", "")),
        featured_artists=split_list(row.get("featured_artists", "")),
        isrc=row.get("isrc", "").strip(),
        explicit=_bool(row.get("explicit", "")),
        duration_seconds=_int(row.get("duration_seconds", "")),
        writers=parse_writers(row.get("writers", "")),
        producers=split_list(row.get("producers", "")),
    )


def load_release(folder) -> tuple[Release, list[Track]]:
    """Load <folder>/release.csv (one row) and <folder>/tracks.csv."""
    folder = Path(folder)
    rows = read_rows(folder / "release.csv")
    if not rows:
        raise ValueError(f"{folder / 'release.csv'} has no data row")
    return parse_release(rows[0], folder), [parse_track(r) for r in read_rows(folder / "tracks.csv")]


if __name__ == "__main__":
    release, tracks = load_release(sys.argv[1])
    print(f"{release.title} by {release.primary_artist} ({len(tracks)} tracks)")
    for t in tracks:
        print(f"  {t.track_number}. {t.title}  [{t.isrc}]  writers: {', '.join(w.name for w in t.writers)}")
