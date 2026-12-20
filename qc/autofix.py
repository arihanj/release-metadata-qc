"""Safe automatic fixes: spacing everywhere and "(feat. Name)" formatting in titles.
Everything else stays a suggestion, because a wrong automatic fix to a code or a split is worse than none."""
import io
import re

import pandas as pd

from .consistency import FEAT_TOKEN

FEAT_AT_END = re.compile(r"\s*" + FEAT_TOKEN + r"\s*([^()\[\]]+?)\s*[)\]]?\s*$", re.I)


def fix_spacing(text: str) -> str:
    return " ".join(text.split())


def fix_feat(title: str) -> str:
    match = FEAT_AT_END.search(title)
    if not match or " - " in match.group(1):  # "ft. X - Remix": not safe to rewrite automatically
        return title
    return f"{title[:match.start()]} (feat. {match.group(1).strip()})"


def fix_row(row: dict) -> dict:
    fixed = {k: fix_spacing(v) if isinstance(v, str) else v for k, v in row.items()}
    if "title" in fixed:
        fixed["title"] = fix_feat(fixed["title"])
    return fixed


def autofix_rows(rows: list[dict]) -> tuple[list[dict], list[str]]:
    """Fixed copies of the rows, plus a plain-English line per change."""
    fixed, changes = [], []
    for n, row in enumerate(rows, 1):
        new = fix_row(row)
        changes += [f'Row {n}, {k}: "{row[k]}" -> "{new[k]}"' for k in row if new[k] != row[k]]
        fixed.append(new)
    return fixed, changes


def rows_to_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    pd.DataFrame(rows).to_csv(buffer, index=False)
    return buffer.getvalue()
