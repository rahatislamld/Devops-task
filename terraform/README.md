# Terraform (Step 3)
Run from the repository root. Needs Terraform 1.15+ and `aws login`.

## 1. State bucket (once)
    terraform -chdir=terraform/bootstrap init
    terraform -chdir=terraform/bootstrap apply

## 2. Production
    BUCKET=$(terraform -chdir=terraform/bootstrap output -raw state_bucket)
    terraform -chdir=terraform init -backend-config=envs/production.s3.tfbackend -backend-config="bucket=$BUCKET"
    terraform -chdir=terraform plan -var-file=envs/production.tfvars -out=production.tfplan
    terraform -chdir=terraform apply production.tfplan

## 3. Connect GitHub
Copy the `github_variables` output into Settings, Secrets and variables, Actions, Variables.
Create the `production` environment and restrict it to `main`.

## Staging
Use the staging files, and add `-reconfigure` to `init` when switching. Apply production
first: it owns the account's GitHub OIDC provider. The release workflow deploys production only.

## Destroy
Destroy staging first (if created), then production, then the bucket.

    terraform -chdir=terraform destroy -var-file=envs/production.tfvars
    terraform -chdir=terraform/bootstrap destroy

## Decisions and limits
- Default VPC, port 80 only, no SSH. Plain HTTP: production needs a domain and TLS.
- S3 native state locking, so no DynamoDB table.
- The bootstrap state is local; keep it until teardown and never commit it.
- `AmazonSSMManagedInstanceCore` is AWS's managed policy, broader than a hand-written one.
- Editing `deploy.sh` changes user data, so Terraform will stop and start the instance.
