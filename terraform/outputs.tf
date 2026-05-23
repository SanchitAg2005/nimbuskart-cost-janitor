# ==============================================================================
# Global Outputs Configuration
# NimbusKart Cloud Cost Hygiene & Automation Challenge
# ==============================================================================

output "environment" {
  value       = var.environment
  description = "The target environment environment scope"
}

output "aws_region" {
  value       = var.aws_region
  description = "Target deployment AWS region"
}

output "localstack_active" {
  value       = var.use_localstack
  description = "Boolean indicating if LocalStack integration endpoint redirect is enabled"
}

# Module Outputs Delegation
output "vpc_id" {
  value       = module.network.vpc_id
  description = "The ID of the primary VPC network created by the system module"
}

output "public_subnet_ids" {
  value       = module.network.public_subnet_ids
  description = "List of public subnet IDs created by the system module"
}

output "internet_gateway_id" {
  value       = module.network.internet_gateway_id
  description = "The ID of the internet gateway created by the system module"
}

output "web_security_group_id" {
  value       = module.security.web_security_group_id
  description = "The unique identifier of the provisioned web tier security group"
}

output "running_web_instance_id" {
  value       = aws_instance.running_web.id
  description = "The unique instance identifier of the running web workload"
}

output "stopped_idle_instance_id" {
  value       = aws_instance.stopped_idle.id
  description = "The unique instance identifier of the stopped/idle workload"
}



