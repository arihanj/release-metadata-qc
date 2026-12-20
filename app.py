"""Streamlit app: pick a sample or drop in release.csv, tracks.csv and the cover art.
Run with: streamlit run app.py"""
import hashlib
import tempfile
from pathlib import Path

import pandas as pd
import streamlit as st

from qc import config
from qc.ai_review import review
from qc.autofix import autofix_rows, rows_to_csv
from qc.check import run_checks, sort_issues
from qc.loader import load_release, read_rows
from qc.report import SEVERITIES, STATUS, html_report, summary_line, verdict, where

SAMPLES = {"Sample: messy album": "messy_album", "Sample: clean EP": "clean_ep", "Sample: single": "single"}
UPLOAD = "Upload my own release"

st.set_page_config(page_title="Release metadata check", layout="wide")
st.title("Release metadata check")
st.caption("Catches mistakes in codes, writer splits, titles and artwork before you send a release to your distributor. "
           "Rules differ between distributors, so check their own guidelines too.")

choice = st.selectbox("What do you want to check?", [*SAMPLES, UPLOAD])
folder = None
if choice == UPLOAD:
    c1, c2, c3 = st.columns(3)
    release_file = c1.file_uploader("release.csv", type="csv")
    tracks_file = c2.file_uploader("tracks.csv", type="csv")
    cover_file = c3.file_uploader("Cover art (JPG or PNG)", type=["jpg", "jpeg", "png"])
    if not (release_file and tracks_file):
        st.info("Add release.csv and tracks.csv to start. Use the samples in sample_data/ as a template.")
        st.stop()
    uploads = [f.getvalue() for f in (release_file, tracks_file, cover_file) if f]
    folder = Path(tempfile.gettempdir()) / f"qc-{hashlib.sha256(b''.join(uploads)).hexdigest()[:16]}"
    folder.mkdir(exist_ok=True)  # same upload, same folder: reruns do not pile up temp dirs
    (folder / "release.csv").write_bytes(release_file.getvalue())
    (folder / "tracks.csv").write_bytes(tracks_file.getvalue())
    cover_path = folder / f"cover{Path(cover_file.name).suffix.lower()}" if cover_file else None
    if cover_file:
        cover_path.write_bytes(cover_file.getvalue())
else:
    folder = Path(__file__).parent / "sample_data" / SAMPLES[choice]
    cover_path = None

try:
    release, tracks = load_release(folder)
except (ValueError, KeyError) as exc:  # bad CSV layout, bad writer format, unreadable number or date
    st.error(f"Could not read this release: {exc}")
    st.stop()
if choice == UPLOAD:  # never open a path named inside an uploaded CSV
    release.cover_art_path = str(cover_path) if cover_path else ""

use_ai = st.toggle("AI review pass (likely typos, odd capitalisation, credit mismatches)",
                   help="One call to Claude per release. Its findings are notes or warnings and never block a release.")
issues = run_checks(release, tracks)
ai_message = ""
if use_ai:
    with st.spinner("Running the AI review..."):
        result = review(release, tracks)
    issues = sort_issues(issues + result.issues)
    ai_message = result.message + (f" Cost of this AI pass: ${result.cost_usd:.5f}." if result.source == "live" else "")

label, colour, _ = STATUS[verdict(issues)]
st.markdown(f"<div style='background:{colour};color:#fff;padding:20px 24px;border-radius:8px;margin:8px 0 16px'>"
            f"<div style='font-size:28px;font-weight:700'>{label}</div>"
            f"<div style='font-size:15px'>{summary_line(issues)}</div></div>", unsafe_allow_html=True)
if ai_message:
    st.caption(ai_message)

cover_col, info_col = st.columns([1, 4])
if release.cover_art_path and Path(release.cover_art_path).is_file():
    try:
        cover_col.image(release.cover_art_path, width=170)
    except Exception:  # unreadable image: the artwork rules already report it
        cover_col.caption("Cover art could not be shown.")
else:
    cover_col.caption("No cover art found.")
info_col.subheader(release.title or "(no title)")
info_col.write(f"{release.primary_artist} · {release.label} · release date {release.release_date or 'not set'} · "
               f"{len(tracks)} track{'s' if len(tracks) != 1 else ''}")

for severity in SEVERITIES:
    group = [i for i in issues if i.severity == severity]
    if group:
        st.subheader(f"{severity.capitalize()}s ({len(group)})")
        st.table(pd.DataFrame([{"Where": where(i.location), "Field": i.field, "Problem": i.message,
                                "Suggested fix": i.suggestion} for i in group]).set_index("Where"))
if not issues:
    st.success("No issues found.")

st.divider()
left, right = st.columns(2)
left.download_button("Download report (HTML)", html_report(release, issues, ai_message),
                     file_name="release-qc-report.html", mime="text/html")
fixed_tracks, track_changes = autofix_rows(read_rows(folder / "tracks.csv"))
fixed_release, release_changes = autofix_rows(read_rows(folder / "release.csv"))
if track_changes or release_changes:
    right.write("Safe automatic fixes (spacing and feat. formatting only):")
    right.write("\n".join(f"- {c}" for c in release_changes + track_changes))
    if track_changes:
        right.download_button("Download corrected tracks.csv", rows_to_csv(fixed_tracks), file_name="tracks.csv", mime="text/csv")
    if release_changes:
        right.download_button("Download corrected release.csv", rows_to_csv(fixed_release), file_name="release.csv", mime="text/csv")
else:
    right.caption("No safe automatic fixes for this release. Everything else needs a person to decide.")

st.caption(f"AI pass mode: {'demo (replays saved responses, no API calls)' if config.demo_mode() else 'live (uses ANTHROPIC_API_KEY)'}.")
