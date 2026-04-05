"""Tests for VDI endpoint health monitor."""
import pytest
from datetime import datetime, timedelta

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import Endpoint, EndpointType, EndpointStatus, FSLogixStatus, Priority
from endpoint_monitor import (
    get_sample_endpoints,
    classify_fault_priority,
    generate_endpoint_incidents,
    run_health_check,
)


def make_endpoint(status=EndpointStatus.HEALTHY, floor="3rd Floor",
                  endpoint_type=EndpointType.THIN_CLIENT, fslogix=None):
    return Endpoint("T001", "TC-TEST-001", endpoint_type, "test.user", floor,
                    status, datetime.now(), fslogix, "S-TEST-001")


class TestEndpointModel:
    def test_healthy_endpoint_is_healthy(self):
        ep = make_endpoint(EndpointStatus.HEALTHY)
        assert ep.is_healthy is True

    def test_disconnected_endpoint_not_healthy(self):
        ep = make_endpoint(EndpointStatus.DISCONNECTED)
        assert ep.is_healthy is False

    def test_profile_fault_needs_2nd_line(self):
        ep = make_endpoint(EndpointStatus.PROFILE_FAULT)
        assert ep.needs_2nd_line is True

    def test_app_delivery_fault_needs_2nd_line(self):
        ep = make_endpoint(EndpointStatus.APP_DELIVERY_FAULT)
        assert ep.needs_2nd_line is True

    def test_healthy_does_not_need_2nd_line(self):
        ep = make_endpoint(EndpointStatus.HEALTHY)
        assert ep.needs_2nd_line is False

    def test_offline_does_not_need_2nd_line(self):
        ep = make_endpoint(EndpointStatus.OFFLINE)
        assert ep.needs_2nd_line is False


class TestFaultPriority:
    def test_trading_floor_profile_fault_is_p1(self):
        ep = make_endpoint(EndpointStatus.PROFILE_FAULT, "Trading Floor")
        assert classify_fault_priority(ep) == Priority.P1

    def test_trading_floor_disconnected_is_p1(self):
        ep = make_endpoint(EndpointStatus.DISCONNECTED, "Trading Floor")
        assert classify_fault_priority(ep) == Priority.P1

    def test_trading_floor_app_fault_is_p1(self):
        ep = make_endpoint(EndpointStatus.APP_DELIVERY_FAULT, "Trading Floor")
        assert classify_fault_priority(ep) == Priority.P1

    def test_non_trading_profile_fault_is_p2(self):
        ep = make_endpoint(EndpointStatus.PROFILE_FAULT, "3rd Floor")
        assert classify_fault_priority(ep) == Priority.P2

    def test_non_trading_disconnected_is_p2(self):
        ep = make_endpoint(EndpointStatus.DISCONNECTED, "3rd Floor")
        assert classify_fault_priority(ep) == Priority.P2

    def test_performance_degraded_is_p3(self):
        ep = make_endpoint(EndpointStatus.PERFORMANCE_DEGRADED)
        assert classify_fault_priority(ep) == Priority.P3

    def test_offline_is_p3(self):
        ep = make_endpoint(EndpointStatus.OFFLINE)
        assert classify_fault_priority(ep) == Priority.P3

    def test_healthy_is_p4(self):
        ep = make_endpoint(EndpointStatus.HEALTHY)
        assert classify_fault_priority(ep) == Priority.P4


class TestIncidentGeneration:
    def test_healthy_endpoints_generate_no_incidents(self):
        endpoints = [make_endpoint(EndpointStatus.HEALTHY) for _ in range(3)]
        incidents = generate_endpoint_incidents(endpoints)
        assert len(incidents) == 0

    def test_faulty_endpoint_generates_incident(self):
        ep = make_endpoint(EndpointStatus.PROFILE_FAULT)
        incidents = generate_endpoint_incidents([ep])
        assert len(incidents) == 1

    def test_incident_contains_endpoint_hostname(self):
        ep = make_endpoint(EndpointStatus.DISCONNECTED)
        incidents = generate_endpoint_incidents([ep])
        assert "TC-TEST-001" in incidents[0].title

    def test_incident_has_correct_category(self):
        ep = make_endpoint(EndpointStatus.APP_DELIVERY_FAULT)
        incidents = generate_endpoint_incidents([ep])
        assert incidents[0].category == "Desktop / VDI"

    def test_p1_incident_has_sla_breach_time(self):
        ep = make_endpoint(EndpointStatus.PROFILE_FAULT, "Trading Floor")
        incidents = generate_endpoint_incidents([ep])
        assert incidents[0].sla_breach_time is not None

    def test_p4_incident_has_no_sla_breach_time(self):
        ep = make_endpoint(EndpointStatus.HEALTHY)
        # Healthy produces no incidents — test with P3
        ep2 = make_endpoint(EndpointStatus.OFFLINE)
        incidents = generate_endpoint_incidents([ep2])
        assert incidents[0].sla_breach_time is None


class TestRunHealthCheck:
    def test_health_check_counts_correctly(self):
        endpoints = get_sample_endpoints()
        healthy, faults, incidents = run_health_check(endpoints)
        assert healthy + faults == len(endpoints)
        assert len(incidents) == faults

    def test_all_healthy_returns_no_incidents(self):
        endpoints = [make_endpoint(EndpointStatus.HEALTHY) for _ in range(5)]
        healthy, faults, incidents = run_health_check(endpoints)
        assert healthy == 5
        assert faults == 0
        assert len(incidents) == 0

    def test_sample_endpoints_have_faults(self):
        endpoints = get_sample_endpoints()
        _, faults, _ = run_health_check(endpoints)
        assert faults > 0
