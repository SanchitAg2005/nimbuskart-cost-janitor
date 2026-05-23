# Technical Walkthrough & Operations Manual

This document details the operational setup, architectural layout, execution pathways, and validation strategies for the NimbusKart Cloud Cost Hygiene & Automation Janitor codebase.

---

## 1. System Architecture

The automation architecture uses **Terraform** to establish modular resources (integrated with **LocalStack** for secure local development and testing) and a **Python CLI utility** designed to scan, audit, and clean up orphaned cloud resources based on age thresholds and exclusion configurations.

```mermaid
graph TD
    subgraph "Local Emulation Environment (LocalStack)"
        L_VPC["VPC (Sandbox Network)"]
        L_EBS1["Active EBS Volume"]
        L_EBS2["Orphaned EBS Volume (Unattached)"]
        L_EIP1["Unassociated Elastic IP"]
        L_ALB["Idle Load Balancer (No Traffic)"]
        L_S3["S3 (Pending Multipart Uploads)"]
    end

    subgraph "Automation Platform"
        CLI["Cost Janitor CLI Script<br>(janitor.py)"]
        CONF["Configuration Matrix<br>(constants.py)"]
        TEST["Verification Suite<br>(pytest / tests)"]
        GHA["GitHub Actions Automation<br>(cost-janitor.yml)"]
    end

    CLI -->|1. Parse CLI Args| CONF
    CLI -->|2. Scans Resources| L_VPC
    L_EBS2 -->|Identified As Orphan| CLI
    L_EIP1 -->|Identified As Orphan| CLI
    L_ALB -->|Identified As Orphan| CLI
    L_S3 -->|Identified As Orphan| CLI

    CLI -->|3. Generates Artifact Reports| JSON["report.example.json"]
    CLI -->|4. Generates Visual Summary| MD["report.example.md"]
    GHA -->|Trigger Validation| TEST
```

---

## 2. Local Setup & Installation

### Prerequisite Checklist
* **Python 3.11+** installed
* **Terraform 1.5+** installed
* **Docker** running (required for LocalStack container virtualization)

### Step 1: Clone and Set Up Virtual Environment
Initialize a clean Python environment to manage dependencies:
```bash
# Navigate to project root
cd nimbuskart-cost-janitor

# Create isolated Python virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows (PowerShell):
.\venv\Scripts\Activate.ps1
```

### Step 2: Install Package Dependencies
Install the required boto3 API interfaces, rich formatting engines, and testing environments:
```bash
pip install -r janitor/requirements.txt
```

---

## 3. Emulating AWS Infrastructure via LocalStack

To support local-first development without accumulating AWS costs, the repository is engineered with a **LocalStack** compatibility tier.

### Step 1: Launch LocalStack
Run LocalStack inside a Docker container:
```bash
docker run --rm -it -p 4566:4566 -p 4510-4559:4510-4559 localstack/localstack
```

### Step 2: Provision Test Environment with Terraform
The provided Terraform setup defaults variables to configure resource creation directly inside LocalStack context:

```bash
# Navigate to the terraform workspace
cd terraform

# Initialize providers
terraform init

# Validate configuration structure
terraform validate

# Provision resources
terraform apply -auto-approve
```

---

## 4. Operational Execution

The Janitor automation script supports two execution pathways: **Dry-Run Mode** (auditing and report generation) and **Delete Mode** (hard remediation).

### 1. Perform Cost Audit Scan (Dry-Run)
Scan the target region, analyze resource ages, calculate cost implications, and output findings. **This step modifies zero resources.**
```bash
python janitor/janitor.py --dry-run --localstack --region us-east-1
```

### 2. Perform Automated Remediation (Delete Mode)
Permanently remove all eligible orphaned resources violating retention criteria:
```bash
python janitor/janitor.py --delete --localstack --region us-east-1 --threshold-days 7
```

---

## 5. Continuous Integration (CI/CD)

The GitHub Actions configuration is stored under [.github/workflows/cost-janitor.yml](.github/workflows/cost-janitor.yml). It automates quality gates:
1. **Linting and Formatting Verification:** Runs `ruff` checks and validates code format via `black`.
2. **Unit Tests Run:** Executes the test suites under `janitor/tests/` using `pytest`.
3. **Infrastructure Compliance:** Validates formatting and structures of all Terraform configurations recursively.
4. **Scheduled Audits:** Periodically invokes a dry-run audit of actual cloud resources using OIDC secure role-assumption pipelines.
