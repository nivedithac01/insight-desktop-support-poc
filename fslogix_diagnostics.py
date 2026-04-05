"""
FSLogix Profile Diagnostics
Analyses FSLogix profile container health across Insight Investment's VDI fleet.
Identifies corruption, mount failures, orphaned containers, and oversized profiles.
"""
from datetime import datetime, timedelta
from typing import List, Dict

from models import FSLogixContainer, FSLogixStatus, Incident, Priority


def get_sample_containers() -> List[FSLogixContainer]:
    now = datetime.now()
    return [
        FSLogixContainer("C001", "j.harrison", r"\\fs01\profiles\j.harrison.vhd",
                         4.2, FSLogixStatus.MOUNTED, now - timedelta(hours=8)),
        FSLogixContainer("C002", "m.chen", r"\\fs01\profiles\m.chen.vhd",
                         3.8, FSLogixStatus.NOT_MOUNTED, now - timedelta(days=1),
                         "0x80070002", "Profile failed to mount at logon — VHD lock not released"),
        FSLogixContainer("C003", "a.patel", r"\\fs01\profiles\a.patel.vhd",
                         35.7, FSLogixStatus.SIZE_ANOMALY, now - timedelta(hours=3),
                         notes="Container grown to 35.7 GB (threshold: 20 GB) — potential data accumulation"),
        FSLogixContainer("C004", "r.okonkwo", r"\\fs01\profiles\r.okonkwo.vhd",
                         5.1, FSLogixStatus.MOUNTED, now - timedelta(hours=7)),
        FSLogixContainer("C005", "s.wright", r"\\fs01\profiles\s.wright.vhd",
                         0.9, FSLogixStatus.MOUNTED, now),
        FSLogixContainer("C006", "former.employee", r"\\fs01\profiles\former.employee.vhd",
                         2.3, FSLogixStatus.ORPHANED, now - timedelta(days=90),
                         notes="No active AD account — container not accessed in 90 days"),
        FSLogixContainer("C007", "l.nguyen", r"\\fs01\profiles\l.nguyen.vhd",
                         6.8, FSLogixStatus.MOUNTED, now - timedelta(hours=6)),
        FSLogixContainer("C008", "d.morton", r"\\fs01\profiles\d.morton.vhd",
                         7.2, FSLogixStatus.CORRUPTED, now - timedelta(hours=2),
                         "0x80041002", "VHD metadata corruption detected — container requires rebuild"),
    ]


def analyse_containers(containers: List[FSLogixContainer]) -> Dict:
    """Return a summary of container health."""
    total = len(containers)
    mounted = sum(1 for c in containers if c.status == FSLogixStatus.MOUNTED)
    not_mounted = sum(1 for c in containers if c.status == FSLogixStatus.NOT_MOUNTED)
    corrupted = sum(1 for c in containers if c.status == FSLogixStatus.CORRUPTED)
    orphaned = sum(1 for c in containers if c.status == FSLogixStatus.ORPHANED)
    oversized = sum(1 for c in containers if c.is_oversized)
    needing_remediation = [c for c in containers if c.needs_remediation]
    return {
        "total": total,
        "mounted": mounted,
        "not_mounted": not_mounted,
        "corrupted": corrupted,
        "orphaned": orphaned,
        "oversized": oversized,
        "needs_remediation": needing_remediation,
    }


def generate_remediation_plan(container: FSLogixContainer) -> str:
    """Generate a step-by-step remediation recommendation."""
    if container.status == FSLogixStatus.NOT_MOUNTED:
        return (
            f"1. Verify VHD file exists at {container.vhd_path}\n"
            "2. Check for stale VHD lock files (.lock) in profile share\n"
            "3. Confirm FSLogix service running on VDI host: Get-Service frxsvc\n"
            "4. Review FSLogix event log: Event ID 25 / 27 for mount errors\n"
            f"5. Error code {container.error_code}: Release lock, remount manually\n"
            "6. If unresolved: rebuild container from temp profile"
        )
    if container.status == FSLogixStatus.CORRUPTED:
        return (
            f"1. Stop user session immediately — data at risk\n"
            "2. Back up current VHD: copy to \\\\fs01\\profiles\\backup\\\n"
            "3. Run VHD integrity check: chkdsk on mounted container\n"
            f"4. Error code {container.error_code}: Metadata rebuild required\n"
            "5. If metadata repair fails: restore from last known good backup\n"
            "6. Rebuild profile container and migrate user data\n"
            "7. Escalate to 3rd line if VHD rebuild fails"
        )
    if container.status == FSLogixStatus.ORPHANED:
        return (
            f"1. Verify AD account status for '{container.user}'\n"
            "2. Confirm no active sessions referencing this container\n"
            "3. Move to quarantine share: \\\\fs01\\profiles\\quarantine\\\n"
            "4. Retain for 30 days before deletion per data retention policy\n"
            "5. Log removal in ITSM as change request"
        )
    return "No remediation required."


def generate_fslogix_incidents(containers: List[FSLogixContainer]) -> List[Incident]:
    incidents = []
    counter = 1
    for c in containers:
        if not c.needs_remediation:
            continue
        if c.status == FSLogixStatus.CORRUPTED:
            priority = Priority.P1
        elif c.status == FSLogixStatus.NOT_MOUNTED:
            priority = Priority.P2
        else:
            priority = Priority.P3

        title = f"[FSLogix] {c.status.value} — {c.user} ({c.container_id})"
        description = (
            f"User: {c.user}\nVHD: {c.vhd_path}\n"
            f"Size: {c.size_gb:.1f} GB | Status: {c.status.value}\n"
            f"Error: {c.error_code or 'None'} | Notes: {c.notes or 'None'}\n\n"
            f"Remediation Plan:\n{generate_remediation_plan(c)}"
        )
        incidents.append(Incident(
            incident_id=f"INC2{counter:03d}",
            title=title,
            description=description,
            priority=priority,
            category="FSLogix / Profile Management",
            affected_user=c.user,
            affected_device=c.vhd_path,
            created_at=datetime.now(),
        ))
        counter += 1
    return incidents


def print_fslogix_report(containers: List[FSLogixContainer]) -> None:
    summary = analyse_containers(containers)
    incidents = generate_fslogix_incidents(containers)
    print("=" * 60)
    print("INSIGHT INVESTMENT — FSLOGIX PROFILE DIAGNOSTICS")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    print(f"Total containers: {summary['total']}")
    print(f"  Mounted (healthy): {summary['mounted']}")
    print(f"  Not mounted:       {summary['not_mounted']}")
    print(f"  Corrupted:         {summary['corrupted']}")
    print(f"  Orphaned:          {summary['orphaned']}")
    print(f"  Oversized (>20GB): {summary['oversized']}")
    print()
    if incidents:
        print(f"REMEDIATION REQUIRED ({len(incidents)}):")
        for inc in incidents:
            print(f"  [{inc.priority.name}] {inc.incident_id}: {inc.title}")
    else:
        print("All containers healthy — no remediation required.")
    print("=" * 60)


if __name__ == "__main__":
    containers = get_sample_containers()
    print_fslogix_report(containers)
