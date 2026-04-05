"""Tests for VC/AV room status dashboard."""
import pytest
from datetime import datetime, timedelta

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import VCRoom, VCRoomStatus, Priority
from vc_av_monitor import (
    get_sample_vc_rooms,
    get_remediation_steps,
    generate_vc_incidents,
)


def make_room(status=VCRoomStatus.READY, floor="3rd Floor", next_booking=None, fault=None):
    return VCRoom("VC-TEST", "Test Room", floor, "Cisco Webex", status,
                  "10.99.0.1", next_booking, fault)


class TestVCRoomModel:
    def test_ready_room_is_ready(self):
        room = make_room(VCRoomStatus.READY)
        assert room.is_ready is True

    def test_codec_offline_is_not_ready(self):
        room = make_room(VCRoomStatus.CODEC_OFFLINE)
        assert room.is_ready is False

    def test_camera_fault_is_not_ready(self):
        room = make_room(VCRoomStatus.CAMERA_FAULT)
        assert room.is_ready is False

    def test_no_upcoming_booking_no_priority(self):
        room = make_room(VCRoomStatus.CODEC_OFFLINE, next_booking=None)
        assert room.priority_for_next_booking is None

    def test_booking_in_15min_is_p1(self):
        soon = datetime.now() + timedelta(minutes=15)
        room = make_room(VCRoomStatus.CAMERA_FAULT, next_booking=soon)
        assert room.priority_for_next_booking == Priority.P1

    def test_booking_in_60min_is_p2(self):
        later = datetime.now() + timedelta(minutes=60)
        room = make_room(VCRoomStatus.MICROPHONE_FAULT, next_booking=later)
        assert room.priority_for_next_booking == Priority.P2

    def test_booking_in_3hrs_no_priority_escalation(self):
        far = datetime.now() + timedelta(hours=3)
        room = make_room(VCRoomStatus.DISPLAY_FAULT, next_booking=far)
        # No urgency — booking is far away
        assert room.priority_for_next_booking is None

    def test_ready_room_no_priority_for_booking(self):
        soon = datetime.now() + timedelta(minutes=10)
        room = make_room(VCRoomStatus.READY, next_booking=soon)
        assert room.priority_for_next_booking is None  # is_ready check fails first


class TestRemediationSteps:
    def test_codec_offline_mentions_ping(self):
        room = make_room(VCRoomStatus.CODEC_OFFLINE)
        steps = get_remediation_steps(room)
        assert "Ping" in steps or "ping" in steps

    def test_camera_fault_mentions_usb(self):
        room = make_room(VCRoomStatus.CAMERA_FAULT)
        steps = get_remediation_steps(room)
        assert "USB" in steps or "cable" in steps.lower()

    def test_microphone_fault_mentions_audio(self):
        room = make_room(VCRoomStatus.MICROPHONE_FAULT)
        steps = get_remediation_steps(room)
        assert "audio" in steps.lower() or "microphone" in steps.lower()

    def test_display_fault_mentions_hdmi(self):
        room = make_room(VCRoomStatus.DISPLAY_FAULT)
        steps = get_remediation_steps(room)
        assert "HDMI" in steps

    def test_ready_room_no_action(self):
        room = make_room(VCRoomStatus.READY)
        steps = get_remediation_steps(room)
        assert "No action" in steps


class TestVCIncidentGeneration:
    def test_ready_room_no_incident(self):
        room = make_room(VCRoomStatus.READY)
        incidents = generate_vc_incidents([room])
        assert len(incidents) == 0

    def test_faulty_room_generates_incident(self):
        room = make_room(VCRoomStatus.CODEC_OFFLINE)
        incidents = generate_vc_incidents([room])
        assert len(incidents) == 1

    def test_incident_category_is_vc_av(self):
        room = make_room(VCRoomStatus.CAMERA_FAULT)
        incidents = generate_vc_incidents([room])
        assert "VC/AV" in incidents[0].category

    def test_imminent_booking_escalates_to_p1(self):
        soon = datetime.now() + timedelta(minutes=10)
        room = make_room(VCRoomStatus.CAMERA_FAULT, next_booking=soon)
        incidents = generate_vc_incidents([room])
        assert incidents[0].priority == Priority.P1

    def test_no_booking_defaults_to_p3(self):
        room = make_room(VCRoomStatus.MICROPHONE_FAULT)
        incidents = generate_vc_incidents([room])
        assert incidents[0].priority == Priority.P3

    def test_sample_rooms_have_faults(self):
        rooms = get_sample_vc_rooms()
        incidents = generate_vc_incidents(rooms)
        assert len(incidents) > 0
