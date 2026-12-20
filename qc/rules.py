"""Rule engine: runs the rules in rules.yaml against a release.

Each rule names a check kind from CHECKS. A check yields (field, details) for every
problem it finds on one record (the release or a track); the engine turns each one
into an Issue using the rule's message and suggestion. New rules of an existing
kind need only YAML; a new kind is one small function added to CHECKS.
"""
import math
import re
from datetime import date
from pathlib import Path

import yaml
from PIL import Image

from .models import Issue, Release, Track

RULES_PATH = Path(__file__).resolve().parent.parent / "rules.yaml"


# --- check kinds ---------------------------------------------------------------

def _texts(rule, record):
    for field in rule["fields"]:
        value = getattr(record, field)
        if isinstance(value, str) and value:
            yield field, value


def check_required(rule, record, ctx):
    for field in rule["fields"]:
        value = getattr(record, field)
        if value is None or value == [] or (isinstance(value, str) and not value.strip()):
            yield field, {}


def check_pattern(rule, record, ctx):
    """The value (after removing `remove` characters) must match `pattern`."""
    for field, value in _texts(rule, record):
        cleaned = re.sub(f"[{re.escape(rule.get('remove', ''))}]", "", value) if rule.get("remove") else value
        if not re.search(rule["pattern"], cleaned.strip()):
            yield field, {}


def check_forbid(rule, record, ctx):
    """The value must not contain `pattern` (after deleting any `ignore` matches)."""
    for field, value in _texts(rule, record):
        text = re.sub(rule["ignore"], "", value) if rule.get("ignore") else value
        match = re.search(rule["pattern"], text)
        if match:
            yield field, {"match": match.group(0).strip()}


def gtin_problem(code: str) -> str | None:
    """Why a UPC (12 digits) or EAN (13 digits) is invalid, or None if it is valid."""
    if not re.fullmatch(r"[0-9]{12,13}", code):
        return "it must be 12 digits (UPC) or 13 digits (EAN)"
    body, check = code[:-1], int(code[-1])
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    expected = (10 - total % 10) % 10
    return None if expected == check else f"the check digit should be {expected}, not {check}"


def check_gtin(rule, record, ctx):
    for field, value in _texts(rule, record):
        reason = gtin_problem(value.strip())
        if reason:
            yield field, {"reason": reason}


def check_splits_total(rule, record, ctx):
    if not record.writers:
        return  # writers.required reports this
    total = sum(w.split_percent for w in record.writers)
    if round(abs(total - rule.get("total", 100)), 6) > rule.get("tolerance", 0.01):
        yield "writers", {"total": f"{round(total, 2):g}"}


def check_splits_range(rule, record, ctx):
    for w in record.writers:
        if not math.isfinite(w.split_percent) or not 0 < w.split_percent <= 100:
            yield "writers", {"name": w.name, "percent": f"{w.split_percent:g}"}


def check_explicit_rollup(rule, record, ctx):
    explicit = [str(t.track_number) for t in ctx["tracks"] if t.explicit]
    if explicit and not record.explicit:
        yield "explicit", {"tracks": ", ".join(explicit)}


def check_date_not_past(rule, record, ctx):
    for field in rule["fields"]:
        value = getattr(record, field)
        if value and value < ctx["today"]:
            yield field, {}


def image_info(path: str) -> dict | None:
    """Size, mode and format of an image file, or None if it is missing or unreadable."""
    try:
        with Image.open(path) as im:
            return {"width": im.width, "height": im.height, "mode": im.mode, "format": im.format}
    except (OSError, ValueError):
        return None


def _artwork(record):
    return image_info(record.cover_art_path) if record.cover_art_path else None


def check_artwork_readable(rule, record, ctx):
    if record.cover_art_path and _artwork(record) is None:
        yield "cover_art_path", {}


def check_artwork_min_size(rule, record, ctx):
    info = _artwork(record)
    if info and min(info["width"], info["height"]) < rule["min_px"]:
        yield "cover_art_path", {**info, "min_px": rule["min_px"]}


def check_artwork_square(rule, record, ctx):
    info = _artwork(record)
    if info and info["width"] != info["height"]:
        yield "cover_art_path", info


def check_artwork_mode(rule, record, ctx):
    info = _artwork(record)
    if info and info["mode"] not in rule["modes"]:
        yield "cover_art_path", info


def check_artwork_format(rule, record, ctx):
    info = _artwork(record)
    if info and info["format"] not in rule["formats"]:
        yield "cover_art_path", info


CHECKS = {
    "required": check_required,
    "pattern": check_pattern,
    "forbid": check_forbid,
    "gtin": check_gtin,
    "splits_total": check_splits_total,
    "splits_range": check_splits_range,
    "explicit_rollup": check_explicit_rollup,
    "date_not_past": check_date_not_past,
    "artwork_readable": check_artwork_readable,
    "artwork_min_size": check_artwork_min_size,
    "artwork_square": check_artwork_square,
    "artwork_mode": check_artwork_mode,
    "artwork_format": check_artwork_format,
}


# --- engine --------------------------------------------------------------------

class _Blank(dict):
    def __missing__(self, key):
        return "{" + key + "}"


def load_rules(path=RULES_PATH) -> list[dict]:
    """Read and sanity-check the rulebook (it is user-edited, so fail with a clear message)."""
    rules = yaml.safe_load(Path(path).read_text(encoding="utf-8"))["rules"]
    for rule in rules:
        for key in ("id", "scope", "check", "severity", "message"):
            if key not in rule:
                raise ValueError(f"Rule {rule.get('id', '?')} in {path} is missing '{key}'")
        if rule["check"] not in CHECKS:
            raise ValueError(f"Rule {rule['id']}: unknown check '{rule['check']}'. Known: {', '.join(CHECKS)}")
    return rules


def location(record: Release | Track) -> str:
    return "release" if isinstance(record, Release) else f"track {record.track_number or '?'}"


def run_rules(release: Release, tracks: list[Track], rules: list[dict] | None = None,
              today: date | None = None) -> list[Issue]:
    rules = load_rules() if rules is None else rules
    ctx = {"release": release, "tracks": tracks, "today": today or date.today()}
    issues = []
    for rule in rules:
        scopes = rule["scope"] if isinstance(rule["scope"], list) else [rule["scope"]]
        records = ([release] if "release" in scopes else []) + (list(tracks) if "track" in scopes else [])
        for record in records:
            for field, details in CHECKS[rule["check"]](rule, record, ctx):
                values = _Blank(field=field, value=getattr(record, field, ""), **details)
                issues.append(Issue(
                    rule_id=rule["id"], severity=rule["severity"], location=location(record), field=field,
                    message=rule["message"].format_map(values),
                    suggestion=rule.get("suggestion", "").format_map(values),
                ))
    return issues
