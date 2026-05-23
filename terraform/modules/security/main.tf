# ==============================================================================
# Security Group Sub-Module Core Configuration
# Reusable Web Tier Security Group
# ==============================================================================

resource "aws_security_group" "web" {
  name        = "${var.environment}-${var.project_name}-web-sg"
  description = "Security group configuration for web tier infrastructure"
  vpc_id      = var.vpc_id

  # Inbound HTTP (80) rule
  ingress {
    description = "Allow inbound HTTP traffic from anywhere"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Inbound HTTPS (443) rule
  ingress {
    description = "Allow inbound HTTPS traffic from anywhere"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  # Inbound SSH (22) rule
  # CRITICAL SECURITY NOTE: Defaulting ssh_allowed_cidr to "0.0.0.0/0" is highly insecure.
  # This makes SSH publicly accessible over the internet.
  # For real-world production setups, please restrict this to specific corporate IP blocks,
  # a VPN CIDR range, or a secure Bastion Host/jumpbox IP address.
  ingress {
    description = "Allow inbound SSH traffic from configurable CIDR"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.ssh_allowed_cidr]
  }

  # Allow all outbound traffic (Egress)
  egress {
    description      = "Allow all outbound traffic"
    from_port        = 0
    to_port          = 0
    protocol         = "-1"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = ["::/0"]
  }

  # Required tagging specification
  tags = {
    Name        = "${var.environment}-${var.project_name}-web-sg"
    Project     = var.project_name
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
  }
}
