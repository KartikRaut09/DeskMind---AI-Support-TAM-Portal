variable "aws_region" {
  description = "AWS region for all DeskMind resources."
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Short prefix for naming AWS resources."
  type        = string
  default     = "deskmind"
}

variable "github_repo" {
  description = "GitHub repository in owner/repo format allowed to assume the OIDC deploy role."
  type        = string
}

variable "llm_model" {
  description = "LLM model identifier passed to the service."
  type        = string
  default     = "gemini-3.6-flash"
}

variable "llm_base_url" {
  description = "OpenAI-compatible LLM base URL."
  type        = string
  default     = "https://generativelanguage.googleapis.com/v1beta/openai/"
}

variable "db_username" {
  description = "Master username for RDS PostgreSQL."
  type        = string
  default     = "deskmind"
}

variable "db_password" {
  description = "Master password for RDS PostgreSQL (supply via TF_VAR_db_password or tfvars; never commit)."
  type        = string
  sensitive   = true
}

variable "monthly_budget_usd" {
  description = "Monthly cost budget threshold in USD for the billing alarm."
  type        = number
  default     = 20
}

variable "alert_email" {
  description = "Email address to receive AWS Budget alerts."
  type        = string
}
