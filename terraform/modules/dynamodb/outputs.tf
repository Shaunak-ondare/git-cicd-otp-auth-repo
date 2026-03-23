output "table_name" {
  value = aws_dynamodb_table.otp.name
}

output "table_arn" {
  value = aws_dynamodb_table.otp.arn
}