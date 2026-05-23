# ==============================================================================
# Security Group Sub-Module Outputs
# ==============================================================================

output "web_security_group_id" {
  value       = aws_security_group.web.id
  description = "The unique identifier of the provisioned web tier security group"
}
