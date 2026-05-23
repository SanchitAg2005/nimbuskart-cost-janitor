# ==============================================================================
# Network Sub-Module Outputs
# ==============================================================================

output "vpc_id" {
  value       = aws_vpc.main.id
  description = "The unique identifier of the provisioned VPC network container"
}

output "public_subnet_ids" {
  value       = aws_subnet.public[*].id
  description = "List of public subnet IDs"
}

output "internet_gateway_id" {
  value       = aws_internet_gateway.main.id
  description = "The unique identifier of the internet gateway"
}
