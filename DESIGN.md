# System Design & Architectural Decisions
## NimbusKart Cloud Cost Hygiene & Automation Janitor

This document outlines the architectural decisions, design philosophies, safety mechanisms, and structural trade-offs implemented inside the NimbusKart resource hygiene automation repository.

---

## 1. Multi-Cloud & Local-First Architecture Decisions

To balance enterprise testing reliability with zero infrastructure overhead during development cycles, the platform is designed with a **Local-First, Parity-Preserved Architecture**:

* **LocalStack Parity Emulation**: Rather than requiring active AWS accounts with live billing accounts to test resource cleanup scripts, the platform leverages LocalStack. LocalStack acts as an offline, mock AWS environment that executes real boto3 SDK client calls and Terraform HCL configurations locally inside Docker.
* **Deterministic Environment Modeling**: The Terraform configurations default their AWS provider endpoint bindings to `http://localhost:4566` when `var.use_localstack` is enabled. This ensures that provisioning, testing, and manual verification are completely safe, offline, and share absolute API parity with real AWS deployments.
* **Plug-and-Play AWS Migration**: Shifting from the local LocalStack test suite to a production AWS account requires zero code modifications. Developers simply toggle the `use_localstack` Terraform variable to `false` and omit the `--localstack` CLI flag on the Python daemon.

---

## 2. IAM & Least-Privilege Philosophy

Remediation and audit automation scripts require strong access controls to prevent administrative errors or security leaks. The platform adopts a **Least-Privilege Role Separation Framework**:

* **Auditing Scope (Read-Only)**: When executing in `Audit / Dry-Run` mode, the daemon relies on a read-only role configuration. The IAM policy requires only descriptive permissions:
  * `ec2:DescribeInstances`
  * `ec2:DescribeVolumes`
  * `s3:ListAllMyBuckets`
  * `s3:ListBucket`
* **Remediation Scope (Write/Delete)**: When executing in `Delete / Remediation` mode, the automation requires active deletion permissions. The IAM policy restricts delete scopes specifically to targeted orphaned resource types:
  * `ec2:TerminateInstances` (restricted to instances matching state filters)
  * `ec2:DeleteVolume` (restricted to available/unattached volumes)
  * `s3:DeleteBucket` (restricted to stale/empty buckets)
* **Secure Pipeline Integration (OIDC)**: In CI/CD pipelines (e.g., GitHub Actions), the daemon uses OpenID Connect (OIDC) to assume short-lived, role-bound STS tokens. This eliminates the need to store long-lived static AWS access credentials within the repository.

---

## 3. Dry-Run & Remediation Safety Gates

Because automated cleanups have the potential to disrupt legitimate business workloads, the platform implements **Triple-Layered Safety Gates**:

* **Dry-Run by Default**: The Cost Janitor CLI enforces mutually exclusive command parameters (`--dry-run` vs `--delete`). The dry-run switch is the primary execution mode. It parses actual API endpoints, identifies orphans, calculates cost statistics, and prints report summaries without making a single destructive modification.
* **Remediation Lock**: The actual execution of deletion operations (e.g., calling `ec2.delete_volume` or `s3.delete_bucket`) is intentionally left disabled or mocked out in this phase of deployment. This guarantees that accidental execution of the script in live environments will not trigger destructive operations.
* **Age Threshold Offsets**: Scanning criteria utilize a configurable `--threshold-days` buffer (defaulting to `7 days`). Newly provisioned test resources are automatically protected from scans unless developers explicitly override the threshold to `0` for immediate integration validation.

---

## 4. Tag-Based Exemption Governance

Enterprise architectures host persistent assets (e.g., disaster recovery databases, standby components, or long-running developer workspaces) that must never be terminated by automated cleanups. The platform implements a **Tag-Based Governance Overlay**:

* **Exemption Verification**: Scanners evaluate resource tags at the client retrieval layer before recording resources as orphans.
* **Governance Tag Keys**: If a resource bears any of the standard corporate governance tag keys defined in `constants.py`, it is immediately bypassed and kept safe:
  * `CostHygieneExempt`: Standard bypass flag.
  * `KeepAlive`: Bypasses scheduled cleanup windows.
  * `Production`: Bypasses all automated sweeps to safeguard critical assets.
* **Immediate Exemption Logging**: When an exemption is caught, the daemon logs the resource ID alongside an informational alert explaining why it was skipped, preserving audit trail transparency.

---

## 5. Observability & Logging Design

Automation daemons running inside headless pipelines require clean logs and structured output to assist DevOps operators:

* **Dual-View Report Table rendering**: Uses the `rich` library to print high-contrast, premium console reports to terminal standard output:
  1. **Summarized Resource Grid**: Grouped counts and estimated monthly savings per resource type, letting operators see financial impact at a glance.
  2. **Detailed Breakdown Grid**: Lists every flagged orphan's unique identifier, naming metadata, active state, and estimated savings.
* **Standard Log Levels**: All executions output standard, timestamped log messages with clear severity markers (e.g., `INFO`, `WARNING`, `ERROR`) using the python standard library coupled with `rich.logging.RichHandler`.
* **Telemetry Data Structure**: Scanned statistics are compiled in a structured `report_data` python dictionary containing precise timestamps, execution mode targets, and complete granular resource information, ready for integration into JSON file recorders or CloudWatch log aggregators.

---

## 6. Intentional Non-Goals & Trade-offs

To deliver a reliable core MVP and keep the platform clean and focused, the following architectural choices were made:

* **Batch Scan vs. Real-Time Event-Driven Remediation**: A real-time system would deploy AWS Config Rules or EventBridge rules triggered by CloudTrail events. We selected a **scheduled batch CLI audit approach** (run via daily cron/CI triggers) to minimize runtime cost footprints, avoid complicated serverless deployment overheads, and provide an aggregated overview of the estate rather than sporadic alerts.
* **Omitted Advanced Storage Features**: We intentionally omitted S3 bucket lifecycle configurations, encryption policies, replication targets, or EBS snapshot sweep logic to maintain focus on standard orphaned storage volume and stale bucket cost leaks.
* **Compute Non-Goals**: Autoscaling groups, elastic load balancer target bindings, and custom EC2 VM instance user_data bootstrap configurations are bypassed to focus purely on idle stopped-instance compute leakage scenarios.
