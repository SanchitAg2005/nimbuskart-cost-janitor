# NimbusKart Cost Janitor

An enterprise-ready cloud automation platform designed to scan, audit, and clean up orphaned AWS resources to ensure operational cost efficiency.

[![Cloud Cost Hygiene Janitor](https://github.com/SanchitAg2005/little-lemon-restaurant/actions/workflows/cost-janitor.yml/badge.svg)](https://github.com/SanchitAg2005/little-lemon-restaurant/actions/workflows/cost-janitor.yml)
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
    end
    
    CLI -->|AWS SDK Boto3| EBS
    CLI -->|AWS SDK Boto3| EIP
    CLI -->|AWS SDK Boto3| ELB
    CLI -->|AWS SDK Boto3| S3
    
    GHA -->|Trigger Schedule| CLI
```

For a deeper dive into setup mechanics and execution workflows, see the [Technical Walkthrough](file:///docs/walkthrough.md).

---

## 3. How to Run Locally

### Fast Track Operational Command
Detailed commands are documented in the [Operations Manual](file:///docs/walkthrough.md). Below is a quick start workflow:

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
python janitor/janitor.py --dry-run --localstack --region us-east-1
```

---

## 4. Decisions & Deviations

### A. Local-First Development via LocalStack
Instead of requiring active AWS accounts with live billing to execute and test cost cleanup routines, the infrastructure is completely built to integrate with LocalStack. This ensures:
* Zero financial overhead during manual/automated testing.
* Offline execution support.
* Absolute parity between local development and execution runtime environment targets.

### B. Standardized Resource Exclusion Tags
To support critical infrastructure that should not be terminated by automated cleanups (e.g., persistent databases or disaster recovery standby components), a tag validation layer has been implemented. Any resource bearing tags matching the keys specified in `constants.py` (e.g., `CostHygieneExempt`, `KeepAlive`, `Production`) is skipped.

---

## 5. Trade-Offs

### A. Modular Structure vs. Monolithic Simplicity
Although a single Python file could hold all configuration constants and CLI operations, we separated `janitor.py`, `constants.py`, and `tests/` to establish clean separation of concerns. This decision supports modular feature expansion (such as adding RDS or ElastiCache support) but increases directory management complexity.

### B. Inline Resource Aggregation vs. Event-Driven Triggers
Our current architecture uses a cron-like model (via scheduled GitHub Actions) to run audit scans daily. A real-time alternative would be deploying AWS Config Rules or EventBridge events coupled to lambda functions. We selected the batch/scheduled CLI approach to minimize deployment footprint, keep the setup highly portable, and provide a single view of the estate's hygiene status rather than triggering multiple small executions.

---

## 6. AI Usage Disclosure

This repository skeleton was bootstrapped using Gemini 3.5 Flash (High) via Antigravity, a coding assistant by Google DeepMind. The layout incorporates automated test frameworks, GitHub Actions integrations, and local-first emulation via LocalStack to meet real-world enterprise engineering standards.
