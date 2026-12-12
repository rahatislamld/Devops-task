variable "environment" {
  type = string
  validation {
    condition     = contains(["staging", "production"], var.environment)
    error_message = "environment must be staging or production."
  }
}

variable "region" {
  type    = string
  default = "ap-southeast-1"
}

variable "instance_type" {
  type    = string
  default = "t3.micro" # x86_64, matching the AMI below
}

variable "log_retention_days" {
  type    = number
  default = 14
}

variable "log_level" {
  type    = string
  default = "info"
}

variable "allowed_cidrs" {
  description = "Who may reach the app on port 80."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "github_repository" {
  description = "Repository part of the OIDC subject: owner@owner-id/repo@repo-id."
  type        = string
  default     = "rahatislamld@48786977/Devops-task@1494014911"
}

variable "create_oidc_provider" {
  description = "Only one GitHub OIDC provider can exist per AWS account."
  type        = bool
}
