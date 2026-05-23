# ==============================================================================
# Network Sub-Module Variables
# ==============================================================================

variable "environment" {
  type        = string
  description = "Target environment deployment tag context"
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

variable "vpc_cidr" {
  type        = string
  description = "The CIDR IP range assigned to the primary VPC"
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
