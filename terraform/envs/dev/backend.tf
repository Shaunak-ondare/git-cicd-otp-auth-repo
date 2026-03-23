terraform {
  backend "s3" {
    bucket         = "git-ci-otp-auth-bucket-21"
    key            = "dev/terraform.tfstate"
    region         = "ap-south-1"
    dynamodb_table = "terraform-locks"
    encrypt        = true
  }
}
