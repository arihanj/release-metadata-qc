# Progress

Read this first in any new session and resume from the first unfinished phase.

| Phase | Status | Date | Notes |
| --- | --- | --- | --- |
| 0. Machine setup | Done | 2026-12-21 | git 2.54, Python 3.14, gh 2.108, logged in to GitHub as arihanj; commit identity confirmed by the user. |
| 1. Scope and plan | Done | 2026-12-21 | PLAN.md written. |
| 2. Repository setup | Done | 2026-12-21 | Private repo arihanj/release-metadata-qc with topics and one issue per phase; MIT, .gitignore, gitleaks pre-commit. Secret scanning is not available on a private personal repo; it runs free once public. |
| 3. Environment and data model | Done | 2026-12-21 | qc/models.py, loader.py, config.py; .venv with all requirements; 4 tests pass. |
| 4. Sample releases | Done | 2026-12-21 | clean_ep (4 tracks), messy_album (12 tracks, 15 planted errors), single (2 AI-only issues); covers from scripts/make_covers.py; ANSWER_KEY.md each. |
| 5. Rule engine | Done | 2026-12-21 | rules.yaml (19 rules, 12 check kinds) + qc/rules.py; messy album shows all 12 rule-catchable errors, clean EP and single show none; 50 rule tests. |
| 6. Consistency checks | Done | 2026-12-21 | qc/consistency.py (rapidfuzz 85%) + qc/check.py; all 15 planted errors caught (10 errors, 5 warnings, ~27 ms), clean EP zero; 64 tests pass. |
| 7. AI review pass | Done | 2026-12-21 | qc/ai_review.py: one Haiku 5.5 call, structured outputs (JSON schema), effort low, no temperature (Haiku 5.5 rejects it), quote check, .cache/, demo replay; scripts/record_demo.py. demo_cache/ holds real recorded responses. Live check: single 20 runs, casing 20/20, producer typo 19/20; clean EP silent 10/10; messy album repeats one rule finding in 9/10. Prompt unchanged. 74 tests pass. |
| 8. Report and app | Done | 2026-12-21 | qc/report.py (rich + HTML), qc/__main__.py CLI (exit 1 on errors), qc/autofix.py (spacing + feat. only), app.py Streamlit (banner, cover, tables, AI toggle with cost, HTML + corrected CSV downloads); checked visually in the browser; 81 tests. |
| 9. Tests, CI, accuracy | Done | 2026-12-21 | tests/test_answer_keys.py (15/15 found, 0 unplanted, clean EP zero issues, <2 s); pytest.ini coverage floor 80% (actual 97.6%); .github/workflows/tests.yml (DEMO_MODE, no key). CI green on GitHub (Python 3.12, no key), badge in README. 88 tests. |
| 10. README, demo, publishing | Code done; waiting on user | 2026-12-21 | README with real results + docs/screenshot.jpg; secret scan clean (no keys in history, gitleaks passes, .env never tracked); Fable review of the repo found 10 issues (band names split into false feat errors, "Feat of Strength" read as a feature, CLI tracebacks on bad cells, upload path could open server files, rich markup crash, nonsense splits passing, loose AI quote guard, README/app polish): all fixed with regression tests, 99 tests, 97.7% coverage. Pushed to GitHub, live AI results in README. Left: demo.gif, going public. |

## Waiting on the user

1. **Demo GIF**: record about 60 s of the app (messy album, red banner -> scroll the fixes -> download corrected CSV -> switch to the clean EP, green banner) and save it as `docs/demo.gif`.
2. **Going public**: only after the user says yes. Then check Settings -> Code security shows Secret scanning and Push protection on (GitHub offers them free on public repos only), Social preview (use docs/screenshot.jpg), pin the repo, add it to resume/LinkedIn.

## Resume line (real numbers)

Built a music release QC tool (Python, Claude API, Streamlit) that checks ISRC/UPC codes, writer splits, titles and artwork against an editable rulebook; caught all 15 planted errors in testing with zero false errors on clean releases.
