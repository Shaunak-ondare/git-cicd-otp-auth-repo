# Terraform OTP CI/CD

This project provisions a passwordless OTP authentication system on AWS using Terraform, Lambda, Cognito, API Gateway, DynamoDB, SNS, SES, GitLab CI/CD, and GitHub Actions.

The system supports:
- OTP generation by API
- OTP validation by API
- SMS delivery for phone-number users
- Email delivery for email users
- Email notification after successful OTP validation

## Architecture

Main flow:
- API Gateway exposes `POST /generate-otp` and `POST /validate-otp`
- The generate Lambda starts a Cognito custom auth flow
- A Cognito trigger Lambda creates the OTP
- OTPs are stored in DynamoDB with a 5-minute validity window
- OTP is sent by:
  - SNS SMS when the username is a phone number like `+9198...`
  - SES email when the username is an email like `user@example.com`
- The validate Lambda confirms the OTP through Cognito
- On success, Cognito returns tokens and the validate Lambda sends a success email for email-based users

## Repository Layout

- [terraform/envs/dev/main.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/envs/dev/main.tf): dev stack wiring
- [terraform/modules/api_gateway/main.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/modules/api_gateway/main.tf): HTTP API routes
- [terraform/modules/cognito/main.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/modules/cognito/main.tf): Cognito user pool and custom auth triggers
- [terraform/modules/dynamodb/main.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/modules/dynamodb/main.tf): OTP storage
- [terraform/modules/iam/main.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/modules/iam/main.tf): Lambda permissions
- [lambda/generate/index.py](/C:/Users/shaun/Documents/Terraform-OTP-CICD/lambda/generate/index.py): starts custom auth
- [lambda/validate/index.py](/C:/Users/shaun/Documents/Terraform-OTP-CICD/lambda/validate/index.py): validates OTP and returns tokens
- [lambda/cognito_triggers/index.py](/C:/Users/shaun/Documents/Terraform-OTP-CICD/lambda/cognito_triggers/index.py): creates, stores, sends, and verifies OTP challenges

## Prerequisites

Install locally:
- Terraform
- AWS CLI
- Git

AWS requirements:
- An AWS account
- Access to region `ap-south-1` or your preferred region
- An S3 bucket for Terraform backend state
- A DynamoDB table for Terraform state locking
- SES configured if you want email OTP delivery
- SNS SMS permissions/configuration if you want phone OTP delivery

## Sensitive Values To Replace

Before using this in your own account, review and replace these values:

- [terraform/envs/dev/backend.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/envs/dev/backend.tf)
  Replace:
  - `bucket`
  - `key`
  - `dynamodb_table`
  - `region` if needed
- [.gitlab-ci.yml](/C:/Users/shaun/Documents/Terraform-OTP-CICD/.gitlab-ci.yml)
  Provide GitLab CI/CD variables:
  - `AWS_ACCOUNT_ID`
  - `TF_VAR_otp_from_email`
- Any sample phone numbers or email addresses in local test commands

Do not commit:
- real `*.tfstate` files
- real `*.tfvars` files
- AWS credentials
- personal session tokens
- real OTPs

## Local Setup

1. Clone the repository.
2. Configure AWS credentials locally with an IAM user/role that can create the required resources.
3. Review [terraform/envs/dev/backend.tf](/C:/Users/shaun/Documents/Terraform-OTP-CICD/terraform/envs/dev/backend.tf) and replace the backend values with your own bucket and lock table.
4. Verify your sender email in AWS SES if you want email delivery.
5. If SES is still in sandbox, verify the recipient email addresses you will test with.
6. If you want SMS delivery, ensure SNS SMS is enabled for your account and region.

Run locally:

```powershell
terraform -chdir=terraform/envs/dev init
terraform -chdir=terraform/envs/dev plan -var "otp_from_email=your-verified-sender@example.com"
terraform -chdir=terraform/envs/dev apply -var "otp_from_email=your-verified-sender@example.com"
```

Use a sender email that is verified in SES in the same AWS region.

## CI/CD Setup

This repo includes:
- GitLab CI pipeline in [.gitlab-ci.yml](/C:/Users/shaun/Documents/Terraform-OTP-CICD/.gitlab-ci.yml)
- GitHub Actions workflow in [terraform.yml](/C:/Users/shaun/Documents/Terraform-OTP-CICD/.github/workflows/terraform.yml)

