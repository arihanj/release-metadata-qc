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
| 10. README, demo, publishing | Not started | | |

## Waiting on the user (do these at the end)

1. `gh auth login --web --git-protocol https`, then Claude creates the private repo, pushes, opens and closes the 10 phase issues.
2. Enable Secret scanning and Push protection in the repo settings.
3. Confirm the commit name/email.
