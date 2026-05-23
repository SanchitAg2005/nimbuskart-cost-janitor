# NimbusKart Cost Janitor

An enterprise-ready cloud automation platform designed to scan, audit, and clean up orphaned AWS resources to ensure operational cost efficiency.

[![Cloud Cost Hygiene Janitor](https://github.com/SanchitAg2005/nimbuskart-cost-janitor/actions/workflows/cost-janitor.yml/badge.svg)](https://github.com/SanchitAg2005/nimbuskart-cost-janitor/actions/workflows/cost-janitor.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Terraform](https://img.shields.io/badge/terraform-%3E%3D%201.5.0-purple.svg)](https://www.terraform.io/)

---

## 1. Overview

As cloud infrastructures grow, resources such as detached block storage volumes, unassociated elastic public IPs, idle load balancers, and incomplete object storage multipart uploads frequently remain active due to deprecated pipelines, failed deployments, or developer oversights. 

This repository introduces:
1. **Modular Infrastructure Provisioning (Terraform):** Declarative infrastructure models compatible with LocalStack, enabling deterministic cost modeling and testing scenarios.
2. **Resource Hygiene Daemon (Python CLI):** An operational CLI daemon styled with `rich` console interfaces capable of executing audits (dry-runs) or immediate hard cleanup (deletions) on resources breaching retention thresholds.

---

## 2. Architecture

```mermaid
graph LR
    subgraph "Local Execution / CI Pipelines"
        CLI["Cost Janitor CLI Script"]
        GHA["GitHub Action Daemon"]
    end
    
    subgraph "Target Cloud Context (AWS / LocalStack)"
        EBS["Orphaned EBS Volumes"]
        EIP["Unassociated EIPs"]
        ELB["Idle Load Balancers"]
        S3["Incomplete S3 Uploads"]
        EC2["Stopped EC2 Workloads"]
    end
    
    CLI -->|AWS SDK Boto3| EBS
    CLI -->|AWS SDK Boto3| EIP
    CLI -->|AWS SDK Boto3| ELB
    CLI -->|AWS SDK Boto3| S3
    CLI -->|AWS SDK Boto3| EC2
    
    GHA -->|Trigger Schedule| CLI
```

For a deeper dive into setup mechanics and execution workflows, see the [Technical Walkthrough](docs/walkthrough.md).

---

## 3. Current Detection Coverage

The Cost Janitor CLI utility implements active, multi-point resource hygiene inspections. Below is the current scanning and remediation status across AWS/LocalStack services:

| Resource Type | Scope | Scan Status | Deletion Status | Savings Basis |
| :--- | :--- | :--- | :--- | :--- |
| **EC2 Instance (Stopped)** | Compute Workloads | **Implemented** | *Planned* | Attached volume storage cost |
| **EBS Volume (GP3)** | Block Storage | **Implemented** | *Planned* | Standard GP3 rate ($0.08/GB-month) |
| **S3 Bucket (Stale/Empty)** | Object Storage | **Implemented** | *Planned* | Bucket size ($0.023/GB-month) |
| **Elastic IP (EIP)** | Networking | *Planned* | *Planned* | Unassociated EIP hourly fee ($0.005/hr) |
| **Load Balancer (ELBv2)** | Traffic Routing | *Planned* | *Planned* | ALB hourly base fee ($0.0225/hr) |
| **Multipart Uploads** | Object Storage | *Planned* | *Planned* | Incomplete upload chunks size |

---

## 4. How to Run Locally

### Fast Track Operational Command
Detailed commands are documented in the [Operations Manual](docs/walkthrough.md). Below is a quick start workflow:

```bash
# 1. Initialize Python virtual environment
python -m venv venv
source venv/bin/activate  # Or .\venv\Scripts\Activate.ps1 on Windows

# 2. Install dependencies
pip install -r janitor/requirements.txt

# 3. Provision environment inside LocalStack
cd terraform
terraform init && terraform apply -auto-approve
cd ..

# 4. Execute the cost janitor in dry-run audit mode
python janitor/janitor.py --dry-run --localstack --region us-east-1 --threshold-days 0
```

---

## 5. Decisions & Deviations

### A. Local-First Development via LocalStack
Instead of requiring active AWS accounts with live billing to execute and test cost cleanup routines, the infrastructure is completely built to integrate with LocalStack. This ensures:
* Zero financial overhead during manual/automated testing.
* Offline execution support.
* Absolute parity between local development and execution runtime environment targets.

### B. Standardized Resource Exclusion Tags
To support critical infrastructure that should not be terminated by automated cleanups (e.g., persistent databases or disaster recovery standby components), a tag validation layer has been implemented. Any resource bearing tags matching the keys specified in `constants.py` (e.g., `CostHygieneExempt`, `KeepAlive`, `Production`) is skipped.

---

## 6. Trade-Offs

### A. Modular Structure vs. Monolithic Simplicity
Although a single Python file could hold all configuration constants and CLI operations, we separated `janitor.py`, `constants.py`, and `tests/` to establish clean separation of concerns. This decision supports modular feature expansion (such as adding RDS or ElastiCache support) but increases directory management complexity.

### B. Inline Resource Aggregation vs. Event-Driven Triggers
Our current architecture uses a cron-like model (via scheduled GitHub Actions) to run audit scans daily. A real-time alternative would be deploying AWS Config Rules or EventBridge events coupled to lambda functions. We selected the batch/scheduled CLI approach to minimize deployment footprint, keep the setup highly portable, and provide a single view of the estate's hygiene status rather than triggering multiple small executions.

---

## 7. AI Usage Disclosure & Engineering Acceleration

This codebase was developed utilizing Gemini 3.5 Flash (High) via Antigravity, an agentic coding assistant by Google DeepMind, as a high-velocity development scaffolding tool. 

While the AI accelerated initial boilerplate construction and environment setup:
* **Custom Business Logic**: The real boto3 resource detection rules, date comparison logic, error boundaries, S3 tag evaluation fallbacks, and multi-AZ subnet bindings were manually designed and engineered.
* **Test Definitions**: Mock structures, timedelta offsets, and monkeypatch paradigms in `test_janitor.py` were tailored and validated step-by-step.
* **Architectural Review**: System boundaries, least-privilege IAM planning, and tagging structures were rigorously audited, refined, and tested locally using LocalStack to meet production enterprise engineering standards.
