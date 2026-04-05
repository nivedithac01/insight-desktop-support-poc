"""Tests for ServiceNow incident reporter."""
import pytest
from datetime import datetime

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Incident, Priority
from servicenow_reporter import (
    format_for_servicenow,
    export_incidents_to_servicenow,
    generate_sla_summary,
    SLA_TARGET_HOURS,
)


def make_incident(priority=Priority.P2, category="Desktop / VDI"):
    return Incident(
        incident_id="INC9001",
        title="Test incident",
        description="Test description",
        priority=priority,
        category=category,
        affected_user="test.user",
        affected_device="TC-TEST-001",
        created_at=datetime.now(),
    )


class TestSLATargets:
    def test_p1_sla_is_2hrs(self):
        assert SLA_TARGET_HOURS[Priority.P1] == 2

    def test_p2_sla_is_4hrs(self):
        assert SLA_TARGET_HOURS[Priority.P2] == 4

    def test_p3_sla_is_8hrs(self):
        assert SLA_TARGET_HOURS[Priority.P3] == 8

    def test_p4_sla_is_24hrs(self):
        assert SLA_TARGET_HOURS[Priority.P4] == 24


class TestFormatForServiceNow:
    def test_record_has_number(self):
        inc = make_incident()
        rec = format_for_servicenow(inc)
        assert rec["number"] == "INC9001"

    def test_record_has_priority(self):
        inc = make_incident(Priority.P1)
        rec = format_for_servicenow(inc)
        assert rec["priority"] == "P1"

    def test_record_has_sla_due(self):
        inc = make_incident()
        rec = format_for_servicenow(inc)
        assert "sla_due" in rec
        assert rec["sla_due"] != ""

    def test_record_assignment_group_desktop(self):
        inc = make_incident(category="Desktop / VDI")
        rec = format_for_servicenow(inc)
        assert "2nd Line" in rec["assignment_group"]

    def test_record_assignment_group_print(self):
        inc = make_incident(category="Print Services")
        rec = format_for_servicenow(inc)
        assert "2nd Line" in rec["assignment_group"]

    def test_record_has_all_required_fields(self):
        inc = make_incident()
        rec = format_for_servicenow(inc)
        required = ["number", "short_description", "description", "priority",
                    "category", "assignment_group", "state", "opened_at", "sla_due"]
        for field in required:
            assert field in rec, f"Missing field: {field}"

    def test_state_is_open(self):
        inc = make_incident()
        rec = format_for_servicenow(inc)
        assert rec["state"] == "Open"


class TestExportIncidents:
    def test_export_returns_correct_count(self):
        incidents = [make_incident() for _ in range(5)]
        records = export_incidents_to_servicenow(incidents)
        assert len(records) == 5

    def test_empty_list_returns_empty(self):
        records = export_incidents_to_servicenow([])
        assert records == []


class TestSLASummary:
    def test_summary_has_total(self):
        incidents = [make_incident() for _ in range(3)]
        summary = generate_sla_summary(incidents)
        assert summary["total"] == 3

    def test_summary_has_by_priority(self):
        incidents = [make_incident(Priority.P1), make_incident(Priority.P2)]
        summary = generate_sla_summary(incidents)
        assert summary["by_priority"]["P1"] == 1
        assert summary["by_priority"]["P2"] == 1

    def test_empty_incidents_summary(self):
        summary = generate_sla_summary([])
        assert summary["total"] == 0
        assert all(v == 0 for v in summary["by_priority"].values())
