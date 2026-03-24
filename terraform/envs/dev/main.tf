module "dynamodb" {
  source     = "../../modules/dynamodb"
  table_name = "otp-table-dev"
}

module "iam" {
  source = "../../modules/iam"
}

data "archive_file" "generate_zip" {
  type        = "zip"
  source_file = "${path.module}/../../../lambda/generate/index.py"
  output_path = "${path.module}/../../../lambda/generate.zip"
}

data "archive_file" "validate_zip" {
  type        = "zip"
  source_file = "${path.module}/../../../lambda/validate/index.py"
  output_path = "${path.module}/../../../lambda/validate.zip"
}

data "archive_file" "triggers_zip" {
  type        = "zip"
  source_file = "${path.module}/../../../lambda/cognito_triggers/index.py"
  output_path = "${path.module}/../../../lambda/cognito_triggers.zip"
}

resource "aws_sns_topic" "otp" {
  name = "otp-topic-dev"
}

module "lambda_triggers" {
  source              = "../../modules/lambda"
  function_name       = "cognito-triggers-dev"
  lambda_role_arn     = module.iam.lambda_role_arn
  filename            = data.archive_file.triggers_zip.output_path

  environment_variables = {
    TABLE_NAME    = module.dynamodb.table_name
    SNS_TOPIC_ARN = aws_sns_topic.otp.arn
    OTP_FROM_EMAIL = var.otp_from_email
  }
}

module "cognito" {
  source                     = "../../modules/cognito"
  user_pool_name             = "otp-user-pool-dev"
  cognito_trigger_lambda_arn = module.lambda_triggers.lambda_arn
}

module "lambda_generate" {
  source              = "../../modules/lambda"
  function_name       = "generate-otp-dev"
  lambda_role_arn     = module.iam.lambda_role_arn
  filename            = data.archive_file.generate_zip.output_path

  environment_variables = {
    USER_POOL_ID        = module.cognito.user_pool_id
    USER_POOL_CLIENT_ID = module.cognito.user_pool_client_id
  }
}

module "lambda_validate" {
  source              = "../../modules/lambda"
  function_name       = "validate-otp-dev"
  lambda_role_arn     = module.iam.lambda_role_arn
  filename            = data.archive_file.validate_zip.output_path

  environment_variables = {
    USER_POOL_ID        = module.cognito.user_pool_id
    USER_POOL_CLIENT_ID = module.cognito.user_pool_client_id
    OTP_FROM_EMAIL      = var.otp_from_email
  }
}

module "api" {
  source                      = "../../modules/api_gateway"
  generate_lambda_invoke_arn  = module.lambda_generate.lambda_invoke_arn
  validate_lambda_invoke_arn  = module.lambda_validate.lambda_invoke_arn
}
