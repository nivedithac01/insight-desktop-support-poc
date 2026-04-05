"""Tests for FSLogix profile diagnostics."""
import pytest
from datetime import datetime, timedelta

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import FSLogixContainer, FSLogixStatus, Priority
from fslogix_diagnostics import (
    get_sample_containers,
    analyse_containers,
    generate_remediation_plan,
    generate_fslogix_incidents,
)


def make_container(status=FSLogixStatus.MOUNTED, size_gb=5.0, user="test.user",
                   error_code=None, notes=""):
    return FSLogixContainer("C-TEST", user, r"\\fs01\profiles\test.vhd",
                             size_gb, status, datetime.now(), error_code, notes)


class TestFSLogixContainerModel:
    def test_mounted_is_not_oversized_by_default(self):
        c = make_container(FSLogixStatus.MOUNTED, 5.0)
        assert c.is_oversized is False

    def test_oversized_threshold_is_20gb(self):
        c = make_container(FSLogixStatus.MOUNTED, 20.1)
        assert c.is_oversized is True

    def test_exactly_20gb_is_not_oversized(self):
        c = make_container(FSLogixStatus.MOUNTED, 20.0)
        assert c.is_oversized is False

    def test_corrupted_needs_remediation(self):
        c = make_container(FSLogixStatus.CORRUPTED)
        assert c.needs_remediation is True

    def test_not_mounted_needs_remediation(self):
        c = make_container(FSLogixStatus.NOT_MOUNTED)
        assert c.needs_remediation is True

    def test_orphaned_needs_remediation(self):
        c = make_container(FSLogixStatus.ORPHANED)
        assert c.needs_remediation is True

    def test_mounted_does_not_need_remediation(self):
        c = make_container(FSLogixStatus.MOUNTED)
        assert c.needs_remediation is False

    def test_size_anomaly_does_not_need_remediation(self):
        c = make_container(FSLogixStatus.SIZE_ANOMALY)
        assert c.needs_remediation is False


class TestAnalyseContainers:
    def test_counts_mounted_correctly(self):
        containers = [
            make_container(FSLogixStatus.MOUNTED),
            make_container(FSLogixStatus.MOUNTED),
            make_container(FSLogixStatus.NOT_MOUNTED),
        ]
        result = analyse_containers(containers)
        assert result["mounted"] == 2
        assert result["not_mounted"] == 1

    def test_counts_corrupted(self):
        containers = [make_container(FSLogixStatus.CORRUPTED)]
        result = analyse_containers(containers)
        assert result["corrupted"] == 1

    def test_counts_orphaned(self):
        containers = [make_container(FSLogixStatus.ORPHANED)]
        result = analyse_containers(containers)
        assert result["orphaned"] == 1

    def test_counts_oversized(self):
        containers = [
            make_container(FSLogixStatus.MOUNTED, 25.0),
            make_container(FSLogixStatus.MOUNTED, 5.0),
        ]
        result = analyse_containers(containers)
        assert result["oversized"] == 1

    def test_sample_containers_have_issues(self):
        result = analyse_containers(get_sample_containers())
        assert result["total"] > 0
        assert len(result["needs_remediation"]) > 0


class TestRemediationPlan:
    def test_not_mounted_plan_mentions_lock_files(self):
        c = make_container(FSLogixStatus.NOT_MOUNTED, error_code="0x80070002")
        plan = generate_remediation_plan(c)
        assert "lock" in plan.lower() or "Lock" in plan

    def test_corrupted_plan_mentions_backup(self):
        c = make_container(FSLogixStatus.CORRUPTED)
        plan = generate_remediation_plan(c)
        assert "backup" in plan.lower() or "Back up" in plan

    def test_orphaned_plan_mentions_quarantine(self):
        c = make_container(FSLogixStatus.ORPHANED)
        plan = generate_remediation_plan(c)
        assert "quarantine" in plan.lower()

    def test_mounted_plan_is_no_action(self):
        c = make_container(FSLogixStatus.MOUNTED)
        plan = generate_remediation_plan(c)
        assert "No remediation" in plan


class TestFSLogixIncidents:
    def test_corrupted_generates_p1(self):
        c = make_container(FSLogixStatus.CORRUPTED)
        incidents = generate_fslogix_incidents([c])
        assert len(incidents) == 1
        assert incidents[0].priority == Priority.P1

    def test_not_mounted_generates_p2(self):
        c = make_container(FSLogixStatus.NOT_MOUNTED)
        incidents = generate_fslogix_incidents([c])
        assert incidents[0].priority == Priority.P2

    def test_orphaned_generates_p3(self):
        c = make_container(FSLogixStatus.ORPHANED)
        incidents = generate_fslogix_incidents([c])
        assert incidents[0].priority == Priority.P3

    def test_mounted_generates_no_incident(self):
        c = make_container(FSLogixStatus.MOUNTED)
        incidents = generate_fslogix_incidents([c])
        assert len(incidents) == 0

    def test_incident_category_is_fslogix(self):
        c = make_container(FSLogixStatus.CORRUPTED)
        incidents = generate_fslogix_incidents([c])
        assert "FSLogix" in incidents[0].category
