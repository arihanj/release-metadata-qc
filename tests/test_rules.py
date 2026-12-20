from datetime import date

import pytest
from PIL import Image

from qc.models import Release, Track, Writer
from qc.rules import gtin_problem, load_rules, run_rules
from conftest import TODAY

RULES = {r["id"]: r for r in load_rules()}


def good_track(**changes) -> Track:
    base = dict(track_number=1, title="Good Song", primary_artists=["Ada Example"], isrc="QZXQ12600001",
                duration_seconds=180, writers=[Writer(name="Ada Example", role="Composer", split_percent=100)])
    return Track(**{**base, **changes})


def good_release(tmp_path, size=(3000, 3000), mode="RGB", fmt="JPEG", **changes) -> Release:
    cover = tmp_path / ("cover.jpg" if fmt == "JPEG" else f"cover.{fmt.lower()}")
    Image.new(mode, size).save(cover, format=fmt)
    base = dict(title="Good Release", primary_artist="Ada Example", label="Example Records", upc="036000291452",
                release_date=date(2030, 1, 1), genre="Pop", cover_art_path=str(cover))
    return Release(**{**base, **changes})


def hits(rule_id, release, tracks):
    return [i for i in run_rules(release, tracks, rules=[RULES[rule_id]], today=TODAY)]


def test_good_release_has_no_issues(tmp_path):
    assert run_rules(good_release(tmp_path), [good_track()], today=TODAY) == []


def test_required_fields(tmp_path):
    issues = hits("release.required", good_release(tmp_path, label="", upc=" "), [])
    assert {i.field for i in issues} == {"label", "upc"}
    issues = hits("track.required", good_release(tmp_path), [good_track(isrc="", duration_seconds=None)])
    assert {i.field for i in issues} == {"isrc", "duration_seconds"}
    assert hits("writers.required", good_release(tmp_path), [good_track(writers=[])])[0].location == "track 1"


@pytest.mark.parametrize("isrc,ok", [
    ("QZXQ12600001", True),
    ("QZ-XQ1-26-00001", True),  # hyphens are allowed
    ("US-AB1-99-12345", True),
    ("QZ-XQ1-26-0001", False),  # 11 characters
    ("qzxq12600001", False),  # lower case
    ("Q1XQ12600001", False),  # country must be letters
    ("QZXQ1AB00001", False),  # year must be digits
])
def test_isrc_format(tmp_path, isrc, ok):
    assert (hits("isrc.format", good_release(tmp_path), [good_track(isrc=isrc)]) == []) is ok


@pytest.mark.parametrize("code,ok", [
    ("036000291452", True),  # UPC-A
    ("4006381333931", True),  # EAN-13
    ("036000291453", False),  # wrong check digit
    ("03600029145", False),  # too short
    ("03600029145A", False),
])
def test_upc(tmp_path, code, ok):
    assert (gtin_problem(code) is None) is ok
    assert (hits("upc.check_digit", good_release(tmp_path, upc=code), []) == []) is ok


@pytest.mark.parametrize("splits,ok", [
    ([100], True),
    ([33.33, 33.33, 33.34], True),
    ([50, 49.99], True),  # 99.99% from rounding is allowed
    ([50, 49.98], False),
    ([50, 40], False),
    ([60, 30, 20], False),
])
def test_splits(tmp_path, splits, ok):
    writers = [Writer(name=f"W{n}", role="Composer", split_percent=s) for n, s in enumerate(splits)]
    assert (hits("splits.total", good_release(tmp_path), [good_track(writers=writers)]) == []) is ok


def test_splits_message_shows_total(tmp_path):
    writers = [Writer(name="A", split_percent=50), Writer(name="B", split_percent=40)]
    assert "90%" in hits("splits.total", good_release(tmp_path), [good_track(writers=writers)])[0].message


