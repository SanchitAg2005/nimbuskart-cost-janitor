# ==============================================================================
# Terraform Core Infrastructure Configuration
# NimbusKart Cloud Cost Hygiene & Automation Challenge
# ==============================================================================

terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Placeholder for remote state backend configuration
  # backend "s3" {
  #   bucket         = "nimbuskart-cost-hygiene-terraform-state"
  #   key            = "states/cost-hygiene.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "terraform-state-lock"
  # }
}

provider "aws" {
  region  = var.aws_region
  profile = var.use_localstack ? null : var.aws_profile

  # LocalStack compatibility configs
  skip_credentials_validation = var.use_localstack
  skip_metadata_api_check     = var.use_localstack
  skip_requesting_account_id  = var.use_localstack
  s3_use_path_style           = var.use_localstack

  endpoints {
    ec2 = var.use_localstack ? var.localstack_endpoint : null
    s3  = var.use_localstack ? var.localstack_endpoint : null
    iam = var.use_localstack ? var.localstack_endpoint : null
  }

  # Global default tags injected into all resources
  default_tags {
    tags = {
      Environment = var.environment
      Project     = "CloudCostHygiene"
      ManagedBy   = "Terraform"
      Owner       = "DevOps-Candidate"
    }
  }
}

# ------------------------------------------------------------------------------
# Modular Infrastructure Components
# ------------------------------------------------------------------------------

# Reusable VPC Network Component Module
module "network" {
  source = "./modules/network"

  environment         = var.environment
  project_name        = var.project_name
  vpc_cidr            = var.vpc_cidr
  public_subnet_cidrs = var.public_subnet_cidrs
  availability_zones  = var.availability_zones
  owner               = var.owner
}

# Reusable Web Tier Security Group Component Module
module "security" {
  source = "./modules/security"

  vpc_id           = module.network.vpc_id
  environment      = var.environment
  project_name     = var.project_name
  owner            = var.owner
  ssh_allowed_cidr = var.ssh_allowed_cidr
}

# ------------------------------------------------------------------------------
# Placeholder Cost-Hygiene Test Resources
# ------------------------------------------------------------------------------
# In the implementation phase, resources that simulate cost waste are provisioned here:
# - Unused/detached GP3 volumes to trigger janitor scan alerts
# - Unassociated Elastic IP Addresses
# - Inactive Application Load Balancer
# - S3 Buckets configured with incomplete multipart uploads

# ------------------------------------------------------------------------------
# Simulated Workloads for Cost Hygiene Auditing
# ------------------------------------------------------------------------------

# 1. Running Web Tier Workload Instance
# This instance represents an active, legitimate web workload.
# Since it is running and serves web requests, the Janitor daemon should recognize it
# as active and exclude it from cost remediation cleanup routines.
resource "aws_instance" "running_web" {
  ami                    = var.ami_id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = module.network.public_subnet_ids[0]
  vpc_security_group_ids = [module.security.web_security_group_id]

  # Required tagging compliance
  tags = {
    Name        = "${var.environment}-${var.project_name}-running-web"
    Project     = var.project_name
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
    Purpose     = "Simulate running web tier workload for cost hygiene auditing"
  }
}

# 2. Stopped/Idle Workload Instance Candidate
# This instance is intended to simulate an orphaned, idle, or deprecated compute resource.
# Real-world engineering teams often leave development, testing, or migration instances
# stopped/idle without deleting them, leading to hidden EBS volume storage costs and general
# resource sprawl. The Cost Janitor daemon scans for stopped instances exceeding age
# thresholds, alerting owners or terminating them.
resource "aws_instance" "stopped_idle" {
  ami                    = var.ami_id
  instance_type          = var.instance_type
  key_name               = var.key_name
  subnet_id              = module.network.public_subnet_ids[1]
  vpc_security_group_ids = [module.security.web_security_group_id]

  # Required tagging compliance
  tags = {
    Name        = "${var.environment}-${var.project_name}-stopped-idle"
    Project     = var.project_name
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
    Purpose     = "Simulate stopped/idle workload candidate for cost hygiene deletion scanning"
  }
}

# 3. State Control for Stopped Workload
# Enforces the 'stopped' power state on the idle instance immediately upon provisioning.
# This guarantees that the instance remains inactive to trigger cost janitor audit/cleanup detection.
resource "aws_ec2_instance_state" "stopped_idle_state" {
  instance_id = aws_instance.stopped_idle.id
  state       = "stopped"
}

