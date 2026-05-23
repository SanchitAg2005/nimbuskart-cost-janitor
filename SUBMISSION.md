# Assignment Submission - Cloud Cost Hygiene & Automation Challenge

This document serves as the formal candidate submission documentation. It details the operational outcomes, design decisions, verification metrics, and self-evaluation details.

---

## 1. Candidate Information
* **Candidate Name:** [Your Name Here]
* **Role Applied For:** Senior DevOps / Infrastructure Engineer
* **Submission Date:** May 23, 2026

---

## 2. Executive Summary of Objectives Met

Please summarize the criteria completed during your work.

| Core Challenge Requirements | Status (Completed / Partial / Exceeded) | Candidate Verification Notes |
| :--- | :---: | :--- |
| **Modular Terraform Setup** | [Pending] | *Provide details on VPC provisioning and LocalStack compatibility* |
| **AWS Resource Audits (Dry-Run)** | [Pending] | *Provide details on Python boto3 describe execution metrics* |
| **AWS Resource Remediation (Delete)**| [Pending] | *Provide details on resource deletion safety and thresholds* |
| **Mock Local Testing Parity** | [Pending] | *Provide verification details of local LocalStack test suite* |
| **GitHub Actions Pipeline CI** | [Pending] | *Provide validation details of GitHub workflow execution* |

---

## 3. Core Implementation Details

*Provide a technical explanation of how you addressed each requirement, detailing how the python automation interacts with the terraform modules.*

### A. AWS API Resource Parsing & Age Evaluations
`[Describe here how you parsed CreationTimes, identified association configurations, and analyzed thresholds]`

### B. Safety Controls and Exemption Handling
`[Describe here how your Python code handles exemption flags and protects business critical configurations]`

---

## 4. Verification & Testing Evidence

Please provide concrete output logs or command run screenshots demonstrating success.

### A. Local pytest Suite Results
```text
[Paste here the output terminal logs of pytest execution showing tests passing]
```

### B. Janitor Audit Execution Logs (Dry-Run Mode)
```text
[Paste here the console output of running python janitor/janitor.py --dry-run]
```

### C. Janitor Deletion Execution Logs (Delete Mode)
```text
[Paste here the console output of running python janitor/janitor.py --delete]
```

---

## 5. Candidate Self-Evaluation & Retrospective

### What went well?
* `[Candidate comment here]`

### What would you improve if given another 48 hours?
* `[Candidate comment here]`

---

## 6. Verification Affirmation
By submitting this documentation, I verify that the code contained within has been validated locally against LocalStack environments, passes all linting/unit tests, and satisfies the prompt guidelines.

**Candidate Signature:** ___________________________
