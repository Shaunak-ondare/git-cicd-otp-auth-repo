resource "aws_apigatewayv2_api" "api" {
  name          = "otp-api"
  protocol_type = "HTTP"
}

# Generate OTP Integration
resource "aws_apigatewayv2_integration" "generate" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = var.generate_lambda_invoke_arn
  payload_format_version = "2.0"
}

# Validate OTP Integration
resource "aws_apigatewayv2_integration" "validate" {
  api_id                 = aws_apigatewayv2_api.api.id
  integration_type       = "AWS_PROXY"
  integration_uri        = var.validate_lambda_invoke_arn
  payload_format_version = "2.0"
}

# Routes
resource "aws_apigatewayv2_route" "generate" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "POST /generate-otp"
  target    = "integrations/${aws_apigatewayv2_integration.generate.id}"
}

resource "aws_apigatewayv2_route" "validate" {
  api_id    = aws_apigatewayv2_api.api.id
  route_key = "POST /validate-otp"
  target    = "integrations/${aws_apigatewayv2_integration.validate.id}"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.api.id
  name        = "$default"
  auto_deploy = true
}