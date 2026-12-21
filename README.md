# release-metadata-qc

Catches metadata errors in music releases (codes, writer splits, titles, artwork) before you send them to a distributor.

[![tests](https://github.com/arihanj/release-metadata-qc/actions/workflows/tests.yml/badge.svg)](https://github.com/arihanj/release-metadata-qc/actions/workflows/tests.yml)

![The app on the messy sample album](docs/screenshot.jpg)

![Demo](docs/demo.gif)

## Why metadata errors matter

A distributor that finds a bad ISRC, a missing featured artist or undersized artwork sends the release back, and the release date slips. Mistakes that get through can be worse: writer splits that do not add up to 100% or a misspelled name can send royalties to the wrong people or to nobody. Most of these mistakes are typos in a spreadsheet, and a computer can catch them in seconds before anything is uploaded.

## How it works

```
release.csv + tracks.csv + cover art
      │
      ├─► rule engine (rules.yaml): required fields, code formats, splits = 100%, title style, artwork size
      ├─► consistency checks: same artist spelled the same way everywhere, no duplicate ISRCs
      └─► optional AI pass (Haiku 5.5): likely typos, odd casing, mismatched credits
      │
      ▼
report: errors (block release) / warnings (fix soon) / notes, each with field, problem and suggested fix
```

- **Rule engine** (`qc/rules.py` + `rules.yaml`): every rule is a few lines of YAML with an id, a severity, a message and a suggested fix.
- **Consistency checks** (`qc/consistency.py`): duplicate ISRCs, the same person spelled two ways (case, accents and spacing normalised, then fuzzy-matched at 85% with rapidfuzz), a featured artist named in a title but missing from the credits, gaps in track numbers.
- **AI pass** (`qc/ai_review.py`, optional): one Claude Haiku 5.5 call per release, sending only names, titles and credits. It can only return notes and warnings, never errors, so it can never block a release. Every AI finding must quote the exact text it is about (at least 3 characters, in the field it names); other findings are dropped.
- **Report** (`qc/report.py`, `app.py`): a terminal table, a self-contained HTML report and a Streamlit app with a red / amber / green status banner.

## Quick start (no API key needed)

```bash
git clone https://github.com/arihanj/release-metadata-qc.git && cd release-metadata-qc
pip install -r requirements.txt            # Python 3.11+; a virtual environment is a good idea
python -m qc sample_data/messy_album       # terminal report
streamlit run app.py                       # the app, at http://localhost:8501
```

The AI pass runs in **demo mode** by default: it replays saved responses from `demo_cache/` and never calls the API, so the quick start is free. Try it with `python -m qc sample_data/single --ai` or the toggle in the app.

With `make`: `make install`, `make check RELEASE=sample_data/messy_album`, `make test`, `make app`.

### Running the AI pass live

Copy `.env.example` to `.env`, put your key after `ANTHROPIC_API_KEY=` and set `DEMO_MODE=false`. Every live response is cached in `.cache/` (keyed by a hash of model, prompt and input), and the cost of each live run is printed from the API's token usage and `pricing.yaml`. `ANTHROPIC_MODEL` picks the model (default `claude-haiku-5-5`).

The call uses structured outputs (a fixed JSON schema) and low effort. It does not send `temperature`, because Claude Haiku 5.5 rejects non-default sampling settings; the schema and the cache keep results repeatable instead.

`python scripts/record_demo.py` records fresh demo responses for the sample releases. The files in `demo_cache/` are unedited Claude Haiku 5.5 responses recorded this way on 2026-12-21.

## Example output

```
Northbound Static by Marlowe Vance
10 errors, 5 warnings, 0 notes: not ready to release
Errors (10)
┌──────────┬──────────────────┬───────────────────────┬───────────────────────┐
│ Where    │ Field            │ Problem               │ Suggested fix         │
├──────────┼──────────────────┼───────────────────────┼───────────────────────┤
│ Release  │ cover_art_path   │ Cover art is 1000 x   │ Export the artwork at │
│          │                  │ 960 px; the minimum   │ 3000 x 3000 px or     │
│          │                  │ is 3000 x 3000 px.    │ larger.               │
│ Release  │ cover_art_path   │ Cover art is not      │ Crop or re-export the │
│          │                  │ square (1000 x 960    │ artwork as a square.  │
│          │                  │ px).                  │                       │
│ Release  │ explicit         │ Release is not marked │ Set explicit to yes   │
│          │                  │ explicit, but         │ on the release.       │
│          │                  │ track(s) 12 are.      │                       │
│ Release  │ upc              │ UPC "196734028815" is │ Copy the UPC/EAN      │
│          │                  │ not valid: the check  │ exactly as issued; a  │
│          │                  │ digit should be 3,    │ wrong last digit      │
│          │                  │ not 5.                │ usually means a typo. │
│ Track 2  │ featured_artists │ Title features "Mira  │ Add "Mira Solen" to   │
│          │                  │ Solen", but "Mira     │ featured_artists (or  │
│          │                  │ Solen" is not in      │ take the feature out  │
│          │                  │ featured_artists.     │ of the title).        │
...
Checked 12 tracks in 0.04 s (rules and consistency checks, no AI).
```

The command exits with code 1 when the release has errors, so it can gate a script or a CI job. Add `--html report.html` for a shareable report.

## The rulebook

All rules live in [`rules.yaml`](rules.yaml). Each rule picks a built-in check kind and its parameters:

```yaml
- id: isrc.format
  scope: track
  check: pattern
  fields: [isrc]
  remove: "-"
  pattern: '^[A-Z]{2}[A-Z0-9]{3}[0-9]{2}[0-9]{5}$'
  severity: error
  message: "ISRC \"{value}\" is not valid: ..."
  suggestion: "Copy the ISRC exactly as issued by your distributor or ISRC agency."
```

Adding a rule of an existing kind needs no code. For example, to flag releases filed as "Self-Released":

```yaml
- id: label.no_self_released
  scope: release
  check: forbid
  fields: [label]
  pattern: '(?i)self[- ]released'
  severity: warning
  message: "Label is \"{value}\"; your distributor may want your own label name."
```

Check kinds: `required`, `pattern`, `forbid`, `gtin` (UPC/EAN check digit), `splits_total`, `splits_range`, `explicit_rollup`, `date_not_past`, and `artwork_readable` / `artwork_min_size` / `artwork_square` / `artwork_mode` / `artwork_format`. A new kind is one small function added to `CHECKS` in `qc/rules.py`.

The default rules cover required fields, ISRC format, UPC check digit, writer splits summing to 100% (±0.01 for rounding) with each split above 0 and at most 100, title style (no "Official Audio/Video" or "Lyric Video", no ALL CAPS, features as "(feat. Name)", no double or trailing spaces), the release being explicit if any track is, artwork (square, at least 3000 × 3000 px, RGB, JPG or PNG) and release dates in the past.

**Rules differ between distributors.** These defaults follow common requirements, not any one distributor's rulebook. Check your distributor's own guidelines and edit `rules.yaml` to match.

## Input format

`release.csv` has one row: `title, primary_artist, label, upc, release_date, genre, explicit, cover_art_path`.
`tracks.csv` has one row per track: `track_number, title, primary_artists, featured_artists, isrc, explicit, duration_seconds, writers, producers`. Lists use `;` between names, and writers are written as `Name:Role:Percent; Name:Role:Percent`. See `sample_data/` for examples.

## Results on the sample releases

All sample names are invented. Each sample folder has an `ANSWER_KEY.md`, and `tests/test_answer_keys.py` checks the tool against it on every push.

| Sample | Tracks | Planted | Found without AI | Other issues reported |
| --- | --- | --- | --- | --- |
| `messy_album` | 12 | 15 errors (codes, splits, titles, credits, explicit flag, date, artwork) | 15 of 15 (10 errors, 5 warnings) | 0 |
| `clean_ep` | 4 | none | 0 errors, 0 warnings, 0 notes | 0 |
| `single` | 1 | 2 subtle issues (producer name typo, odd title capitalisation) | 0, as intended | AI pass finds both (see below) |

**AI pass, measured live** (Claude Haiku 5.5, 2026-12-21, same prompt every time, no cache):

| Sample | Live runs | Result |
| --- | --- | --- |
| `single` | 20 | odd capitalisation found in 20, producer typo found in 19 (one miss), nothing false |
| `clean_ep` | 10 | nothing reported in any run |
| `messy_album` | 10 | 9 runs repeated one problem the consistency checks already report (track 2's missing featured artist); nothing false. The saved demo response is a run that reported nothing |

This is a small test: two planted errors, of kinds the prompt describes. It shows the AI pass works on these samples, not how often it would catch a typo in any release. Answers vary a little between runs, so treat it as a second pair of eyes.

Without AI, the rules and consistency checks take 12 to 16 ms per sample release on a laptop, or 17 to 23 ms including reading the files (medians of 100 runs), far under the 2-second target. The test suite has 99 tests with 97.7% coverage of `qc/`.

Safe automatic fixes are limited to spacing and "(feat. Name)" formatting; the app offers a corrected CSV for those. Everything else (codes, splits, credits) stays a suggestion, because a wrong automatic fix there is worse than none.

## Tech stack

Python, pydantic, pandas, Pillow, PyYAML, rapidfuzz, rich, Streamlit, the Anthropic Python SDK (Claude Haiku 5.5), pytest with pytest-cov, GitHub Actions, and gitleaks as a pre-commit hook.

## What I would build next

- Per-distributor rule presets (`rules/distrokid.yaml`, ...) picked from a dropdown.
- Audio length checks: compare `duration_seconds` with the actual audio files.
- Batch mode for labels: check a folder of releases and produce one summary.

## License

MIT
