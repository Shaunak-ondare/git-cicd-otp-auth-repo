variable "function_name" {}
variable "lambda_role_arn" {}
variable "filename" {}

variable "environment_variables" {
  type = map(string)
}