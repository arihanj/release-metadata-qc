# Progress

Read this first in any new session and resume from the first unfinished phase.

| Phase | Status | Date | Notes |
| --- | --- | --- | --- |
| 0. Machine setup | Done | 2026-12-21 | git 2.54, Python 3.14, gh 2.108 installed. gh NOT logged in yet (user step, saved for the end). Repo-local git identity "Arihan Jain <arihan.v.jain@gmail.com>" (confirm with user). |
| 1. Scope and plan | Done | 2026-12-21 | PLAN.md written. |
| 2. Repository setup | Done (local) | 2026-12-21 | Local git repo, MIT, .gitignore, gitleaks pre-commit passing. GitHub repo, topics, issues, secret scanning wait for gh login. |
| 3. Environment and data model | Done | 2026-12-21 | qc/models.py, loader.py, config.py; .venv with all requirements; 4 tests pass. |
| 4. Sample releases | Done | 2026-12-21 | clean_ep (4 tracks), messy_album (12 tracks, 15 planted errors), single (2 AI-only issues); covers from scripts/make_covers.py; ANSWER_KEY.md each. |
| 5. Rule engine | Done | 2026-12-21 | rules.yaml (19 rules, 12 check kinds) + qc/rules.py; messy album shows all 12 rule-catchable errors, clean EP and single show none; 50 rule tests. |
| 6. Consistency checks | Done | 2026-12-21 | qc/consistency.py (rapidfuzz 85%) + qc/check.py; all 15 planted errors caught (10 errors, 5 warnings, ~27 ms), clean EP zero; 64 tests pass. |
| 7. AI review pass | Done (demo) | 2026-12-21 | qc/ai_review.py: one Haiku 5.5 call, structured outputs (JSON schema), effort low, no temperature (Haiku 5.5 rejects it), quote check, .cache/, demo replay; scripts/record_demo.py. demo_cache/ holds HAND-WRITTEN PLACEHOLDERS until the user runs record_demo.py with a key. 74 tests pass. |
| 8. Report and app | Done | 2026-12-21 | qc/report.py (rich + HTML), qc/__main__.py CLI (exit 1 on errors), qc/autofix.py (spacing + feat. only), app.py Streamlit (banner, cover, tables, AI toggle with cost, HTML + corrected CSV downloads); checked visually in the browser; 81 tests. |
| 9. Tests, CI, accuracy | Done (local) | 2026-12-21 | tests/test_answer_keys.py (15/15 found, 0 unplanted, clean EP zero issues, <2 s); pytest.ini coverage floor 80% (actual 97.6%); .github/workflows/tests.yml (DEMO_MODE, no key). CI run + badge wait for the GitHub push. 88 tests. |
| 10. README, demo, publishing | Code done; waiting on user | 2026-12-21 | README with real results + docs/screenshot.jpg; secret scan clean (no sk-ant in history, gitleaks passes, .env never tracked); Fable review of the repo found 10 issues (band names split into false feat errors, "Feat of Strength" read as a feature, CLI tracebacks on bad cells, upload path could open server files, rich markup crash, nonsense splits passing, loose AI quote guard, README/app polish): all fixed with regression tests, 99 tests, 97.7% coverage. Left: GitHub push, CI badge, demo.gif, live demo recording, going public. |

## Waiting on the user (everything else is done)

1. **GitHub login** (2 min): run `gh auth login --web --git-protocol https` in a terminal and approve in the browser. gh is installed at `%LOCALAPPDATA%\Microsoft\WinGet\Packages\GitHub.cli_*\bin\gh.exe` (open a new terminal so `gh` is on PATH).
   Then Claude: creates the private repo with description + topics, pushes main, opens/merges the phase-10 PR, creates the 10 phase issues and closes them, replaces `OWNER` in the README clone URL, adds the CI badge, confirms CI is green.
2. **Secret protection**: repo Settings -> Code security -> enable Secret scanning and Push protection.
3. **Commit identity**: commits use "Arihan Jain <arihan.v.jain@gmail.com>" (repo-local config). Say if that should change; it is easy to rewrite before the first push.
4. **Live AI recording** (optional, a few cents): put your key in `.env` (copy `.env.example`), then `python scripts/record_demo.py`. This replaces the hand-written placeholders in `demo_cache/`; then remove the placeholder sentence from the README.
5. **Demo GIF**: record about 60 s of the app (messy album, red banner -> scroll the fixes -> download corrected CSV -> switch to the clean EP, green banner) and save it as `docs/demo.gif`.
6. **Going public**: only after you say yes. Then Social preview (use docs/screenshot.jpg), pin the repo, add it to your resume/LinkedIn.

## Resume line (real numbers)

Built a music release QC tool (Python, Claude API, Streamlit) that checks ISRC/UPC codes, writer splits, titles and artwork against an editable rulebook; caught all 15 planted errors in testing with zero false errors on clean releases.
