# devops-task (Steps 1 and 2, Python FastAPI)

## Run
    VERSION=1.0.0 docker compose up --build -d
    curl localhost:8080/ ; curl localhost:8080/health ; curl localhost:8080/metrics

## Test
    python3.13 -m venv .venv && . .venv/bin/activate
    pip install --require-hashes -r requirements-dev.txt
    ruff check . && pytest --cov

To change dependencies, edit `requirements*.in` and regenerate both lock files:

    uv pip compile --universal --generate-hashes --python-version 3.13 requirements.in -o requirements.txt
    uv pip compile --universal --generate-hashes --python-version 3.13 requirements-dev.in -o requirements-dev.txt

## Configuration
| Variable | Default |
|---|---|
| PORT | 8080 |
| LOG_LEVEL | info |
| APP_ENV | development |
| APP_VERSION | set by the image build |
| SHUTDOWN_TIMEOUT | 8 (seconds) |
| ENABLE_DEBUG_ENDPOINTS | false (adds /debug/error for alert testing) |

## Image
Final size: **TODO** (`docker images devops-task`).
Pin base images by digest: run `docker buildx imagetools inspect <image>` and append
`@sha256:...` in the Dockerfile.

## CI/CD
- Pull request (`ci.yml`): ruff, tests with a 70% coverage floor, hadolint,
  shellcheck, image build and Trivy scan (fails on CRITICAL).
- Push to main (`release.yml`): the same gates, multi-arch build to ECR, deploy over SSM.
- Tags: `<VERSION>.<run number>` and `sha-<commit>`. No `latest`.

### Required GitHub variables (no secrets)
Set these as **repository** variables (Settings, Secrets and variables, Actions).

| Variable | Meaning |
|---|---|
| AWS_ROLE_ARN | Role assumed through GitHub OIDC |
| AWS_REGION | Region |
| ECR_REPOSITORY | Repository name |
| EC2_INSTANCE_ID | Deploy target |

Publish and deploy are skipped until AWS_ROLE_ARN is set.

### What Terraform (Step 3) must provide
- OIDC trust restricted to `repo:<owner>/<repo>:environment:production`. Limit that
  environment to the `main` branch in GitHub.
- CI role: ECR push; `ssm:SendCommand` on this instance and `AWS-RunShellScript`;
  `ssm:GetCommandInvocation`.
- Instance: Docker, AWS CLI, curl, SSM agent; ECR pull and CloudWatch Logs permissions;
  `/etc/app/deploy.env` with LOG_GROUP and AWS_REGION.

## Deploy and rollback
The new image is pulled, started and checked on `/health` and on its reported version.
On failure the previous image is restarted and the job fails. Replacing one container
causes a few seconds of downtime; a load balancer with blue/green would remove it.

## Design notes
- Alpine, not distroless: the Python version is pinned exactly and matches CI. Distroless would
  drop the shell but ties the Python version to its Debian release.
- One Uvicorn worker per container, because metrics are held in process memory. Scale with replicas.
- On SIGTERM, Uvicorn stops accepting connections and finishes in-flight requests. For
  Kubernetes, add a short preStop sleep so endpoints are removed first.
