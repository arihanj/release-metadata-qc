# PLAN: release-metadata-qc

## Problem

Independent artists and small labels send releases to distributors with metadata typed by hand into spreadsheets. Small mistakes (a bad ISRC, writer splits that add up to 90%, a featured artist missing from the credits, artwork that is too small) get the release rejected or delayed, or send royalties to the wrong people. Distributors catch some of this, late, one error at a time.

## User

An independent artist, manager or small-label staffer who prepares `release.csv` + `tracks.csv` + cover art and wants a single clear list of what to fix before uploading.

## The 10 phases

- [x] 0. Machine setup (git, gh, Python)
- [x] 1. Scope and plan (this file)
- [x] 2. Repository setup (git, gitleaks pre-commit, README skeleton, issues)
- [x] 3. Environment and data model (`qc/models.py`, `qc/loader.py`, `qc/config.py`)
- [x] 4. Sample releases with planted errors (clean EP, messy album, single)
- [x] 5. Rule engine driven by `rules.yaml`
- [x] 6. Consistency checks across the release
- [x] 7. AI review pass (Haiku 5.5, demo-mode replay, quoted-text check)
- [x] 8. Report: terminal, HTML, Streamlit app
- [x] 9. Answer-key tests, coverage, GitHub Actions
- [ ] 10. README, demo, publishing (README done; demo GIF and going public wait for the user)

## Success criteria

- Catches all 15 planted errors in the messy sample album.
- Zero false errors on the clean sample EP.
- Full check (rules + consistency, no AI) runs in under 2 seconds.
- AI pass is one call per release, under $0.01 per album, and can never produce an "error" (only notes and warnings).
- Quick start works from a fresh clone with no API key (demo mode).

## Out of scope

- Uploading to any distributor or calling distributor APIs.
- Audio analysis (loudness, duration from the file, silence).
- Looking up codes in real registries (ISRC/UPC ownership).
- Per-distributor rule presets (listed under "What I would build next").

## Risks

| Risk | Mitigation |
| --- | --- |
| Rules differ between distributors | Every rule lives in an editable `rules.yaml`; README tells users to check their distributor's own guidelines. |
| AI suggests wrong fixes | AI issues are notes/warnings only, must quote the exact text they refer to (others are dropped), and fixes stay suggestions. |
| False alarms annoy users | Clean EP must produce zero errors; answer-key tests guard it. |
| Fuzzy name matching flags two different people | Similarity threshold 85% after normalising; result is a warning, not an error. |
| API key leaks | `.env` git-ignored before first commit, gitleaks pre-commit hook, history scan before going public. |

## Design decisions

- Rule engine: each rule in `rules.yaml` names a *check kind* (`required`, `pattern`, `forbid`, `gtin`, `splits`, ...) plus parameters. New rules of an existing kind (a new banned phrase, a new required field, a new code format) need no code changes.
- One `Issue(rule_id, severity, location, field, message, suggestion)` type for rules, consistency checks and the AI pass.
- Severities: **error** blocks release, **warning** fix soon, **note** for information. Banner: red if any error, amber if any warning, green otherwise.
- The messy album has one cover image, so planted errors 14 (too small) and 15 (not square) are both on that one image (1000 × 960 px).
- Sample release dates for clean samples are set far in the future so the "date in the past" warning stays quiet for years.
