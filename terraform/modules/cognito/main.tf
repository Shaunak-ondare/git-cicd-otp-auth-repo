resource "aws_cognito_user_pool" "pool" {
  name = var.user_pool_name

  lambda_config {
    define_auth_challenge          = var.cognito_trigger_lambda_arn
    create_auth_challenge          = var.cognito_trigger_lambda_arn
    verify_auth_challenge_response = var.cognito_trigger_lambda_arn
  }
}

resource "aws_lambda_permission" "cognito_trigger" {
  statement_id  = "AllowExecutionFromCognito"
  action        = "lambda:InvokeFunction"
  function_name = var.cognito_trigger_lambda_arn
  principal     = "cognito-idp.amazonaws.com"
  source_arn    = aws_cognito_user_pool.pool.arn
}

resource "aws_cognito_user_pool_client" "client" {
  name         = "otp-client"
  user_pool_id = aws_cognito_user_pool.pool.id

  explicit_auth_flows = [
    "ALLOW_CUSTOM_AUTH",
    "ALLOW_REFRESH_TOKEN_AUTH"
  ]
}