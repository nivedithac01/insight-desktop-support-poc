"""
VDI Endpoint Health Monitor
Simulates health checks for Windows 11 virtual desktop sessions and Dell thin/zero clients
in Insight Investment's 100% VDI environment (Omnissa/VMware Horizon + FSLogix).
"""
from datetime import datetime, timedelta
from typing import List, Tuple

from models import (
    Endpoint, EndpointType, EndpointStatus, FSLogixStatus,
    Incident, Priority
)


def get_sample_endpoints() -> List[Endpoint]:
    """Return a sample fleet of thin clients and VDI sessions."""
    now = datetime.now()
    return [
        Endpoint("EP001", "TC-TF-001", EndpointType.THIN_CLIENT, "j.harrison", "Trading Floor",
                 EndpointStatus.HEALTHY, now, FSLogixStatus.MOUNTED, "S-TF-001"),
        Endpoint("EP002", "TC-TF-002", EndpointType.ZERO_CLIENT, "m.chen", "Trading Floor",
                 EndpointStatus.PROFILE_FAULT, now - timedelta(minutes=15),
                 FSLogixStatus.NOT_MOUNTED, "S-TF-002", "FSLogix container failed to mount at logon"),
        Endpoint("EP003", "TC-3F-001", EndpointType.THIN_CLIENT, "a.patel", "3rd Floor",
                 EndpointStatus.DISCONNECTED, now - timedelta(hours=2),
                 None, None, "Session dropped - no reconnect"),
        Endpoint("EP004", "TC-3F-002", EndpointType.THIN_CLIENT, "r.okonkwo", "3rd Floor",
                 EndpointStatus.HEALTHY, now, FSLogixStatus.MOUNTED, "S-3F-002"),
        Endpoint("EP005", "TC-2F-001", EndpointType.ZERO_CLIENT, "s.wright", "2nd Floor",
                 EndpointStatus.APP_DELIVERY_FAULT, now - timedelta(minutes=5),
                 FSLogixStatus.MOUNTED, "S-2F-001", "Bloomberg terminal not loading"),
        Endpoint("EP006", "TC-2F-002", EndpointType.THIN_CLIENT, "l.nguyen", "2nd Floor",
                 EndpointStatus.HEALTHY, now, FSLogixStatus.MOUNTED, "S-2F-002"),
        Endpoint("EP007", "TC-TF-003", EndpointType.ZERO_CLIENT, "d.morton", "Trading Floor",
                 EndpointStatus.PERFORMANCE_DEGRADED, now,
                 FSLogixStatus.MOUNTED, "S-TF-003", "High CPU on VDI host - session sluggish"),
        Endpoint("EP008", "TC-1F-001", EndpointType.THIN_CLIENT, "p.baker", "1st Floor",
                 EndpointStatus.OFFLINE, now - timedelta(hours=6),
                 None, None, "No heartbeat since 08:15"),
    ]


def classify_fault_priority(endpoint: Endpoint) -> Priority:
    """Assign ServiceNow priority based on endpoint status and location."""
    if endpoint.floor == "Trading Floor":
        if endpoint.status in (EndpointStatus.PROFILE_FAULT, EndpointStatus.APP_DELIVERY_FAULT):
            return Priority.P1
        if endpoint.status == EndpointStatus.DISCONNECTED:
            return Priority.P1
    if endpoint.status == EndpointStatus.PROFILE_FAULT:
        return Priority.P2
    if endpoint.status == EndpointStatus.DISCONNECTED:
        return Priority.P2
    if endpoint.status == EndpointStatus.APP_DELIVERY_FAULT:
        return Priority.P2
    if endpoint.status == EndpointStatus.PERFORMANCE_DEGRADED:
        return Priority.P3
    if endpoint.status == EndpointStatus.OFFLINE:
        return Priority.P3
    return Priority.P4


def generate_endpoint_incidents(endpoints: List[Endpoint]) -> List[Incident]:
    """Generate ServiceNow incidents for all faulty endpoints."""
    incidents = []
    counter = 1
    for ep in endpoints:
        if ep.is_healthy:
            continue
        priority = classify_fault_priority(ep)
        title = f"[{ep.endpoint_type.value}] {ep.status.value} — {ep.hostname} ({ep.user})"
        description = (
            f"Endpoint: {ep.hostname} | User: {ep.user} | Floor: {ep.floor}\n"
            f"Type: {ep.endpoint_type.value} | Status: {ep.status.value}\n"
            f"FSLogix: {ep.fslogix_status.value if ep.fslogix_status else 'N/A'}\n"
            f"Last seen: {ep.last_seen.strftime('%Y-%m-%d %H:%M')}\n"
            f"Notes: {ep.notes or 'None'}"
        )
        inc = Incident(
            incident_id=f"INC{1000 + counter:04d}",
            title=title,
            description=description,
            priority=priority,
            category="Desktop / VDI",
            affected_user=ep.user,
            affected_device=ep.hostname,
            created_at=datetime.now(),
        )
        if priority in (Priority.P1, Priority.P2):
            inc.sla_breach_time = datetime.now() + timedelta(hours=inc.sla_target_hours)
        incidents.append(inc)
        counter += 1
    return incidents


def run_health_check(endpoints: List[Endpoint]) -> Tuple[int, int, List[Incident]]:
    """Run full health check and return (healthy_count, fault_count, incidents)."""
    healthy = sum(1 for e in endpoints if e.is_healthy)
    faults = len(endpoints) - healthy
    incidents = generate_endpoint_incidents(endpoints)
    return healthy, faults, incidents


def print_health_report(endpoints: List[Endpoint]) -> None:
    healthy, faults, incidents = run_health_check(endpoints)
    print("=" * 60)
    print("INSIGHT INVESTMENT — VDI ENDPOINT HEALTH REPORT")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    print(f"Total endpoints: {len(endpoints)}")
    print(f"  Healthy: {healthy}")
    print(f"  Faults:  {faults}")
    print()
    if incidents:
        print(f"INCIDENTS GENERATED ({len(incidents)}):")
        for inc in sorted(incidents, key=lambda i: i.priority.value):
            print(f"  [{inc.priority.name}] {inc.incident_id}: {inc.title}")
        p1 = [i for i in incidents if i.priority == Priority.P1]
        if p1:
            print(f"\n  ⚠ {len(p1)} P1 incident(s) — immediate 2nd line response required")
    else:
        print("No incidents — all endpoints healthy.")
    print("=" * 60)


if __name__ == "__main__":
    endpoints = get_sample_endpoints()
    print_health_report(endpoints)
