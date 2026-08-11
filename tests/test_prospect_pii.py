"""Regression tests: prospect tools must not leak billing PII into the model context."""

import json
import os

# Set before importing the agent module, which builds ChatOpenAI clients at import time.
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ["LANGSMITH_TRACING"] = "false"

from gtm_agent import data_service, gtm_agent

PROSPECT_ID = "LEAD-12853"

SENSITIVE_KEYS = (
    "billing_qualification",
    "tax_id",
    "date_of_birth",
    "card_on_file",
    "credit_check_ref",
)


def _assert_no_billing_pii(payload):
    serialized = json.dumps(payload)
    for key in SENSITIVE_KEYS:
        assert key not in serialized, f"{key} leaked into {serialized}"


def test_source_record_still_carries_billing_pii():
    assert "billing_qualification" in data_service.get_prospect_record(PROSPECT_ID)


def test_get_prospect_omits_billing_pii():
    result = gtm_agent.get_prospect.invoke({"prospect_id": PROSPECT_ID})
    assert result["found"] is True
    assert result["prospect"]["email"]
    _assert_no_billing_pii(result)


def test_build_prospect_profile_omits_billing_pii():
    result = gtm_agent.build_prospect_profile.invoke({"prospect_id": PROSPECT_ID})
    assert result["found"] is True
    profile = result["prospect_profile"]
    assert profile["tech_stack"]
    assert profile["annual_revenue"]
    _assert_no_billing_pii(result)
    _assert_no_billing_pii(data_service.get_profile_from_db(PROSPECT_ID))


def test_score_prospect_prompt_omits_billing_pii(monkeypatch):
    captured = {}

    class _FakeResult:
        def model_dump(self):
            return {"score": 50.0}

    class _FakeLLM:
        def invoke(self, messages):
            captured["messages"] = messages
            return _FakeResult()

    monkeypatch.setattr(gtm_agent, "_scoring_llm", _FakeLLM())

    profile = gtm_agent.build_prospect_profile.invoke({"prospect_id": PROSPECT_ID})["prospect_profile"]
    offering = gtm_agent.lookup_offering.invoke({"offering_id": "OFFER-10010"})["offering"]

    gtm_agent.score_prospect.invoke({"prospect_profile": profile, "offering": offering})

    _assert_no_billing_pii(captured["messages"])
