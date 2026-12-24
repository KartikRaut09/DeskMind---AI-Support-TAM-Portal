# AWS Deployment Guide

DeskMind deploys as a single containerized FastAPI service on **AWS App Runner** backed by **RDS PostgreSQL (`db.t4g.micro`)**, **Amazon ECR**, **Secrets Manager**, **CloudWatch Logs**, and an **AWS Budget** alert.

## Why App Runner instead of ECS Fargate?

ECS Fargate requires an Application Load Balancer (~$16–$22/month fixed) plus task/NAT setup for HTTPS ingress. App Runner provides managed HTTPS, auto-deployment from ECR, and native `/health` checks with lower fixed overhead for a low-traffic demo service.

## Estimated Monthly Cost (us-east-1, single low-traffic demo)

| Service | Sizing | Est. Monthly Cost |
| --- | --- | ---: |
| AWS App Runner | 0.25 vCPU / 0.5 GB RAM (mostly idle) | ~$3–$8 |
| RDS PostgreSQL | `db.t4g.micro`, 20 GB `gp3` (free-tier eligible first 12 mo) | $0 free tier (~$15 after) |
| ECR | < 2 GB (lifecycle keeps last 5 images) | <$0.20 |
| Secrets Manager | 2 secrets | ~$0.80 |
| CloudWatch Logs | 14-day retention | <$0.50 |
| **Total (free-tier account)** | | **~$5–$10/month** |

> Estimates depend on actual traffic, region, and AWS free-tier eligibility. Set the budget alarm first.

## One-Time Setup (run manually — do not let agents apply)

1. Copy `infra/terraform.tfvars.example` to `infra/terraform.tfvars` and fill in `github_repo` and `alert_email`.
2. Export the database password securely (never commit it):
   ```bash
   export TF_VAR_db_password="your-strong-password"
   ```
3. Initialize, inspect, and apply Terraform:
   ```bash
   cd infra
   terraform init
   terraform fmt -check
   terraform validate
   terraform plan
   terraform apply
   ```
4. Store your LLM API key in Secrets Manager (using the `llm_secret_arn` output):
   ```bash
   aws secretsmanager put-secret-value \
     --secret-id "$(terraform output -raw llm_secret_arn)" \
     --secret-string "YOUR_LLM_API_KEY"
   ```
5. Push the initial Docker image to ECR before App Runner starts cleanly, then configure GitHub Actions repository variables (not secrets — OIDC uses no long-lived keys):
   - `AWS_REGION`
   - `AWS_DEPLOY_ROLE_ARN` (`terraform output -raw github_deploy_role_arn`)
   - `ECR_REPOSITORY` (`deskmind-api`)
   - `APPRUNNER_SERVICE_ARN` (`terraform output -raw apprunner_service_arn`)
   - `SERVICE_URL` (`terraform output -raw apprunner_service_url`)

## Deployment

Merging to `main` triggers [`.github/workflows/cd.yml`](../.github/workflows/cd.yml), which authenticates via GitHub OIDC, builds and pushes the image to ECR, triggers an App Runner deployment, and smoke-tests `GET /health`.

## Teardown

Destroy all resources when not demoing to stop billing:

```bash
cd infra
terraform destroy
```

Note: `force_delete = true`, `recovery_window_in_days = 0`, and `skip_final_snapshot = true` are set so teardown removes ECR, secrets, and RDS cleanly without leftover billing. Do not keep `skip_final_snapshot = true` for production data.
