# ==============================================================================
# Constants & Configuration - NimbusKart Cloud Cost Hygiene & Automation Janitor
# ==============================================================================

import os

# ------------------------------------------------------------------------------
# Script Metadata
# ------------------------------------------------------------------------------
APP_NAME = "CloudCostJanitor"
APP_VERSION = "1.0.0"

# ------------------------------------------------------------------------------
# AWS & LocalStack Settings
# ------------------------------------------------------------------------------
DEFAULT_AWS_REGION = "us-east-1"
DEFAULT_AWS_PROFILE = None

# Support LocalStack integration
LOCALSTACK_ENDPOINT_ENV = "LOCALSTACK_ENDPOINT"
DEFAULT_LOCALSTACK_ENDPOINT = "http://localhost:4566"

# ------------------------------------------------------------------------------
# Resource Retention & Orphan Thresholds (In Days)
# ------------------------------------------------------------------------------
# Default duration before a resource is classified as an orphan / idle / candidate for deletion
DEFAULT_THRESHOLD_DAYS = 7

# Age thresholds for specific resource categories (if override is desired)
EBS_VOLUME_UNUSED_DAYS_THRESHOLD = 7
UNASSOCIATED_EIP_DAYS_THRESHOLD = 3
IDLE_ELB_DAYS_THRESHOLD = 14
S3_MULTIPART_UPLOAD_DAYS_THRESHOLD = 7

# ------------------------------------------------------------------------------
# Cost Metric Estimations (USD / Month / Unit - For report valuations)
# ------------------------------------------------------------------------------
# Estimates based on US-East-1 standard pricing
COST_GB_MONTH_EBS_GP3 = 0.08         # $0.08 per GB-month for gp3 volumes
COST_UNASSOCIATED_EIP_HOURLY = 0.005  # $0.005 per hour ($3.60 / month) for unassociated EIPs
COST_IDLE_ALB_HOURLY = 0.0225        # $0.0225 per hour (~$16.20 / month) base fee for ALB
COST_S3_STANDARD_GB_MONTH = 0.023    # $0.023 per GB-month standard S3 storage

# ------------------------------------------------------------------------------
# Custom tagging controls
# ------------------------------------------------------------------------------
# Tags indicating a resource has been exempted from automated cleanup
EXEMPT_TAG_KEYS = [
    "CostHygieneExempt",
    "KeepAlive",
    "Production"
]
