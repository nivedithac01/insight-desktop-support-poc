"""
VC/AV Room Status Dashboard
Monitors video conferencing and AV equipment across Insight Investment's meeting rooms
and trading floor. Produces pre-meeting readiness reports and fault tickets.
"""
from datetime import datetime, timedelta
from typing import List

from models import VCRoom, VCRoomStatus, Incident, Priority


def get_sample_vc_rooms() -> List[VCRoom]:
    now = datetime.now()
    next_hour = now.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return [
        VCRoom("VC001", "Boardroom A", "6th Floor", "Cisco Webex Room Kit Pro",
               VCRoomStatus.READY, "10.2.1.10", next_hour + timedelta(hours=2)),
        VCRoom("VC002", "Meeting Room 2B", "2nd Floor", "Poly Studio X50",
               VCRoomStatus.CODEC_OFFLINE, "10.2.2.10",
               next_hour,  # booking in ~1 hour
               fault_component="Poly Studio X50", notes="Codec unreachable — no ping"),
        VCRoom("VC003", "Trading Floor Conf Room", "Trading Floor", "Cisco Webex Room Bar",
               VCRoomStatus.CAMERA_FAULT, "10.2.0.10",
               next_hour - timedelta(minutes=45),  # booking in 15 minutes — critical
               fault_component="Camera", notes="Camera not detected by codec"),
        VCRoom("VC004", "Meeting Room 3C", "3rd Floor", "Logitech Rally Bar",
               VCRoomStatus.READY, "10.2.3.10"),
        VCRoom("VC005", "Quiet Room 1A", "1st Floor", "Poly Studio USB",
               VCRoomStatus.MICROPHONE_FAULT, "10.2.4.10",
               next_hour + timedelta(hours=1),
               fault_component="USB microphone array", notes="No audio input detected"),
        VCRoom("VC006", "Large Meeting Suite", "5th Floor", "Cisco Webex Room Kit Plus",
               VCRoomStatus.DISPLAY_FAULT, "10.2.5.10",
               next_hour + timedelta(minutes=30),
               fault_component="Main display", notes="HDMI handshake failure on screen 1"),
        VCRoom("VC007", "Director Boardroom", "7th Floor", "Cisco Webex Board Pro",
               VCRoomStatus.READY, "10.2.6.10"),
    ]


def get_remediation_steps(room: VCRoom) -> str:
    if room.status == VCRoomStatus.CODEC_OFFLINE:
        return (
            f"1. Ping {room.ip_address} — confirm network reachability\n"
            f"2. Check codec power status and display panel\n"
            f"3. Reboot codec via power cycle (hold power 10s)\n"
            "4. Verify codec re-registers on Webex Control Hub / Poly Lens\n"
            "5. If offline after reboot: check PoE switch port and VLAN\n"
            "6. Escalate to 3rd line networking if no network response"
        )
    if room.status == VCRoomStatus.CAMERA_FAULT:
        return (
            f"1. Check USB/HDMI cable between camera and codec\n"
            "2. Reseat camera connector — codec should re-detect\n"
            "3. Restart codec and verify camera appears in device list\n"
            "4. Test with alternate camera if available (hot-spare)\n"
            "5. If fault persists: log hardware replacement request\n"
            "6. Offer adjacent room as alternative for immediate booking"
        )
    if room.status == VCRoomStatus.MICROPHONE_FAULT:
        return (
            "1. Check USB/audio cable connection for microphone array\n"
            "2. Verify microphone is selected as default input device\n"
            "3. Test in codec audio settings — confirm input levels\n"
            "4. Try power cycle of audio peripheral\n"
            "5. Replace with spare USB mic if available"
        )
    if room.status == VCRoomStatus.DISPLAY_FAULT:
        return (
            f"1. Check HDMI cable between codec and {room.fault_component}\n"
            "2. Verify display is powered on and set to correct HDMI input\n"
            "3. Reseat HDMI cable on both codec and display ends\n"
            "4. Test with alternate cable\n"
            "5. If still failing: check codec display output settings\n"
            "6. Log display replacement if cable/settings fix unsuccessful"
        )
    if room.status == VCRoomStatus.NETWORK_ISSUE:
        return (
            f"1. Ping {room.ip_address} from management workstation\n"
            "2. Check switch port status and PoE output\n"
            "3. Verify VLAN assignment for AV devices\n"
            "4. Escalate to networking team with port/IP details"
        )
    return "No action required."


def generate_vc_incidents(rooms: List[VCRoom]) -> List[Incident]:
    incidents = []
    counter = 1
    for room in rooms:
        if room.is_ready:
            continue
        priority = room.priority_for_next_booking or Priority.P3
        title = f"[VC/AV] {room.status.value} — {room.name} ({room.room_id})"
        booking_info = (f"Next booking: {room.next_booking.strftime('%H:%M')}"
                        if room.next_booking else "No booking scheduled")
        description = (
            f"Room: {room.name} | Floor: {room.floor}\n"
            f"Codec: {room.codec_model} | IP: {room.ip_address}\n"
            f"Fault: {room.status.value} | Component: {room.fault_component or 'N/A'}\n"
            f"{booking_info}\n"
            f"Notes: {room.notes or 'None'}\n\n"
            f"Fix Steps:\n{get_remediation_steps(room)}"
        )
        incidents.append(Incident(
            incident_id=f"INC4{counter:03d}",
            title=title,
            description=description,
            priority=priority,
            category="VC/AV Equipment",
            affected_user="Multiple",
            affected_device=room.codec_model,
            created_at=datetime.now(),
        ))
        counter += 1
    return incidents


def print_vc_report(rooms: List[VCRoom]) -> None:
    ready = sum(1 for r in rooms if r.is_ready)
    faults = len(rooms) - ready
    incidents = generate_vc_incidents(rooms)
    p1_rooms = [i for i in incidents if i.priority == Priority.P1]
    print("=" * 60)
    print("INSIGHT INVESTMENT — VC/AV ROOM STATUS DASHBOARD")
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 60)
    print(f"Total VC/AV rooms: {len(rooms)}")
    print(f"  Ready:    {ready}")
    print(f"  Faulted:  {faults}")
    print()
    if incidents:
        print(f"ACTIVE VC/AV INCIDENTS ({len(incidents)}):")
        for inc in incidents:
            print(f"  [{inc.priority.name}] {inc.incident_id}: {inc.title}")
        if p1_rooms:
            print(f"\n  🔴 {len(p1_rooms)} P1 fault(s) — booking imminent, immediate action required")
    else:
        print("All VC/AV rooms ready.")
    print("=" * 60)


if __name__ == "__main__":
    rooms = get_sample_vc_rooms()
    print_vc_report(rooms)
