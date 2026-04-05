# Insight Investment Desktop Support Diagnostic Toolkit

A Python toolkit demonstrating 2nd line desktop support capabilities in a financial services VDI environment — designed for Insight Investment's 100% virtualised desktop platform.

## Overview

This project simulates the diagnostic and monitoring workflows a 2nd Line Desktop Support Analyst would perform daily at Insight Investment: endpoint health checks on Windows 11/thin client fleets, FSLogix profile diagnostics, print queue fault detection, VC/AV room status monitoring, and ServiceNow incident reporting automation.

## Features

### 1. VDI Endpoint Health Monitor (`endpoint_monitor.py`)
- Simulates health checks for Windows 11 virtual desktop sessions (Omnissa/VMware Horizon)
- Detects FSLogix profile mount failures, session disconnections, and application delivery faults
- Generates prioritised incident queue for 2nd line investigation

### 2. FSLogix Profile Diagnostics (`fslogix_diagnostics.py`)
- Analyses FSLogix profile container status across the thin client fleet
- Identifies profile corruption, container size anomalies, and orphaned containers
- Produces remediation recommendations aligned with Insight's profile management setup

### 3. Print Queue Fault Detector (`print_queue_monitor.py`)
- Monitors print queue status for multifunction devices across trading floor and office floors
- Detects stuck jobs, driver conflicts, and queue backlogs
- Generates automated fault tickets with affected printer details and recommended fix steps

### 4. VC/AV Room Status Dashboard (`vc_av_monitor.py`)
- Checks video conferencing and AV equipment status for meeting rooms and trading floor
- Flags offline devices, codec failures, and microphone/camera faults
- Produces pre-meeting readiness reports for early morning VC checks

### 5. ServiceNow Incident Reporter (`servicenow_reporter.py`)
- Formats and exports incident data in ServiceNow-compatible structure
- Supports bulk incident creation from endpoint, FSLogix, print, and VC/AV diagnostic outputs
- Includes SLA priority classification (P1-P4) aligned with Insight's ITSM workflows

## Architecture

```
insight-desktop-support-poc/
├── endpoint_monitor.py        # VDI session and thin client health
├── fslogix_diagnostics.py     # Profile container analysis
├── print_queue_monitor.py     # Printer fault detection
├── vc_av_monitor.py           # VC/AV room readiness
├── servicenow_reporter.py     # Incident formatting and export
├── models.py                  # Shared data models
├── tests/
│   ├── test_endpoint_monitor.py
│   ├── test_fslogix_diagnostics.py
│   ├── test_print_queue_monitor.py
│   ├── test_vc_av_monitor.py
│   └── test_servicenow_reporter.py
├── requirements.txt
└── README.md
```

## Tech Stack

- **Python 3.11+** — core language
- **dataclasses** — typed data models for endpoints, incidents, devices
- **pytest** — test suite with 40+ tests
- **datetime / enum** — SLA time calculations and status classification

## Setup

```bash
pip install -r requirements.txt
python endpoint_monitor.py
python -m pytest tests/ -v
```

## Relevance to Insight Investment

| JD Requirement | Toolkit Component |
|---|---|
| Windows 11 / VDI endpoint support | `endpoint_monitor.py` — session health, disconnect detection |
| FSLogix profile management | `fslogix_diagnostics.py` — container health, corruption detection |
| Printer management and troubleshooting | `print_queue_monitor.py` — queue faults, driver conflicts |
| VC/AV equipment support | `vc_av_monitor.py` — room readiness, device fault detection |
| ServiceNow ITSM logging | `servicenow_reporter.py` — SLA-classified incident export |
| Dell thin/zero client fleet | Modelled as endpoint types in `models.py` |

## Author

Niveditha Cherukuri — [GitHub](https://github.com/nivedithac01) | [LinkedIn](https://www.linkedin.com/in/niveditha-cherukuri-8440033b5)
