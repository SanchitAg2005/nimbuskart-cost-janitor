# ==============================================================================
# Global Variables Configuration
# NimbusKart Cloud Cost Hygiene & Automation Challenge
# ==============================================================================

variable "aws_region" {
  type        = string
  description = "The target AWS region for deployment operations"
  default     = "us-east-1"
}

variable "aws_profile" {
  type        = string
  description = "AWS credentials profile name to load"
  default     = null
}

variable "use_localstack" {
  type        = bool
  description = "Toggle to true to route API requests to LocalStack endpoint instead of real AWS"
  default     = true
}

variable "localstack_endpoint" {
  type        = string
  description = "Connection URI for running LocalStack service"
  default     = "http://localhost:4566"
}

variable "environment" {
  type        = string
  description = "Identifier for the target environment deployment scope"
  default     = "sandbox"
}

variable "vpc_cidr" {
  type        = string
  description = "Base IP range block for the modular network configuration"
  default     = "10.20.0.0/16"
}

variable "public_subnet_cidrs" {
  type        = list(string)
  description = "A list of public subnet CIDR blocks"
  default     = ["10.20.1.0/24", "10.20.2.0/24"]
}

variable "availability_zones" {
  type        = list(string)
  description = "A list of availability zones in the region"
  default     = ["us-east-1a", "us-east-1b"]
}

variable "project_name" {
  type        = string
  description = "Name of the project for tagging and resource naming"
  default     = "CloudCostHygiene"
}

variable "owner" {
  type        = string
  description = "Owner of the resources for tagging"
  default     = "DevOps-Candidate"
}

# ------------------------------------------------------------------------------
# SSH Access Control Configuration
# ------------------------------------------------------------------------------
# WARNING: Defaulting to "0.0.0.0/0" permits SSH traffic from any internet source.
# This setting is highly insecure and should only be used in sandbox or local environments.
# For production systems, restrict this CIDR to a trusted corporate subnet or a Bastion host.
variable "ssh_allowed_cidr" {
  type        = string
  description = "Configurable CIDR block allowed to initiate SSH connections to instances"
  default     = "0.0.0.0/0"
}

# ------------------------------------------------------------------------------
# Compute Configuration Variables
# ------------------------------------------------------------------------------

variable "instance_type" {
  type        = string
  description = "EC2 instance architecture size type used for resource provisioning"
  default     = "t2.micro"
}

variable "ami_id" {
  type        = string
  description = "The Amazon Machine Image ID used to build EC2 virtual machines. Defaults to a widely-used mock AMI."
  default     = "ami-0c55b159cbfafe1f0"
}

variable "key_name" {
  type        = string
  description = "Optional key pair name to configure SSH credentials on EC2 instances"
  default     = null
}

# ------------------------------------------------------------------------------
# Storage Configuration Variables
# ------------------------------------------------------------------------------

variable "ebs_volume_size" {
  type        = number
  description = "The capacity size of provisioned EBS block volumes in Gigabytes (GB)"
  default     = 8
}

variable "ebs_volume_type" {
  type        = string
  description = "The performance backing storage type class of EBS block volumes"
  default     = "gp3"
}




