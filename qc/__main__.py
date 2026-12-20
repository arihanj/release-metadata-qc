"""Command line: python -m qc <release folder> [--ai] [--html report.html]

Exit code 1 when the release has errors, so it can gate a script or CI job."""
import argparse
import sys
import time
from pathlib import Path

from rich.console import Console

from .ai_review import review
from .check import run_checks, sort_issues
from .loader import load_release
from .report import html_report, print_report, verdict


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m qc", description="Check a music release's metadata before distribution.")
    parser.add_argument("folder", help="folder with release.csv, tracks.csv and the cover image")
    parser.add_argument("--ai", action="store_true", help="also run the AI review pass (replayed from demo_cache/ unless DEMO_MODE=false)")
    parser.add_argument("--html", metavar="FILE", help="also write a self-contained HTML report")
    args = parser.parse_args(argv)
    console = Console()

    start = time.perf_counter()
    try:
        release, tracks = load_release(args.folder)
    except (ValueError, OSError) as exc:  # bad cell, bad layout or missing folder: one clear line, no traceback
        console.print(f"Could not read the release in {args.folder}: {exc}", style="bold red", markup=False)
        return 2
    issues = run_checks(release, tracks)
    elapsed = time.perf_counter() - start

    ai_message = ""
    if args.ai:
        result = review(release, tracks)
        issues = sort_issues(issues + result.issues)
        ai_message = result.message + (f" Cost: ${result.cost_usd:.5f}." if result.source == "live" else "")

    print_report(release, issues, console)
    console.print(f"Checked {len(tracks)} track{'' if len(tracks) == 1 else 's'} in {elapsed:.2f} s (rules and consistency checks, no AI).")
    if ai_message:
        console.print(ai_message)
    if args.html:
        Path(args.html).parent.mkdir(parents=True, exist_ok=True)
        Path(args.html).write_text(html_report(release, issues, ai_message), encoding="utf-8")
        console.print(f"HTML report written to {args.html}")
    return 1 if verdict(issues) == "not_ready" else 0


if __name__ == "__main__":
    sys.exit(main())
