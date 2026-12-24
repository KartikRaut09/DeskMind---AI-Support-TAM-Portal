output "ecr_repository_url" {
  description = "ECR repository URL for DeskMind API images."
  value       = aws_ecr_repository.api.repository_url
}

output "apprunner_service_url" {
  description = "Public HTTPS URL of the DeskMind App Runner service."
  value       = "https://${aws_apprunner_service.api.service_url}"
}

output "apprunner_service_arn" {
  description = "ARN of the DeskMind App Runner service."
  value       = aws_apprunner_service.api.arn
}

output "github_deploy_role_arn" {
  description = "IAM Role ARN for GitHub Actions OIDC deployment."
  value       = aws_iam_role.github_deploy.arn
}

output "llm_secret_arn" {
  description = "Secrets Manager ARN where the operator stores LLM_API_KEY."
  value       = aws_secretsmanager_secret.llm_api_key.arn
}
