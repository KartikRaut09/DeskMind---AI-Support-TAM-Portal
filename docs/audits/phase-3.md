# Phase 3 Audit Report – AWS Deployment (Code Only)

Branch: `phase-3-aws` (branched from `phase-2-cicd` at `baa28b9`)

## 1. Inventory

- Added: `infra/versions.tf`, `infra/variables.tf`, `infra/main.tf`, `infra/outputs.tf`, `infra/terraform.tfvars.example`, `.github/workflows/cd.yml`, `docs/deploy.md`, `docs/audits/phase-3.md`

## 2. Checks & Limitations

- **No cloud resources created**: `terraform apply` was NOT run.
- **Terraform CLI check**: `terraform` is not installed on this machine, so `terraform fmt` and `terraform validate` could not be executed locally; run both in `infra/` before applying.
- **Reference check**: Every variable in `infra/variables.tf` (`aws_region`, `project_name`, `github_repo`, `llm_model`, `llm_base_url`, `db_username`, `db_password`, `monthly_budget_usd`, `alert_email`) is referenced in `infra/versions.tf` or `infra/main.tf`. All 15 resources are referenced by App Runner, IAM policies, outputs, or lifecycle/budget rules.
- **OIDC-only CD**: `.github/workflows/cd.yml` uses `id-token: write` with `aws-actions/configure-aws-credentials@v4` and `role-to-assume: ${{ vars.AWS_DEPLOY_ROLE_ARN }}` — zero static AWS access keys or GitHub secrets.
- **Secret / Account ID check**: Zero account IDs, keys, or passwords committed (regex scan returned 0 matches).
- **Docs alignment**: `docs/deploy.md` matches the actual files (`infra/*.tf`, `infra/terraform.tfvars.example`, `.github/workflows/cd.yml`), variable names, and outputs.
