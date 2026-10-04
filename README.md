# NimbusKart Cost Janitor

A Python CLI tool that scans AWS accounts for potentially wasteful resources, estimates their cost impact, and reports them for review.

[![Cloud Cost Hygiene Janitor](https://github.com/SanchitAg2005/nimbuskart-cost-janitor/actions/workflows/cost-janitor.yml/badge.svg)](https://github.com/SanchitAg2005/nimbuskart-cost-janitor/actions/workflows/cost-janitor.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/)
[![Terraform](https://img.shields.io/badge/terraform-%3E%3D%201.5.0-purple.svg)](https://www.terraform.io/)

---

## Overview

AWS infrastructure accumulates stale resources gradually. A stopped EC2 instance, an unattached EBS volume left behind after a termination, or an empty S3 bucket from a retired project can all continue generating costs — silently, across multiple AWS services, without any obvious operational impact.

NimbusKart Cost Janitor automates the **detection, analysis, and reporting** of these resources using explicit eligibility rules. It identifies candidates, estimates their monthly cost impact, and produces a structured terminal report — giving engineers clear visibility into what should be cleaned up and why.

> **Note on deletion**: The CLI exposes a `--delete` mode as a workflow scaffold, but actual AWS resource deletion APIs are **not yet implemented**. The current tool is a detection and reporting system. See [Current Status](#current-status).

---

## Why

Orphaned and idle cloud resources have a predictable lifecycle:

1. A developer spins up an EC2 instance for a migration or testing task.
2. The task finishes. The instance is stopped but not terminated.
3. Its EBS volumes remain attached — continuing to incur GP3 storage costs.
4. Months pass. No one notices.

The same pattern applies to EBS volumes explicitly detached and abandoned, S3 buckets created for temporary pipelines, and other short-lived resources that outlive their purpose.

Manually tracking these resources means periodic AWS Console sessions across EC2, EBS, and S3 — repeating the same sequence of filters and checks. The cost of neglect compounds over time; the cost of detection shouldn't have to.

---

## Problem

NimbusKart identifies resources that match specific eligibility criteria — not "unused" in a generic sense, but wasteful according to verifiable rules.

### What it detects

| Resource | Eligibility Condition |
|---|---|
| **EC2 Instance** | State is `stopped` AND no exemption tag |
| **EBS Volume** | State is `available` (unattached) AND older than threshold AND no exemption tag |
| **S3 Bucket** | Bucket age OR last-modified object age exceeds threshold AND (empty or stale) AND no exemption tag |

### What it doesn't yet detect

Elastic IPs, Application/Network Load Balancers, and incomplete S3 multipart uploads are planned but not currently implemented.

---

## How It Works

```
CLI entry point (argparse)
        │
        ├── --dry-run / --delete
        ├── --region
        ├── --profile
        ├── --localstack
        └── --threshold-days
                │
                ▼
      CloudCostJanitor.__init__()
                │
                ├── boto3.Session (region + optional named profile)
                └── _get_client() → real AWS  or  LocalStack endpoint
                        │
                        ▼
              execute_cleanup()
                        │
            ┌───────────┼───────────┐
            ▼           ▼           ▼
      EC2 Scanner  EBS Scanner  S3 Scanner
            │           │           │
            └───────────┴───────────┘
                        │
                 Eligibility checks:
                 - Resource state
                 - Age threshold
                 - Exemption tags
                        │
                 Cost estimation
                 (US-East-1 pricing)
                        │
                 report_data aggregation
                        │
                 Rich terminal tables
                 (summary + per-resource breakdown)
```

### CLI modes

| Flag | Behavior |
|---|---|
| `--dry-run` | Scans and reports. No AWS changes. |
| `--delete` | **Scaffold only** — scans and labels resources as "Pending Deletion" in the report. Does not call AWS delete APIs. |
| `--region` | Target AWS region (default: `us-east-1`) |
| `--profile` | Named AWS credential profile (default: environment credential chain) |
| `--localstack` | Routes all boto3 clients to LocalStack (`localhost:4566`) for local testing |
| `--threshold-days` | Minimum age (in days) before a resource is eligible (default: `7`). Use `0` to match regardless of age. |

---

## AWS Resource Coverage

| Resource | Detection / Analysis | Deletion |
|---|---|---|
| Stopped EC2 Instances | ✅ Implemented | ❌ Not implemented |
| Available / Unattached EBS Volumes | ✅ Implemented | ❌ Not implemented |
| Empty / Stale S3 Buckets | ✅ Implemented | ❌ Not implemented |
| Elastic IPs (unassociated) | 🔲 Planned | ❌ Not implemented |
| Application / Network Load Balancers | 🔲 Planned | ❌ Not implemented |
| S3 Incomplete Multipart Uploads | 🔲 Planned | ❌ Not implemented |

### Detection rules

**EC2 (stopped instances)**
Instances in `stopped` state are flagged as candidates. Attached EBS volumes are queried to calculate the ongoing storage cost the stopped instance is generating.

**EBS volumes**
Volumes in `available` state (not attached to any instance) older than `--threshold-days` are flagged. Age is calculated from the volume's `CreateTime`.

**S3 buckets**
A bucket is a candidate if its age (from `CreationDate`) OR the age of its most recently modified object exceeds `--threshold-days`, AND the bucket is either empty or contains no recently active objects.

Cost estimation uses US-East-1 standard public pricing:
- EBS gp3: `$0.08 / GB-month`
- S3 Standard: `$0.023 / GB-month`

> These are approximate estimates, not actual AWS billing data.

---

## Exemption System

Any resource tagged with one of the following keys is skipped unconditionally, regardless of state or age:

| Tag Key | Intended Use |
|---|---|
| `CostHygieneExempt` | Explicit cleanup opt-out |
| `KeepAlive` | Long-running resource that should not be removed |
| `Production` | Active production resource |

This makes the tool safe to run against environments that contain a mix of temporary and permanent infrastructure.

---

## Architecture

```mermaid
graph LR
    subgraph "Execution Environment"
        CLI["Cost Janitor CLI\n(janitor.py)"]
        GHA["GitHub Actions\n(daily scheduled dry-run)"]
    end

    subgraph "Target Environment"
        AWS["Real AWS Account"]
        LS["LocalStack\n(local testing)"]
    end

    subgraph "Implemented Scanners"
        EC2["Stopped EC2 Instances"]
        EBS["Unattached EBS Volumes"]
        S3["Empty / Stale S3 Buckets"]
    end

    CLI -->|"boto3 (real)"| AWS
    CLI -->|"boto3 (--localstack)"| LS
    GHA -->|"OIDC + boto3"| AWS
    GHA -->|schedule| CLI

    AWS --> EC2
    AWS --> EBS
    AWS --> S3
    LS --> EC2
    LS --> EBS
    LS --> S3
```

---

## LocalStack & Terraform

Terraform is not used to deploy NimbusKart itself. Its role is to provision a **reproducible set of test resources** inside LocalStack that the janitor can then scan — creating a local, cost-free test loop.

```
terraform apply --var="use_localstack=true"
        ↓
LocalStack receives provisioned resources:
  - VPC, public subnets, security group
  - Running EC2 instance  (should NOT be flagged — active)
  - Stopped EC2 instance  (should be flagged)
  - Unattached EBS volume (should be flagged)
  - Empty S3 bucket       (should be flagged after threshold)
        ↓
python janitor/janitor.py --localstack --dry-run --threshold-days 0
        ↓
Rich terminal report showing expected detections
```

This end-to-end local test loop allows verification of scanner logic without incurring AWS costs or requiring live credentials.

---

## Technology Stack

| Component | Technology | Role |
|---|---|---|
| Language | Python 3.11+ | Core application |
| AWS SDK | boto3 ≥ 1.34 | AWS and LocalStack API access |
| CLI | argparse | Argument parsing and mode selection |
| Terminal output | Rich ≥ 13.7 | Styled tables and console rendering |
| Testing | pytest ≥ 8.0 | Unit tests |
| Test mocking | pytest monkeypatch | boto3 API simulation without AWS |
| Infrastructure | Terraform ≥ 1.5 | LocalStack test environment provisioning |
| Local simulation | LocalStack | AWS-compatible local testing |
| CI/CD | GitHub Actions | Automated testing, linting, scheduled scanning |
| AWS auth (CI) | OIDC | Keyless AWS authentication in GitHub Actions |

---

## Setup

### Prerequisites

- Python 3.11+
- pip
- AWS credentials configured (for real AWS runs)
- LocalStack running locally (for local testing)
- Terraform (for provisioning local test resources)

### Install dependencies

```bash
python -m venv venv
source venv/bin/activate       # macOS/Linux
# .\venv\Scripts\Activate.ps1  # Windows PowerShell

pip install -r janitor/requirements.txt
```

### Provision LocalStack test environment (optional)

Start LocalStack, then:

```bash
cd terraform
terraform init
terraform apply -auto-approve -var="use_localstack=true"
cd ..
```

---

## Usage

### Dry-run audit against LocalStack

```bash
python janitor/janitor.py --dry-run --localstack --region us-east-1 --threshold-days 0
```

### Dry-run audit against a real AWS account

```bash
python janitor/janitor.py --dry-run --region us-east-1
```

### Dry-run with named AWS profile and custom threshold

```bash
python janitor/janitor.py --dry-run --profile my-aws-profile --region eu-west-1 --threshold-days 14
```

### Delete mode (scaffold — does not execute AWS deletions)

```bash
python janitor/janitor.py --delete --region us-east-1
```

> `--delete` changes the report labels to "Pending Deletion" but **does not call any AWS delete, terminate, or release APIs**. Actual deletion logic is not yet implemented.

---

## Running Tests

```bash
pytest janitor/
```

The test suite covers:

- Constants and configuration loading
- `CloudCostJanitor` initialization (dry-run and delete modes)
- Tag exemption logic (no tags, non-exempt tags, exempt tags)
- EC2 stopped-instance scanning (stopped vs. running, volume cost calculation)
- EBS volume scanning (age threshold filtering, in-use vs. available, exemption)
- S3 bucket scanning (empty vs. stale vs. active, age threshold, `NoSuchTagSet` error handling)

All tests mock the boto3 layer using `monkeypatch` — no AWS connectivity required.

---

## CI/CD

The GitHub Actions workflow runs on every push and pull request to `main`/`master`, and on a daily schedule.

### Code quality and test validation (every push/PR)

```
Checkout → Python 3.11 setup → Install dependencies
  ├── Black formatting check
  ├── Ruff linting
  └── pytest (full unit test suite)
```

### Terraform validation (every push/PR)

```
Checkout → Terraform CLI setup
  ├── terraform fmt -check
  └── terraform init -backend=false && terraform validate
```

### Scheduled dry-run against AWS (daily at 00:00 UTC / manual dispatch)

```
Checkout → Python 3.11 setup → Install dependencies
  → AWS OIDC authentication (no static keys)
  → python janitor/janitor.py --dry-run --region <target>
```

The scheduled scan uses **GitHub OIDC token exchange** (`id-token: write` permission) to assume an IAM role via `aws-actions/configure-aws-credentials` — no AWS access keys are stored in repository secrets. The scan defaults to `--dry-run` unless `delete` is explicitly selected via manual `workflow_dispatch`.

---

## Current Status

### Implemented

- CLI with `--dry-run` / `--delete` / `--region` / `--profile` / `--localstack` / `--threshold-days`
- Stopped EC2 instance detection
- Unattached EBS volume detection (with age threshold)
- Empty / stale S3 bucket detection (with age threshold)
- Tag-based resource exemption (`CostHygieneExempt`, `KeepAlive`, `Production`)
- Per-resource cost estimation (US-East-1 pricing constants)
- Rich terminal report — summary table + per-resource detail
- Structured `report_data` aggregation across all scans
- pytest unit tests with monkeypatched boto3 mocks
- LocalStack endpoint routing
- Terraform test infrastructure (VPC, EC2, EBS, S3 in LocalStack)
- GitHub Actions CI (pytest, Black, Ruff, Terraform validate)
- Scheduled daily dry-run with OIDC-based AWS authentication

### Not yet implemented

- AWS resource deletion (for all resource types)
- Elastic IP detection
- ALB / NLB detection
- S3 incomplete multipart-upload detection
- JSON/file report output
- boto3 paginator support (current scans use single-page API responses)
- Remote Terraform state backend

---

## Engineering Decisions & Trade-offs

### A. LocalStack-first development

The infrastructure layer is built to be LocalStack-compatible from the start. This means:

- Zero AWS cost during development and testing.
- Fully offline execution support.
- Deterministic test environments via Terraform provisioning.

The tradeoff is slightly more complex provider configuration in Terraform (explicit `skip_credentials_validation`, `s3_use_path_style`, endpoint overrides) to maintain parity between local and real-AWS execution.

### B. Standardized exemption tags

Rather than maintaining a resource-specific allowlist that would require updating alongside the resource inventory, the exemption system uses known tag keys. Any resource carrying `CostHygieneExempt`, `KeepAlive`, or `Production` is skipped.

This delegates the protection decision to the infrastructure team that tags the resource — rather than requiring the janitor to maintain knowledge of every individual resource that should be preserved.

### C. Batch/scheduled model vs. event-driven

The current architecture uses a cron-like execution model (scheduled GitHub Actions) to run audits periodically. The alternative — real-time AWS Config Rules or EventBridge-triggered Lambda functions — would provide faster detection but introduces deployment complexity and cost.

The batch/CLI model is portable, easier to test, and produces a single consolidated view of the environment's hygiene status rather than fragmented per-event notifications.

---

## AI Usage Disclosure

This codebase was developed using Gemini 3.5 Flash (High) via Antigravity, an agentic coding assistant by Google DeepMind, for initial scaffolding and boilerplate acceleration.

The following were manually designed and validated:

- boto3 resource detection rules and eligibility conditions
- S3 `NoSuchTagSet` error handling and tag evaluation fallback logic
- Age-threshold filtering and date comparison logic
- Test mock structures, `timedelta` offsets, and `monkeypatch` patterns in `test_janitor.py`
- Terraform modular design, LocalStack provider compatibility, and simulated orphan resource intent
- System boundaries, tagging exemption structure, and scheduled OIDC-based CI design
