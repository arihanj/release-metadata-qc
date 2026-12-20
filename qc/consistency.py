"""Checks across the whole release: duplicate ISRCs, the same name spelled two ways,
featured artists named in a title but missing from credits, gaps in track numbers."""
import re
import unicodedata
from collections import Counter

from rapidfuzz import fuzz

from .models import Issue, Release, Track
from .rules import location

SIMILARITY = 85  # percent, after normalising case, accents and spacing
FEAT_TOKEN = r"(?:[(\[]\s*(?:feat|ft|featuring)\b\.?|\b(?:feat\.|ft\.|featuring\b))"  # "Feat of Strength" is not a feature
FEAT_IN_TITLE = re.compile(r"(?i)" + FEAT_TOKEN + r"\s*([^()\[\]]+?)\s*(?=\s-\s|[)\]]|$)")
NAME_SEPARATORS = re.compile(r"\s*(?:,|&|\band\b)\s*", re.I)


def normalise(name: str) -> str:
    plain = "".join(c for c in unicodedata.normalize("NFKD", name) if not unicodedata.combining(c))
    return " ".join(plain.casefold().split())


def _words(name: str) -> str:
    return " " + " ".join(re.findall(r"\w+", normalise(name))) + " "


def duplicate_isrcs(tracks: list[Track]) -> list[Issue]:
    issues, first_use = [], {}
    for t in tracks:
        code = t.isrc.replace("-", "").strip().upper()
        if not code:
            continue
        if code in first_use:
            issues.append(Issue(
                rule_id="consistency.duplicate_isrc", severity="error", location=location(t), field="isrc",
                message=f'ISRC "{t.isrc}" is also used by track {first_use[code]}.',
                suggestion="Every recording needs its own ISRC; get the right code for this track."))
        else:
            first_use[code] = t.track_number
    return issues


def _name_mentions(release: Release, tracks: list[Track]):
    """(location, field, name) for every artist or person name in the release."""
    yield "release", "primary_artist", release.primary_artist
    for t in tracks:
        for field in ("primary_artists", "featured_artists", "producers"):
            for name in getattr(t, field):
                yield location(t), field, name
        for w in t.writers:
            yield location(t), "writers", w.name


def name_spelling(release: Release, tracks: list[Track]) -> list[Issue]:
    mentions = [m for m in _name_mentions(release, tracks) if m[2].strip()]
    counts = Counter(name for _, _, name in mentions)
    names, issues = list(counts), []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            na, nb = normalise(a), normalise(b)
            if na != nb and fuzz.ratio(na, nb) < SIMILARITY:
                continue
            rare, common = (a, b) if counts[a] < counts[b] else (b, a)  # flag the less-used spelling
            for loc, field, name in mentions:
                if name == rare:
                    issues.append(Issue(
                        rule_id="consistency.name_spelling", severity="warning", location=loc, field=field,
                        message=f'"{rare}" looks like "{common}" (used {counts[common]} times). Same person spelled two ways?',
                        suggestion=f'Use one spelling everywhere, probably "{common}".'))
    return issues


def featured_missing_from_credits(tracks: list[Track]) -> list[Issue]:
    issues = []
    for t in tracks:
        match = FEAT_IN_TITLE.search(t.title)
        if not match:
            continue
        credited = [_words(n) for n in t.featured_artists + t.primary_artists]
        for name in NAME_SEPARATORS.split(match.group(1).strip()):
            # word-level match, so "Florence and the Machine" or "Earth, Wind & Fire" split apart still count
            if name and not any(_words(name) in c for c in credited):
                issues.append(Issue(
                    rule_id="consistency.feat_missing_credit", severity="error", location=location(t),
                    field="featured_artists",
                    message=f'Title features "{name}", but "{name}" is not in featured_artists.',
                    suggestion=f'Add "{name}" to featured_artists (or take the feature out of the title).'))
    return issues


def track_number_gaps(tracks: list[Track]) -> list[Issue]:
    numbers = sorted(t.track_number for t in tracks if t.track_number is not None)
    if numbers == list(range(1, len(numbers) + 1)):
        return []
    return [Issue(
        rule_id="consistency.track_numbers", severity="warning", location="release", field="track_number",
        message=f"Track numbers are {', '.join(map(str, numbers))}; expected 1 to {len(numbers)} with no gaps or repeats.",
        suggestion="Renumber the tracks in running order starting at 1.")]


def run_consistency(release: Release, tracks: list[Track]) -> list[Issue]:
    return (duplicate_isrcs(tracks) + name_spelling(release, tracks)
            + featured_missing_from_credits(tracks) + track_number_gaps(tracks))
