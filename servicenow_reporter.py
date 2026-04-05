"""
ServiceNow Incident Reporter
Formats and exports incident data from all diagnostic tools in ServiceNow-compatible
structure. Supports bulk incident creation with SLA priority classification aligned
to Insight Investment's ITSM workflows.
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any

from models import Incident, Priority


SLA_TARGET_HOURS = {
    Priority.P1: 2,
    Priority.P2: 4,
    Priority.P3: 8,
    Priority.P4: 24,
}

ASSIGNMENT_GROUPS = {
    "Desktop / VDI": "2nd Line Desktop Support",
    "FSLogix / Profile Management": "2nd Line Desktop Support",
    "Print Services": "2nd Line Desktop Support",
    "VC/AV Equipment": "2nd Line Desktop Support",
}


def format_for_servicenow(incident: Incident) -> Dict[str, Any]:
    """Format an Incident object as a ServiceNow-compatible record."""
    sla_hours = SLA_TARGET_HOURS[incident.priority]
    breach_time = incident.created_at + timedelta(hours=sla_hours)
    return {
        "number": incident.incident_id,
        "short_description": incident.title,
        "description": incident.description,
        "priority": incident.priority.name,
        "category": incident.category,
        "subcategory": "2nd Line Escalation",
        "assignment_group": ASSIGNMENT_GROUPS.get(incident.category, "2nd Line Desktop Support"),
        "assigned_to": incident.assigned_to,
        "caller_id": incident.affected_user,
        "cmdb_ci": incident.affected_device,
        "state": "Open",
        "opened_at": incident.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "sla_due": breach_time.strftime("%Y-%m-%d %H:%M:%S"),
        "resolution_notes": incident.resolution_notes or "",
    }


def export_incidents_to_servicenow(incidents: List[Incident]) -> List[Dict[str, Any]]:
    """Export all incidents as ServiceNow records."""
    return [format_for_servicenow(inc) for inc in incidents]


def generate_sla_summary(incidents: List[Incident]) -> Dict[str, Any]:
    """Generate an SLA compliance summary across all active incidents."""
    by_priority = {p: [] for p in Priority}
    for inc in incidents:
        by_priority[inc.priority].append(inc)

    now = datetime.now()
    at_risk = []
    for inc in incidents:
        sla_hours = SLA_TARGET_HOURS[inc.priority]
        breach_time = inc.created_at + timedelta(hours=sla_hours)
        remaining_minutes = (breach_time - now).total_seconds() / 60
        if remaining_minutes < 30:
            at_risk.append((inc, remaining_minutes))

    return {
        "total": len(incidents),
        "by_priority": {p.name: len(incs) for p, incs in by_priority.items()},
        "at_risk_of_breach": [(inc.incident_id, f"{max(0, mins):.0f} mins remaining")
                               for inc, mins in at_risk],
        "generated_at": now.strftime("%Y-%m-%d %H:%M"),
    }


def print_servicenow_export(incidents: List[Incident]) -> None:
    records = export_incidents_to_servicenow(incidents)
    summary = generate_sla_summary(incidents)
    print("=" * 60)
    print("INSIGHT INVESTMENT — SERVICENOW INCIDENT EXPORT")
    print(f"Generated: {summary['generated_at']}")
    print("=" * 60)
    print(f"Total incidents to create: {summary['total']}")
    print("By priority:")
    for p_name, count in summary["by_priority"].items():
        if count > 0:
            print(f"  {p_name}: {count}")
    if summary["at_risk_of_breach"]:
        print(f"\n⚠ At risk of SLA breach ({len(summary['at_risk_of_breach'])}):")
        for inc_id, time_left in summary["at_risk_of_breach"]:
            print(f"  {inc_id} — {time_left}")
    print()
    print("RECORDS (ServiceNow format):")
    for rec in records:
        print(f"  [{rec['priority']}] {rec['number']}: {rec['short_description']}")
        print(f"    Category: {rec['category']} | SLA due: {rec['sla_due']}")
    print("=" * 60)


if __name__ == "__main__":
    # Demo: combine incidents from all diagnostic modules
    from endpoint_monitor import get_sample_endpoints, generate_endpoint_incidents
    from fslogix_diagnostics import get_sample_containers, generate_fslogix_incidents
    from print_queue_monitor import get_sample_printers, generate_printer_incidents
    from vc_av_monitor import get_sample_vc_rooms, generate_vc_incidents

    all_incidents = (
        generate_endpoint_incidents(get_sample_endpoints()) +
        generate_fslogix_incidents(get_sample_containers()) +
        generate_printer_incidents(get_sample_printers()) +
        generate_vc_incidents(get_sample_vc_rooms())
    )
    print_servicenow_export(all_incidents)
