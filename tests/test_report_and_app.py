from io import StringIO

from rich.console import Console
from streamlit.testing.v1 import AppTest

from conftest import SAMPLES
from qc.__main__ import main
from qc.autofix import autofix_rows, fix_feat, fix_spacing, rows_to_csv
from qc.models import Issue, Release
from qc.report import html_report, print_report, summary_line, verdict


def make(severity):
    return Issue(rule_id="x", severity=severity, location="track 1", field="title", message="m", suggestion="s")


def test_verdict_and_summary():
    assert summary_line([make("error"), make("warning"), make("warning"), make("note")]) == \
        "1 error, 2 warnings, 1 note: not ready to release"
    assert verdict([make("warning"), make("note")]) == "warnings"
    assert verdict([make("note")]) == "ready"
    assert summary_line([]) == "0 errors, 0 warnings, 0 notes: ready to release"


def test_terminal_report_groups_by_severity():
    out = StringIO()
    print_report(Release(title="T", primary_artist="A"), [make("error"), make("note")], Console(file=out, width=120))
    text = out.getvalue()
    assert "Errors (1)" in text and "Notes (1)" in text and "Warnings" not in text


def test_html_report_is_self_contained_and_escaped():
    page = html_report(Release(title="<script>alert(1)</script>"), [make("error")], "AI note")
    assert "<script>alert" not in page and "&lt;script&gt;" in page
    assert "Not ready" in page and "AI note" in page and "http" not in page.split("<footer>")[0]


def test_autofix_only_touches_spacing_and_feat():
    assert fix_spacing("  Low   Tide ") == "Low Tide"
    assert fix_feat("Low Tide ft. Juno Vale") == "Low Tide (feat. Juno Vale)"
    assert fix_feat("Low Tide (Featuring Juno Vale)") == "Low Tide (feat. Juno Vale)"
    assert fix_feat("Low Tide (feat. Juno Vale)") == "Low Tide (feat. Juno Vale)"
    assert fix_feat("Feather Light") == "Feather Light"
    assert fix_feat("Song ft. X - Remix") == "Song ft. X - Remix"
    rows = [{"title": "Low  Tide ft. Juno Vale", "isrc": "QZ-XQ7-25-0203", "writers": "A:Composer:50; B:Lyricist:40"}]
    fixed, changes = autofix_rows(rows)
    assert fixed[0] == {"title": "Low Tide (feat. Juno Vale)", "isrc": "QZ-XQ7-25-0203",
                        "writers": "A:Composer:50; B:Lyricist:40"}
    assert len(changes) == 1 and "Row 1, title" in changes[0]
    assert rows_to_csv(fixed).splitlines()[0] == "title,isrc,writers"


def test_cli_exit_codes_and_html(tmp_path):
    out = tmp_path / "report.html"
    assert main([str(SAMPLES / "messy_album"), "--html", str(out)]) == 1
    assert "Not ready" in out.read_text(encoding="utf-8")
    assert main([str(SAMPLES / "clean_ep")]) == 0
    assert main([str(SAMPLES / "single"), "--ai"]) == 0  # AI findings are notes/warnings only


def banner(at):
    return " ".join(m.value for m in at.markdown)


def test_app_shows_status_banner_for_each_sample():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    assert "Not ready" in banner(at) and "10 errors, 5 warnings" in banner(at)
    assert any("Download corrected tracks.csv" in b.label for b in at.get("download_button"))
    at.selectbox[0].select("Sample: clean EP").run()
    assert "Ready" in banner(at) and "0 errors, 0 warnings, 0 notes" in banner(at)


def test_app_ai_toggle_runs_in_demo_mode():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.selectbox[0].select("Sample: single").run()
    at.toggle[0].set_value(True).run()
    assert not at.exception
    assert "Ready with warnings" in banner(at)
    assert any("Demo mode" in c.value and "Cost" not in c.value for c in at.caption)  # cost shown for live runs only


def test_autofix_leaves_feat_of_strength_alone():
    assert fix_feat("Feat of Strength") == "Feat of Strength"


def test_rich_markup_in_user_text_does_not_crash():
    out = StringIO()
    bad = Issue(rule_id="x", severity="error", location="track 1", field="title", message="[/x] [live]", suggestion="s")
    print_report(Release(title="Live [/x] [bold]", primary_artist="A"), [bad], Console(file=out, width=120))
    assert "[/x] [live]" in out.getvalue()


def test_cli_reports_bad_input_without_traceback(tmp_path, capsys):
    (tmp_path / "release.csv").write_text("title,primary_artist\nT,A\n")
    (tmp_path / "tracks.csv").write_text("track_number,title,duration_seconds\n1,Song,3:34\n")
    assert main([str(tmp_path)]) == 2
    assert main([str(tmp_path / "missing")]) == 2
    assert "Could not read the release" in capsys.readouterr().out
