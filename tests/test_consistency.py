from conftest import SAMPLES, TODAY
from qc.check import run_checks
from qc.consistency import (duplicate_isrcs, featured_missing_from_credits, name_spelling, normalise,
                            track_number_gaps)
from qc.loader import load_release
from qc.models import Release, Track, Writer


def track(n, **kw) -> Track:
    return Track(track_number=n, title=kw.pop("title", f"Song {n}"), primary_artists=kw.pop("artists", ["Ada Example"]), **kw)


def test_normalise():
    assert normalise("  Zoë   HART ") == "zoe hart"


def test_duplicate_isrc_ignores_hyphens_and_case():
    issues = duplicate_isrcs([track(1, isrc="QZ-XQ1-26-00001"), track(2, isrc="qzxq12600001"), track(3, isrc="")])
    assert [(i.location, i.severity) for i in issues] == [("track 2", "error")]


def test_name_spelled_two_ways_flags_the_rare_spelling():
    release = Release(primary_artist="Marlowe Vance")
    tracks = [track(1, artists=["Marlowe Vance"]), track(2, artists=["Marlowe Vance"]), track(3, artists=["Marlow Vance"])]
    issues = name_spelling(release, tracks)
    assert [(i.location, i.field) for i in issues] == [("track 3", "primary_artists")]
    assert '"Marlowe Vance"' in issues[0].suggestion


def test_name_spelling_catches_accents_and_case():
    tracks = [track(1, writers=[Writer(name="Zoë Hart", split_percent=100)]), track(2, producers=["zoe hart"])]
    assert len(name_spelling(Release(primary_artist="Ada Example"), tracks)) == 1


def test_different_people_are_not_flagged():
    tracks = [track(1, writers=[Writer(name="Eliot Brandt", split_percent=50), Writer(name="Hana Ishii", split_percent=50)])]
    assert name_spelling(Release(primary_artist="Juno Vale"), tracks) == []


def test_featured_artist_missing_from_credits():
    tracks = [
        track(1, title="Paper Lanterns (feat. Mira Solen)"),
        track(2, title="Low Tide ft. Juno Vale", featured_artists=["Juno Vale"]),
        track(3, title="Two Friends (feat. Cy Demo & Bo Test)", featured_artists=["Cy Demo"]),
    ]
    issues = featured_missing_from_credits(tracks)
    assert [(i.location, i.message.split('"')[1]) for i in issues] == [("track 1", "Mira Solen"), ("track 3", "Bo Test")]


def test_track_number_gaps():
    assert track_number_gaps([track(1), track(2), track(3)]) == []
    assert track_number_gaps([track(1), track(3)])[0].severity == "warning"
    assert track_number_gaps([track(1), track(1)]) != []


def test_messy_album_consistency_findings():
    release, tracks = load_release(SAMPLES / "messy_album")
    found = {(i.rule_id, i.location) for i in run_checks(release, tracks, today=TODAY) if i.rule_id.startswith("consistency")}
    assert found == {
        ("consistency.duplicate_isrc", "track 8"),
        ("consistency.name_spelling", "track 11"),
        ("consistency.feat_missing_credit", "track 2"),
    }


def test_clean_samples_have_no_issues():
    for name in ("clean_ep", "single"):
        release, tracks = load_release(SAMPLES / name)
        assert run_checks(release, tracks, today=TODAY) == [], name


def test_issues_sorted_errors_first():
    release, tracks = load_release(SAMPLES / "messy_album")
    severities = [i.severity for i in run_checks(release, tracks, today=TODAY)]
    assert severities == sorted(severities, key=["error", "warning", "note"].index)


def test_band_names_with_and_comma_ampersand_are_not_split_into_false_errors():
    tracks = [
        track(1, title="Song (feat. Florence and the Machine)", featured_artists=["Florence and the Machine"]),
        track(2, title="Song (feat. Earth, Wind & Fire)", featured_artists=["Earth, Wind & Fire"]),
    ]
    assert featured_missing_from_credits(tracks) == []


def test_feat_must_look_like_a_feature():
    assert featured_missing_from_credits([track(1, title="Feat of Strength")]) == []
    issues = featured_missing_from_credits([track(1, title="Go feat. Ana Ruiz - Remix")])
    assert [i.message.split('"')[1] for i in issues] == ["Ana Ruiz"]
