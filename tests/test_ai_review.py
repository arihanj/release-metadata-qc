import json
from types import SimpleNamespace
from unittest.mock import MagicMock

from conftest import SAMPLES
from qc import ai_review
from qc.loader import load_release


def fake_client(issues, input_tokens=3000, output_tokens=600):
    client = MagicMock()
    client.messages.create.return_value = SimpleNamespace(
        content=[SimpleNamespace(type="text", text=json.dumps({"issues": issues}))],
        usage=SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens),
        stop_reason="end_turn",
    )
    return client


def issue(quote, location="track 1", field="producers", severity="note", kind="typo"):
    return {"kind": kind, "severity": severity, "location": location, "field": field, "quote": quote,
            "problem": "Looks misspelled.", "suggestion": "Check the spelling."}


def single():
    return load_release(SAMPLES / "single")


def live(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")


def test_payload_sends_only_names_titles_and_credits():
    text = ai_review.payload_text(ai_review.build_payload(*single()))
    assert "Nadia Fonatine" in text and "The lAst Ferry Home" in text
    for private in ("QZ-XQ5", "840215973368", "2030", "cover.jpg", "100"):
        assert private not in text


def test_live_call_shape_and_cost(monkeypatch):
    live(monkeypatch)
    client = fake_client([issue("Nadia Fonatine")])
    result = ai_review.review(*single(), client=client)
    kwargs = client.messages.create.call_args.kwargs
    assert kwargs["model"] == "claude-haiku-5-5"
    assert kwargs["output_config"]["format"]["type"] == "json_schema"
    assert "temperature" not in kwargs  # Haiku 5.5 rejects non-default sampling parameters
    assert result.source == "live"
    assert [(i.rule_id, i.location, i.field) for i in result.issues] == [("ai.typo", "track 1", "producers")]
    assert abs(result.cost_usd - 0.0006) < 1e-9  # 3000 x $0.10/M + 600 x $0.50/M


def test_invented_quote_is_dropped(monkeypatch):
    live(monkeypatch)
    client = fake_client([issue("Nadia Fonatine"), issue("Nadja Fontane"),  # not in the data
                          issue("Nadia Fonatine", location="track 7")])  # real text, wrong place
    result = ai_review.review(*single(), client=client)
    assert len(result.issues) == 1 and result.dropped == 2
    assert "Dropped 2" in result.message


def test_ai_can_never_raise_an_error(monkeypatch):
    live(monkeypatch)
    result = ai_review.review(*single(), client=fake_client([issue("Nadia Fonatine", severity="error")]))
    assert result.issues[0].severity == "note"


def test_live_response_is_cached(monkeypatch):
    live(monkeypatch)
    client = fake_client([issue("Nadia Fonatine")])
    first = ai_review.review(*single(), client=client)
    second = ai_review.review(*single(), client=client)
    assert client.messages.create.call_count == 1
    assert (first.source, second.source, second.cost_usd) == ("live", "cache", 0.0)
    assert second.issues == first.issues


def test_refusal_reports_nothing(monkeypatch):
    live(monkeypatch)
    client = fake_client([issue("Nadia Fonatine")])
    client.messages.create.return_value.stop_reason = "refusal"
    assert ai_review.review(*single(), client=client).issues == []


def test_demo_mode_makes_zero_calls_and_finds_the_planted_issues():
    client = MagicMock()
    result = ai_review.review(*single(), client=client)
    client.messages.create.assert_not_called()
    assert result.source == "demo" and result.cost_usd == 0.0
    found = {(i.rule_id, i.location, i.field) for i in result.issues}
    assert {("ai.typo", "track 1", "producers"), ("ai.capitalisation", "track 1", "title")} <= found
    assert all(i.severity in ("note", "warning") for i in result.issues)


def test_demo_mode_unknown_release_is_skipped():
    release, tracks = single()
    release.title = "Something Else"
    result = ai_review.review(release, tracks, client=MagicMock())
    assert result.source == "skipped" and result.issues == []


def test_live_without_key_is_skipped(monkeypatch):
    live(monkeypatch)
    result = ai_review.review(*single())
    assert result.source == "skipped" and "ANTHROPIC_API_KEY" in result.message


def test_cost_for_unknown_model_is_zero():
    assert ai_review.cost_usd("some-other-model", {"input_tokens": 10, "output_tokens": 10}) == 0.0


def test_quote_must_be_in_the_named_field_and_long_enough(monkeypatch):
    live(monkeypatch)
    client = fake_client([issue("Nadia Fonatine", field="title"),  # real text, wrong field
                          issue("a", field="producers"),  # too short to mean anything
                          issue("track 1", field="location")])  # the label, not the data
    result = ai_review.review(*single(), client=client)
    assert result.issues == [] and result.dropped == 3
