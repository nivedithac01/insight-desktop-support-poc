"""
Print Queue Fault Detector
Monitors printer infrastructure across Insight Investment's London office floors.
Detects stuck queues, driver conflicts, paper jams, and offline devices.
"""
from datetime import datetime, timedelta
from typing import List

from models import PrinterDevice, PrinterStatus, Incident, Priority


def get_sample_printers() -> List[PrinterDevice]:
    return [
        PrinterDevice("PR001", "TF-MFD-001", "Trading Floor - North", "Trading Floor",
                      "Ricoh MP C3004", "10.1.1.10", PrinterStatus.ONLINE, 0),
        PrinterDevice("PR002", "TF-MFD-002", "Trading Floor - South", "Trading Floor",
                      "Ricoh MP C3004", "10.1.1.11", PrinterStatus.QUEUE_STUCK, 14,
                      stuck_job_id="JOB-4421", notes="14 jobs stuck behind failed PDF job JOB-4421"),
        PrinterDevice("PR003", "3F-MFD-001", "3rd Floor - East", "3rd Floor",
                      "HP LaserJet M528", "10.1.2.10", PrinterStatus.DRIVER_ERROR, 0,
                      driver_version="3.1.4.22042", notes="PCL6 driver mismatch after Ivanti patch"),
        PrinterDevice("PR004", "3F-MFD-002", "3rd Floor - West", "3rd Floor",
                      "HP LaserJet M528", "10.1.2.11", PrinterStatus.ONLINE, 2),
        PrinterDevice("PR005", "2F-MFD-001", "2nd Floor - Main", "2nd Floor",
                      "Xerox AltaLink C8145", "10.1.3.10", PrinterStatus.PAPER_JAM, 7,
                      notes="Paper jam in Tray 2 — 7 jobs queued"),
        PrinterDevice("PR006", "2F-MFD-002", "2nd Floor - Quiet Zone", "2nd Floor",
                      "Xerox AltaLink C8145", "10.1.3.11", PrinterStatus.TONER_LOW, 0,
                      notes="Cyan toner at 8% — order required"),
        PrinterDevice("PR007", "1F-MFD-001", "1st Floor - Reception", "1st Floor",
                      "Canon imageRUNNER", "10.1.4.10", PrinterStatus.OFFLINE, 3,
                      notes="No ping response since 07:30 — network or power issue"),
    ]


def classify_printer_priority(printer: PrinterDevice) -> Priority:
    if printer.floor == "Trading Floor" and printer.requires_intervention:
        return Priority.P1
    if printer.status == PrinterStatus.QUEUE_STUCK and printer.queue_depth > 10:
        return Priority.P2
    if printer.status in (PrinterStatus.DRIVER_ERROR, PrinterStatus.OFFLINE):
        return Priority.P2
    if printer.status == PrinterStatus.PAPER_JAM:
        return Priority.P3
    return Priority.P4


def get_fix_steps(printer: PrinterDevice) -> str:
    if printer.status == PrinterStatus.QUEUE_STUCK:
        return (
            f"1. Open Print Management on print server\n"
            f"2. Locate queue for {printer.name}\n"
            f"3. Cancel stuck job: {printer.stuck_job_id or 'identify oldest failed job'}\n"
            "4. Restart Print Spooler: Restart-Service Spooler\n"
            "5. Verify queue clears — resubmit test page\n"
            "6. If recurrence: check for corrupted spool files in %WINDIR%\\System32\\spool\\PRINTERS"
        )
    if printer.status == PrinterStatus.DRIVER_ERROR:
        return (
            f"1. Identify affected driver version: {printer.driver_version}\n"
            "2. Check Ivanti patch history for recent driver deployment\n"
            "3. Roll back driver via Device Manager or Ivanti Software Centre\n"
            "4. Redeploy correct driver version from validated package\n"
            "5. Test print from affected workstations\n"
            "6. Log driver version conflict in Ivanti for future exclusion"
        )
    if printer.status == PrinterStatus.PAPER_JAM:
        return (
            "1. Check front panel display for jam location (Tray 2 indicated)\n"
            "2. Open indicated access door and remove jammed media\n"
            "3. Check all paper trays for overloading\n"
            "4. Test print to confirm clear\n"
            "5. Clear queued jobs if needed (user to resubmit)"
        )
    if printer.status == PrinterStatus.OFFLINE:
        return (
            f"1. Ping {printer.ip_address} — check network connectivity\n"
            "2. Check power status — confirm device is switched on\n"
            "3. Check switch port for physical link\n"
            "4. Restart printer and verify it re-registers on network\n"
            "5. Escalate to networking if IP not responding after reboot"
        )
    return "Monitor — no immediate action required."


def generate_printer_incidents(printers: List[PrinterDevice]) -> List[Incident]:
    incidents = []
    counter = 1
    for p in printers:
        if not p.requires_intervention:
            continue
        priority = classify_printer_priority(p)
        title = f"[Print] {p.status.value} — {p.name} ({p.location})"
        description = (
            f"Device: {p.name} | Location: {p.location}\n"
            f"Model: {p.model} | IP: {p.ip_address}\n"
            f"Status: {p.status.value} | Queue depth: {p.queue_depth}\n"
            f"Notes: {p.notes or 'None'}\n\n"
            f"Fix Steps:\n{get_fix_steps(p)}"
        )
        incidents.append(Incident(
            incident_id=f"INC3{counter:03d}",
            title=title,
            description=description,
            priority=priority,
            category="Print Services",
            affected_user="Multiple",
            affected_device=p.name,
            created_at=datetime.now(),
        ))
        counter += 1
    return incidents


def print_queue_report(printers: List[PrinterDevice]) -> None:
    online = sum(1 for p in printers if p.status == PrinterStatus.ONLINE)
    faults = sum(1 for p in printers if p.requires_intervention)
    incidents = generate_printer_incidents(printers)
    print("=" * 60)
    print("INSIGHT INVESTMENT — PRINT QUEUE STATUS REPORT")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    print(f"Total printers: {len(printers)}")
    print(f"  Online:       {online}")
    print(f"  Require action: {faults}")
    print()
    if incidents:
        print(f"ACTIVE PRINTER INCIDENTS ({len(incidents)}):")
        for inc in incidents:
            print(f"  [{inc.priority.name}] {inc.incident_id}: {inc.title}")
    else:
        print("All printers operational.")
    print("=" * 60)


if __name__ == "__main__":
    printers = get_sample_printers()
    print_queue_report(printers)