### GitLab CI/CD Variables

Required GitLab CI/CD variables:
- `AWS_ACCOUNT_ID`
- `TF_VAR_otp_from_email`

Recommended variable values:
- `AWS_ACCOUNT_ID=<your aws account id>`
- `TF_VAR_otp_from_email=your-verified-sender@example.com`

Notes:
- `TF_VAR_otp_from_email` is read by Terraform automatically and should be stored as a masked CI/CD variable
- The pipeline already checks that `TF_VAR_otp_from_email` exists before apply
- The role ARN is built from `AWS_ACCOUNT_ID`

### GitHub Actions Secrets

Required GitHub repository secrets:
- `AWS_ROLE_ARN`
- `TF_VAR_otp_from_email`

Recommended values:
- `AWS_ROLE_ARN=arn:aws:iam::<your-account-id>:role/<your-github-actions-deploy-role>`
- `TF_VAR_otp_from_email=your-verified-sender@example.com`

GitHub Actions notes:
- The workflow uses AWS OIDC through `aws-actions/configure-aws-credentials`
- The AWS role referenced by `AWS_ROLE_ARN` must trust GitHub's OIDC provider
- `TF_VAR_otp_from_email` is passed as an environment variable so Terraform can read it automatically without printing it in the command
- The workflow validates on pull requests and applies on pushes to `main`

### Secrets Checklist

For GitLab CI/CD:
- `AWS_ACCOUNT_ID`
- `TF_VAR_otp_from_email`

For GitHub Actions:
- `AWS_ROLE_ARN`
- `TF_VAR_otp_from_email`

For both systems, `TF_VAR_otp_from_email` should be a real SES-verified sender email in the same AWS region used by Terraform.

## How To Use The API

Generate an OTP by email:

```bash
curl -X POST "https://<your-api-id>.execute-api.<region>.amazonaws.com/generate-otp" \
  -H "Content-Type: application/json" \
  -d '{"email":"recipient@example.com"}'
```

Generate an OTP by phone:

```bash
curl -X POST "https://<your-api-id>.execute-api.<region>.amazonaws.com/generate-otp" \
  -H "Content-Type: application/json" \
  -d '{"phone_number":"+911234567890"}'
```

Expected generate response:

```json
{
  "message": "OTP generated and sent successfully",
  "session": "<session-token>",
  "username": "recipient@example.com"
}
```

Validate an OTP:

```bash
curl -X POST "https://<your-api-id>.execute-api.<region>.amazonaws.com/validate-otp" \
  -H "Content-Type: application/json" \
  -d '{"username":"recipient@example.com","otp":"123456","session":"<session-token>"}'
```

Important:
- Use the exact same username for generate and validate
- Use the latest session from the latest generate response
- OTPs are valid for 5 minutes

## Email and SMS Behavior

Current behavior:
- OTP emails say how long the OTP is valid
- Successful validation sends a follow-up email saying validation succeeded and access was granted
- That success email includes the approximate access-token validity derived from Cognito

## Common Issues

`{"message":"Not Found"}`
- You called the API root instead of `/generate-otp` or `/validate-otp`

`{"error":"Invalid OTP or Session expired."}`
- The session is old
- The OTP is old
- The username does not match the one used during generation
- A newer OTP was generated and you used the previous one

Email not received:
- The sender email is not verified in SES
- SES is still in sandbox and the recipient email is not verified
- The pipeline did not apply the latest Terraform changes

SMS not received:
- SNS SMS is not fully configured for the account/region
- The phone number format is not E.164

## Public Repo Notes

If you publish this repository:
- replace backend details with your own values
- keep CI/CD variables in GitLab secrets, not in code
- keep GitHub Actions values in GitHub repository secrets, not in code
- do not publish live API URLs if you do not want public traffic hitting your endpoint
- do not publish real test phone numbers, personal emails, OTPs, or session tokens

## Next Improvements

Useful future improvements:
- add a proper `dev.tfvars.example`
- add a `prod` environment
- store backend settings outside committed files
- add CloudWatch logging guidance to the README
- add API examples for Postman or Bruno
