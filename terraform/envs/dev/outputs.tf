output "api_endpoint" {
  value       = module.api.api_endpoint
  description = "The URL of the API Gateway"
}

output "gitlab_deploy_role_arn" {
  value       = module.iam.gitlab_deploy_role_arn
  description = "The ARN of the IAM role being used by GitLab"
}

output "user_pool_id" {
  value = module.cognito.user_pool_id
}

output "user_pool_client_id" {
  value = module.cognito.user_pool_client_id
}
