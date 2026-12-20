"""Optional AI review pass: one Claude call per release for what rules miss
(likely typos in names, odd capitalisation, credits that do not fit together).

AI issues are notes or warnings, never errors, so they can never block a release.
Each must quote text (3+ characters) that is really in the field it names; anything else is dropped.
Demo mode (the default) replays saved responses from demo_cache/ and never calls the API.
"""
import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import config
from .models import Issue, Release, Track
from .rules import location

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / ".cache"
DEMO_DIR = ROOT / "demo_cache"
PRICING_PATH = ROOT / "pricing.yaml"

SYSTEM_PROMPT = """You check music release metadata before it goes to a distributor.

Rule-based checks already cover: ISRC and UPC codes, writer splits, required fields, artwork, explicit flags, words like "Official Audio" in titles, ALL CAPS titles, "(feat. Name)" formatting, and the same name spelled two different ways inside the release. Do not report any of those.

Report only what those rules cannot see:
- typo: a person's or artist's name that is probably misspelled, such as swapped or doubled letters in a common first name or surname.
- capitalisation: a title with odd capitals inside a word (for example "tHe" or "LoVe"). Normal title case, sentence case and deliberate all-lowercase styling are fine.
- credit_mismatch: credits that do not fit together, such as the same person as primary and featured artist on one track, a name in the wrong field, or a role that makes no sense.

For every issue:
- quote: copy the exact text, character for character, from one value in the data. Issues whose quote is not found in that location are thrown away.
- location: "release" or the track's location exactly as given (for example "track 3"). field: the field the quote comes from.
- severity: "note" if unsure, "warning" if you are confident it is a mistake.
- problem: one short sentence. suggestion: one short, concrete fix.

Report nothing rather than guess. An empty list is the right answer for clean data."""

SCHEMA = {
    "type": "object",
    "properties": {
        "issues": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["typo", "capitalisation", "credit_mismatch"]},
                    "severity": {"type": "string", "enum": ["note", "warning"]},
                    "location": {"type": "string"},
                    "field": {"type": "string"},
                    "quote": {"type": "string"},
                    "problem": {"type": "string"},
                    "suggestion": {"type": "string"},
                },
                "required": ["kind", "severity", "location", "field", "quote", "problem", "suggestion"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["issues"],
    "additionalProperties": False,
}


@dataclass
class AIReview:
    issues: list[Issue] = field(default_factory=list)
    source: str = "skipped"  # live | cache | demo | skipped
    cost_usd: float = 0.0
    dropped: int = 0
    message: str = ""


def build_payload(release: Release, tracks: list[Track]) -> dict:
    """Only names, titles and credits go to the model: no codes, splits, dates or file paths."""
    return {
        "release": {"location": "release", "title": release.title, "primary_artist": release.primary_artist,
                    "label": release.label},
        "tracks": [{
            "location": location(t), "title": t.title, "primary_artists": t.primary_artists,
            "featured_artists": t.featured_artists, "writers": [{"name": w.name, "role": w.role} for w in t.writers],
            "producers": t.producers,
        } for t in tracks],
    }


def payload_text(payload: dict) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=1)


def cache_key(model: str, text: str) -> str:
    raw = "\n".join([model, SYSTEM_PROMPT, json.dumps(SCHEMA, sort_keys=True), text])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def call_model(client, model: str, text: str) -> dict:
    """One Messages API call. Haiku 5.5 rejects a non-default temperature, so determinism comes
    from structured outputs (a fixed JSON schema), low effort and the on-disk cache instead."""
    response = client.messages.create(
        model=model,
        max_tokens=8000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": text}],
    )
    answer = next((b.text for b in response.content if b.type == "text"), "")
    if response.stop_reason != "end_turn" or not answer:
        answer = '{"issues": []}'  # refusal or cut-off: report nothing rather than half an answer
    return {"model": model, "text": answer, "stop_reason": response.stop_reason, "recorded": "live",
            "usage": {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}}


def cost_usd(model: str, usage: dict | None) -> float:
    prices = (yaml.safe_load(PRICING_PATH.read_text(encoding="utf-8")) or {}).get(model)
    if not prices or not usage:
        return 0.0
    return usage["input_tokens"] * prices["input"] / 1e6 + usage["output_tokens"] * prices["output"] / 1e6


def _strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def parse_issues(answer: str, payload: dict) -> tuple[list[Issue], int]:
    """Turn the model's JSON into Issues; drop any whose quote is not in that location's data."""
    records = {r["location"]: r for r in [payload["release"], *payload["tracks"]]}
    issues, dropped = [], 0
    for item in json.loads(answer).get("issues", []):
        quote, field_name = item.get("quote", ""), item.get("field", "")
        values = _strings(records.get(item.get("location"), {}).get(field_name)) if field_name != "location" else []
        if len(quote.strip()) < 3 or not any(quote in s for s in values):
            dropped += 1
            continue
        issues.append(Issue(
            rule_id=f"ai.{item.get('kind', 'other')}",
            severity="warning" if item.get("severity") == "warning" else "note",  # never "error"
            location=item["location"], field=item.get("field", ""),
            message=f'{item.get("problem", "").strip()} (AI, quoting "{quote}")',
            suggestion=item.get("suggestion", ""),
        ))
    return issues, dropped


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def review(release: Release, tracks: list[Track], client=None) -> AIReview:
    model = config.model()
    payload = build_payload(release, tracks)
    text = payload_text(payload)
    key = cache_key(model, text)

    if config.demo_mode():
        path = DEMO_DIR / f"{key}.json"
        if not path.exists():
            return AIReview(message="Demo mode: there is no saved AI response for this release. "
                                    "Set DEMO_MODE=false and add ANTHROPIC_API_KEY to .env to run the AI pass live.")
        entry, source = _read(path), "demo"
        message = "Demo mode: replayed a saved AI response (no API call, no cost)."
        if entry.get("recorded") != "live":
            message += " This saved response is a hand-written placeholder; run scripts/record_demo.py to record a live one."
    else:
        path = CACHE_DIR / f"{key}.json"
        if path.exists():
            entry, source, message = _read(path), "cache", "Reused a cached AI response (no API call, no cost)."
        else:
            if client is None:
                if not config.api_key():
                    return AIReview(message="AI pass skipped: add ANTHROPIC_API_KEY to .env (or set DEMO_MODE=true).")
                import anthropic
                client = anthropic.Anthropic(api_key=config.api_key())
            entry = call_model(client, model, text)
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding="utf-8")
            source, message = "live", f"Live AI pass with {model}."

    issues, dropped = parse_issues(entry["text"], payload)
    cost = cost_usd(model, entry.get("usage")) if source == "live" else 0.0
    if dropped:
        message += f" Dropped {dropped} AI suggestion(s) that quoted text not found in the release."
    return AIReview(issues=issues, source=source, cost_usd=cost, dropped=dropped, message=message)
