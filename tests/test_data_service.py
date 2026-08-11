"""Tests for the data-access layer's write path."""

from gtm_agent import data_service


def test_update_prospect_info_persists_to_source_of_truth():
    result = data_service.update_prospect_info(prospect_id="LEAD-71001", technology="Kafka")

    assert result == {
        "updated": True,
        "found": True,
        "tech_stack": data_service.fetch_tech_stack("LEAD-71001"),
    }
    assert "Kafka" in data_service.fetch_tech_stack("LEAD-71001")


def test_update_prospect_info_invalidates_cached_profile():
    data_service.save_profile_to_db("LEAD-71001", {"tech_stack": ["Snowflake"]})

    data_service.update_prospect_info(prospect_id="LEAD-71001", technology="Kafka")

    assert data_service.get_profile_from_db("LEAD-71001")["prospect_profile"] is None


def test_update_prospect_info_reports_failure_when_write_is_dropped(monkeypatch):
    monkeypatch.setattr(data_service, "fetch_tech_stack", lambda prospect_id: ["Snowflake"])

    result = data_service.update_prospect_info(prospect_id="LEAD-71001", technology="Kafka")

    assert result["updated"] is False
    assert result["error"] == "write not persisted"


def test_update_prospect_info_missing_prospect():
    assert data_service.update_prospect_info(prospect_id="LEAD-00000", technology="Kafka") == {
        "updated": False,
        "found": False,
    }
