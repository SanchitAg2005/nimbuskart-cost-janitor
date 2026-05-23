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
# In the implementation phase, resources that simulate cost waste can be added here:
# - Unused/detached GP3 volumes to trigger janitor scan alerts
# - Unassociated Elastic IP Addresses
# - Inactive Application Load Balancer
# - S3 Buckets configured with incomplete multipart uploads
