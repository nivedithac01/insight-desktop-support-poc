"""Tests for print queue fault detector."""
import pytest

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import PrinterDevice, PrinterStatus, Priority
from print_queue_monitor import (
    get_sample_printers,
    classify_printer_priority,
    get_fix_steps,
    generate_printer_incidents,
)


def make_printer(status=PrinterStatus.ONLINE, floor="3rd Floor", queue_depth=0,
                 name="TEST-MFD", location="3rd Floor - Test"):
    return PrinterDevice("PR-TEST", name, location, floor, "HP Test", "10.0.0.1",
                         status, queue_depth)


class TestPrinterModel:
    def test_online_does_not_require_intervention(self):
        p = make_printer(PrinterStatus.ONLINE)
        assert p.requires_intervention is False

    def test_toner_low_does_not_require_intervention(self):
        p = make_printer(PrinterStatus.TONER_LOW)
        assert p.requires_intervention is False

    def test_queue_stuck_requires_intervention(self):
        p = make_printer(PrinterStatus.QUEUE_STUCK)
        assert p.requires_intervention is True

    def test_driver_error_requires_intervention(self):
        p = make_printer(PrinterStatus.DRIVER_ERROR)
        assert p.requires_intervention is True

    def test_paper_jam_requires_intervention(self):
        p = make_printer(PrinterStatus.PAPER_JAM)
        assert p.requires_intervention is True

    def test_offline_requires_intervention(self):
        p = make_printer(PrinterStatus.OFFLINE)
        assert p.requires_intervention is True


class TestPrinterPriority:
    def test_trading_floor_stuck_queue_is_p1(self):
        p = make_printer(PrinterStatus.QUEUE_STUCK, "Trading Floor")
        assert classify_printer_priority(p) == Priority.P1

    def test_trading_floor_offline_is_p1(self):
        p = make_printer(PrinterStatus.OFFLINE, "Trading Floor")
        assert classify_printer_priority(p) == Priority.P1

    def test_large_queue_stuck_is_p2(self):
        p = make_printer(PrinterStatus.QUEUE_STUCK, "3rd Floor", queue_depth=15)
        assert classify_printer_priority(p) == Priority.P2

    def test_driver_error_is_p2(self):
        p = make_printer(PrinterStatus.DRIVER_ERROR)
        assert classify_printer_priority(p) == Priority.P2

    def test_offline_non_trading_is_p2(self):
        p = make_printer(PrinterStatus.OFFLINE)
        assert classify_printer_priority(p) == Priority.P2

    def test_paper_jam_is_p3(self):
        p = make_printer(PrinterStatus.PAPER_JAM)
        assert classify_printer_priority(p) == Priority.P3


class TestFixSteps:
    def test_queue_stuck_mentions_spooler(self):
        p = make_printer(PrinterStatus.QUEUE_STUCK)
        steps = get_fix_steps(p)
        assert "Spooler" in steps or "spooler" in steps

    def test_driver_error_mentions_ivanti(self):
        p = make_printer(PrinterStatus.DRIVER_ERROR)
        steps = get_fix_steps(p)
        assert "Ivanti" in steps or "driver" in steps.lower()

    def test_paper_jam_mentions_tray(self):
        p = make_printer(PrinterStatus.PAPER_JAM)
        steps = get_fix_steps(p)
        assert "Tray" in steps or "tray" in steps

    def test_offline_mentions_ping(self):
        p = make_printer(PrinterStatus.OFFLINE)
        steps = get_fix_steps(p)
        assert "Ping" in steps or "ping" in steps


class TestPrinterIncidents:
    def test_online_printer_generates_no_incident(self):
        p = make_printer(PrinterStatus.ONLINE)
        incidents = generate_printer_incidents([p])
        assert len(incidents) == 0

    def test_toner_low_generates_no_incident(self):
        p = make_printer(PrinterStatus.TONER_LOW)
        incidents = generate_printer_incidents([p])
        assert len(incidents) == 0

    def test_faulty_printer_generates_incident(self):
        p = make_printer(PrinterStatus.QUEUE_STUCK)
        incidents = generate_printer_incidents([p])
        assert len(incidents) == 1

    def test_incident_category_is_print_services(self):
        p = make_printer(PrinterStatus.DRIVER_ERROR)
        incidents = generate_printer_incidents([p])
        assert incidents[0].category == "Print Services"

    def test_sample_printers_have_incidents(self):
        printers = get_sample_printers()
        incidents = generate_printer_incidents(printers)
        assert len(incidents) > 0
