# ==============================================================================
# Security Group Sub-Module Variables
# ==============================================================================

variable "vpc_id" {
  type        = string
  description = "The unique identifier of the target VPC network container"
}

variable "environment" {
  type        = string
  description = "Identifier for the target environment deployment scope"
}

variable "project_name" {
  type        = string
  description = "Name of the project for tagging and resource naming"
}

variable "owner" {
  type        = string
  description = "Owner of the resources for tagging"
}

# ------------------------------------------------------------------------------
# SSH Access Control Configuration
# ------------------------------------------------------------------------------
# WARNING: Defaulting to "0.0.0.0/0" permits SSH traffic from any internet source.
# This setting is highly insecure and should only be used in sandbox or local environments.
# For production systems, restrict this CIDR to a trusted corporate subnet or a Bastion host.
variable "ssh_allowed_cidr" {
  type        = string
  description = "Configurable CIDR block allowed to initiate SSH connections"
  default     = "0.0.0.0/0"
}
