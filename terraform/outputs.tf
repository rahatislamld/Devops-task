output "app_url" {
  value = "http://${aws_instance.app.public_ip}"
}

output "github_variables" {
  description = "Set these as repository variables in GitHub."
  value = {
    AWS_ROLE_ARN    = aws_iam_role.github.arn
    AWS_REGION      = var.region
    ECR_REPOSITORY  = aws_ecr_repository.app.name
    EC2_INSTANCE_ID = aws_instance.app.id
  }
}
