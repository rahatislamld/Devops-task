terraform {
  required_version = ">= 1.15" # `aws login` credentials work with the S3 backend
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.23"
    }
  }
  backend "s3" {} # settings come from envs/*.s3.tfbackend
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      Project     = "devops-task"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}
