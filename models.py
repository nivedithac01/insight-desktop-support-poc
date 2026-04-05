"""Shared data models for the Insight Investment Desktop Support Diagnostic Toolkit."""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Priority(Enum):
    P1 = "P1 - Critical"
    P2 = "P2 - High"
    P3 = "P3 - Medium"
    P4 = "P4 - Low"


class EndpointType(Enum):
    THIN_CLIENT = "Dell Thin Client"
    ZERO_CLIENT = "Dell Zero Client"
    VIRTUAL_DESKTOP = "VDI Session (Omnissa/VMware Horizon)"
    WORKSTATION = "Physical Workstation"


class EndpointStatus(Enum):
    HEALTHY = "Healthy"
    DISCONNECTED = "Disconnected"
    PROFILE_FAULT = "FSLogix Profile Fault"
    APP_DELIVERY_FAULT = "Application Delivery Fault"
    PERFORMANCE_DEGRADED = "Performance Degraded"
    OFFLINE = "Offline"


class PrinterStatus(Enum):
    ONLINE = "Online"
    OFFLINE = "Offline"
    QUEUE_STUCK = "Queue Stuck"
    DRIVER_ERROR = "Driver Error"
    PAPER_JAM = "Paper Jam"
    TONER_LOW = "Toner Low"


class VCRoomStatus(Enum):
    READY = "Ready"
    CODEC_OFFLINE = "Codec Offline"
    CAMERA_FAULT = "Camera Fault"
    MICROPHONE_FAULT = "Microphone Fault"
    DISPLAY_FAULT = "Display Fault"
    NETWORK_ISSUE = "Network Issue"


class FSLogixStatus(Enum):
    MOUNTED = "Mounted"
    NOT_MOUNTED = "Not Mounted"
    CORRUPTED = "Corrupted"
    SIZE_ANOMALY = "Size Anomaly"
    ORPHANED = "Orphaned"


@dataclass
class Endpoint:
    endpoint_id: str
    hostname: str
    endpoint_type: EndpointType
    user: str
    floor: str
    status: EndpointStatus
    last_seen: datetime
    fslogix_status: Optional[FSLogixStatus] = None
    session_id: Optional[str] = None
    notes: str = ""

    @property
    def is_healthy(self) -> bool:
        return self.status == EndpointStatus.HEALTHY

    @property
    def needs_2nd_line(self) -> bool:
        """Returns True if the fault is beyond 1st line scope."""
        return self.status in (
            EndpointStatus.PROFILE_FAULT,
            EndpointStatus.APP_DELIVERY_FAULT,
            EndpointStatus.DISCONNECTED,
        )


@dataclass
class PrinterDevice:
    device_id: str
    name: str
    location: str
    floor: str
    model: str
    ip_address: str
    status: PrinterStatus
    queue_depth: int = 0
    stuck_job_id: Optional[str] = None
    driver_version: str = ""
    notes: str = ""

    @property
    def requires_intervention(self) -> bool:
        return self.status not in (PrinterStatus.ONLINE, PrinterStatus.TONER_LOW)


@dataclass
class VCRoom:
    room_id: str
    name: str
    floor: str
    codec_model: str
    status: VCRoomStatus
    ip_address: str
    next_booking: Optional[datetime] = None
    fault_component: Optional[str] = None
    notes: str = ""

    @property
    def is_ready(self) -> bool:
        return self.status == VCRoomStatus.READY

    @property
    def priority_for_next_booking(self) -> Optional[Priority]:
        if not self.is_ready and self.next_booking:
            minutes_until = (self.next_booking - datetime.now()).total_seconds() / 60
            if minutes_until < 30:
                return Priority.P1
            elif minutes_until < 120:
                return Priority.P2
        return None


@dataclass
class FSLogixContainer:
    container_id: str
    user: str
    vhd_path: str
    size_gb: float
    status: FSLogixStatus
    last_mount: Optional[datetime] = None
    error_code: Optional[str] = None
    notes: str = ""

    @property
    def is_oversized(self) -> bool:
        return self.size_gb > 20.0  # Alert threshold

    @property
    def needs_remediation(self) -> bool:
        return self.status in (
            FSLogixStatus.CORRUPTED,
            FSLogixStatus.NOT_MOUNTED,
            FSLogixStatus.ORPHANED,
        )


@dataclass
class Incident:
    incident_id: str
    title: str
    description: str
    priority: Priority
    category: str
    affected_user: str
    affected_device: str
    created_at: datetime
    assigned_to: str = "2nd Line Desktop Support"
    status: str = "Open"
    resolution_notes: str = ""
    sla_breach_time: Optional[datetime] = None

    @property
    def sla_target_hours(self) -> int:
        return {
            Priority.P1: 2,
            Priority.P2: 4,
            Priority.P3: 8,
            Priority.P4: 24,
        }[self.priority]