@pytest.mark.parametrize("rule_id,title,ok", [
    ("title.no_promo_words", "Glass Harbor (Official Audio)", False),
    ("title.no_promo_words", "Glass Harbor [Official Music Video]", False),
    ("title.no_promo_words", "Glass Harbor - Lyric Video", False),
    ("title.no_promo_words", "An Official Statement", True),
    ("title.no_all_caps", "NEON PROMISES", False),
    ("title.no_all_caps", "Neon Promises", True),
    ("title.no_all_caps", "XO", True),  # short stylings are fine
    ("title.feat_format", "Low Tide ft. Juno Vale", False),
    ("title.feat_format", "Low Tide (ft. Juno Vale)", False),
    ("title.feat_format", "Low Tide featuring Juno Vale", False),
    ("title.feat_format", "Low Tide (Feat. Juno Vale)", False),
    ("title.feat_format", "Low Tide (feat. Juno Vale)", True),
    ("title.feat_format", "Feather Light", True),
    ("title.whitespace", "Low  Tide", False),
    ("title.whitespace", "Low Tide ", False),
    ("title.whitespace", "Low Tide", True),
])
def test_title_style(tmp_path, rule_id, title, ok):
    assert (hits(rule_id, good_release(tmp_path), [good_track(title=title)]) == []) is ok


def test_title_rules_also_check_release_title(tmp_path):
    assert hits("title.no_all_caps", good_release(tmp_path, title="LOUD RELEASE"), [])[0].location == "release"


def test_explicit_rollup(tmp_path):
    tracks = [good_track(), good_track(track_number=2, explicit=True)]
    issue = hits("explicit.rollup", good_release(tmp_path), tracks)[0]
    assert issue.severity == "error" and "2" in issue.message
    assert hits("explicit.rollup", good_release(tmp_path, explicit=True), tracks) == []


@pytest.mark.parametrize("size,mode,fmt,failing", [
    ((3000, 3000), "RGB", "JPEG", set()),
    ((4000, 4000), "RGB", "PNG", set()),
    ((1000, 1000), "RGB", "JPEG", {"artwork.min_size"}),
    ((3000, 2900), "RGB", "JPEG", {"artwork.min_size", "artwork.square"}),
    ((3200, 3000), "RGB", "PNG", {"artwork.square"}),
    ((3000, 3000), "CMYK", "JPEG", {"artwork.color_mode"}),
    ((3000, 3000), "RGB", "GIF", {"artwork.color_mode", "artwork.file_type"}),  # GIF saves as palette mode
])
def test_artwork(tmp_path, size, mode, fmt, failing):
    release = good_release(tmp_path, size=size, mode=mode, fmt=fmt)
    ids = {i.rule_id for i in run_rules(release, [good_track()], today=TODAY)}
    assert ids == failing


def test_artwork_missing_file(tmp_path):
    release = good_release(tmp_path, cover_art_path=str(tmp_path / "nope.jpg"))
    assert [i.rule_id for i in run_rules(release, [good_track()], today=TODAY)] == ["artwork.readable"]


def test_release_date_in_past_is_a_warning(tmp_path):
    issue = hits("release_date.not_past", good_release(tmp_path, release_date=date(2025, 11, 7)), [])[0]
    assert issue.severity == "warning"
    assert hits("release_date.not_past", good_release(tmp_path, release_date=TODAY), []) == []


def test_new_rule_needs_no_code(tmp_path):
    rule = {"id": "label.no_self_released", "scope": "release", "check": "forbid", "fields": ["label"],
            "pattern": "(?i)self[- ]released", "severity": "note", "message": "Label is {value}."}
    issues = run_rules(good_release(tmp_path, label="Self-Released"), [], rules=[rule], today=TODAY)
    assert issues[0].message == "Label is Self-Released."


def test_bad_rulebook_fails_clearly(tmp_path):
    bad = tmp_path / "rules.yaml"
    bad.write_text("rules:\n  - {id: x, scope: track, check: nonsense, severity: error, message: m}\n")
    with pytest.raises(ValueError, match="unknown check"):
        load_rules(bad)


@pytest.mark.parametrize("splits,ok", [([100], True), ([float("nan")], False), ([-50, 150], False), ([0, 100], False)])
def test_split_range(tmp_path, splits, ok):
    writers = [Writer(name=f"W{n}", split_percent=s) for n, s in enumerate(splits)]
    assert (hits("splits.range", good_release(tmp_path), [good_track(writers=writers)]) == []) is ok


def test_feat_of_strength_is_not_a_feature(tmp_path):
    assert hits("title.feat_format", good_release(tmp_path), [good_track(title="Feat of Strength")]) == []
    assert hits("title.feat_format", good_release(tmp_path), [good_track(title="Song (feat Juno Vale)")]) != []
