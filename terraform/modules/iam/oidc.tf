data "tls_certificate" "gitlab" {
  url = "https://gitlab.com"
}

resource "aws_iam_openid_connect_provider" "gitlab" {
  url             = "https://gitlab.com"
  client_id_list  = ["https://gitlab.com"]
  thumbprint_list = [data.tls_certificate.gitlab.certificates[0].sha1_fingerprint]
}

resource "aws_iam_role" "gitlab_deploy_role" {
  name = "gitlab-terraform-deploy-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Effect = "Allow",
        Principal = {
          Federated = aws_iam_openid_connect_provider.gitlab.arn
        },
        Action = "sts:AssumeRoleWithWebIdentity",
        Condition = {
          StringLike = {
            # Note: The user MUST update "username/repo_name" to their actual GitLab project path
            "gitlab.com:sub": "project_path:shaunak_ondare/git-cicd-otp-auth:*"
          }
        }
      }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "gitlab_deploy_admin" {
  role       = aws_iam_role.gitlab_deploy_role.name
  policy_arn = "arn:aws:iam::aws:policy/AdministratorAccess"
}

output "gitlab_deploy_role_arn" {
  value       = aws_iam_role.gitlab_deploy_role.arn
  description = "Role ARN to be used in GitLab CI/CD"
}
