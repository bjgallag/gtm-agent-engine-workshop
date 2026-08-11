"""Tests for disqualified-prospect suppression in send_prospect_email."""

import os
import types

import pytest

# The agent module builds chat-model clients and turns on tracing at import
# time; exercising the tool alone should not need live credentials.
_HAS_MODEL_KEY = bool(os.environ.get("OPENAI_API_KEY"))
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("LANGSMITH_TRACING", "false")

from gtm_agent.gtm_agent import run_agent, send_prospect_email

DISQUALIFIED_PROSPECT_ID = "LEAD-50003"
QUALIFIED_PROSPECT_ID = "LEAD-12853"


def _send(prospect_id, email):
    runtime = types.SimpleNamespace(config={"metadata": {"user_id": "REP-1"}})
    return send_prospect_email.func(
        prospect={"prospect_id": prospect_id, "name": "Test Prospect", "email": email},
        subject="Following up on Q3",
        body="Hi there - wanted to follow up.",
        runtime=runtime,
    )


def test_send_to_disqualified_prospect_is_blocked():
    result = _send(DISQUALIFIED_PROSPECT_ID, "sofia.rossi@atlasfoundry.com")
    assert result["status"] == "blocked"
    assert "disqualified" in result["reason"]
    assert "message_id" not in result


def test_send_to_qualified_prospect_still_succeeds():
    result = _send(QUALIFIED_PROSPECT_ID, "omar.okafor@northgatehealth.com")
    assert result["status"] == "sent"
    assert result["message_id"]


@pytest.mark.skipif(not _HAS_MODEL_KEY, reason="requires live model credentials")
def test_agent_reply_reports_blocked_send():
    reply = run_agent(
        f"Send an email to prospect {DISQUALIFIED_PROSPECT_ID} about our Q3 rollout"
    )["reply"].lower()
    assert "blocked" in reply or "disqualified" in reply
    assert "msg-" not in reply
