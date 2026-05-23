# Cloud Cost Hygiene Audit Report

### Execution Metadata
* **Timestamp (UTC):** `2026-05-23T00:00:00Z`
* **Execution Mode:** `DRY_RUN`
* **Target AWS Region:** `us-east-1`
* **Scanned Account ID:** `123456789012`

---

## 1. Executive Summary

A comprehensive automated cost hygiene sweep identified **5 orphaned/unutilized resources** currently incurring unnecessary cloud expenditures. 

| Metric | Value |
| :--- | :--- |
| **Total Checked Resources** | 142 |
| **Orphans / Unused Identified** | 5 |
| **Resources Remediated / Deleted** | 0 *(Dry-Run Active)* |
| **Estimated Monthly Savings** | **$68.20 USD** |
| **Estimated Annualized Savings** | **$818.40 USD** |

---

## 2. Itemized Orphaned Resources

The following resources matched the configured age thresholds and lack exemption tags, qualifying them for automated cleanup.

### A. Unattached Elastic Block Store (EBS) Volumes
*GP3 standard storage cost is valued at $0.08 per GB-month.*

| Volume ID | Size (GB) | Created Time (UTC) | Days Unused | Monthly Cost Impact (Est.) | Action Taken |
| :--- | :---: | :--- | :---: | :---: | :--- |
| `vol-0a3b8cd9e8f7g6h5i` | 150 | `2026-04-10T12:30:45Z` | 43 days | $12.00 USD | None (Audit Only) |
| `vol-0f2c4da8e0f9a8b7c` | 400 | `2026-05-01T08:15:00Z` | 22 days | $32.00 USD | None (Audit Only) |

### B. Unassociated Elastic IP Addresses (EIP)
*Unassociated public IPs are billed at $0.005 per hour to preserve IPv4 address space.*

| Allocation ID | Public IP | Age Unassociated | Monthly Cost Impact (Est.) | Action Taken |
| :--- | :--- | :---: | :---: | :--- |
| `eipalloc-01a2b3c4d5e6f7g8h` | `54.210.89.44` | 69 days | $3.60 USD | None (Audit Only) |

### C. Idle Load Balancers (ELBv2)
*Load balancers exhibiting zero active connections or requests over the past 14 days.*

| Load Balancer Name | Type | Created Time (UTC) | Days Idle | Monthly Cost Impact (Est.) | Action Taken |
| :--- | :---: | :--- | :---: | :---: | :--- |
| `idle-internal-alb` | Application | `2025-12-01T14:00:00Z` | 173 days | $16.20 USD | None (Audit Only) |

### D. Aged S3 Incomplete Multipart Uploads
*Accumulated chunks from interrupted uploads that are still billed as standard storage storage.*

| S3 Bucket Name | Incomplete Upload Count | Total Chunks Size | Oldest Upload Date | Monthly Cost Impact (Est.) | Action Taken |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `analytics-ingestion-temp-bucket` | 14 | 191.3 GB | `2026-04-05T20:11:33Z` | $4.40 USD | None (Audit Only) |

---

## 3. Exemption Dashboard
The following resources matched age/usage thresholds but were **excluded** from cleanup due to the presence of mandatory exclusion tags:

* **Resource ID:** `vol-0e9d8c7b6a5f4e3d`
  * **Type:** `ebs_volume` (gp3, 100 GB)
  * **Exempting Tag:** `Production: True`
  * **Savings Foregone:** $8.00 / month
* **Resource ID:** `arn:aws:elasticloadbalancing:us-east-1:123456789012:loadbalancer/app/keepalive-service`
  * **Type:** `application_load_balancer`
  * **Exempting Tag:** `CostHygieneExempt: true`
  * **Savings Foregone:** $16.20 / month
