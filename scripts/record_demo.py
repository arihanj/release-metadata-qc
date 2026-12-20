"""Record demo_cache/: one live AI call per sample release, replayed later in demo mode.

Needs ANTHROPIC_API_KEY in .env. Run again after changing the prompt, the model or the samples:
    python scripts/record_demo.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import anthropic  # noqa: E402

from qc import config  # noqa: E402
from qc.ai_review import DEMO_DIR, build_payload, cache_key, call_model, cost_usd, payload_text  # noqa: E402
from qc.loader import load_release  # noqa: E402


def main():
    if not config.api_key():
        sys.exit("Put ANTHROPIC_API_KEY in .env first.")
    client, model = anthropic.Anthropic(api_key=config.api_key()), config.model()
    for old in DEMO_DIR.glob("*.json"):
        old.unlink()
    total = 0.0
    for folder in sorted(p for p in (ROOT / "sample_data").iterdir() if p.is_dir()):
        text = payload_text(build_payload(*load_release(folder)))
        entry = call_model(client, model, text)
        entry["sample"] = folder.name
        (DEMO_DIR / f"{cache_key(model, text)}.json").write_text(json.dumps(entry, indent=2, ensure_ascii=False), encoding="utf-8")
        cost = cost_usd(model, entry["usage"])
        total += cost
        print(f"{folder.name}: {len(json.loads(entry['text'])['issues'])} issues, {entry['usage']}, ${cost:.5f}")
    print(f"total ${total:.5f}")


if __name__ == "__main__":
    main()
