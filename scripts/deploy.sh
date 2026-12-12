#!/usr/bin/env bash
# Runs on the EC2 instance (as root via SSM): deploy, smoke test, roll back.
# Usage: deploy.sh <image:tag> <expected-version>
# Optional host settings in /etc/app/deploy.env: HOST_PORT, LOG_GROUP, AWS_REGION
set -euo pipefail

image=${1:?image required}
expected=${2:?version required}
name=${APP_NAME:-app}
# shellcheck disable=SC1090,SC1091
[[ -f ${DEPLOY_ENV:-/etc/app/deploy.env} ]] && source "${DEPLOY_ENV:-/etc/app/deploy.env}"
port=${HOST_PORT:-80}

start() {
  local args=(-d --name "$name" --restart unless-stopped -p "${port}:8080"
    -e APP_ENV="${APP_ENV:-production}" -e LOG_LEVEL="${LOG_LEVEL:-info}"
    --read-only --cap-drop ALL --security-opt no-new-privileges
    --memory 128m --cpus 0.5)
  if [[ -n ${LOG_GROUP:-} ]]; then
    args+=(--log-driver awslogs --log-opt "awslogs-group=${LOG_GROUP}"
      --log-opt "awslogs-region=${AWS_REGION:?}")
  fi
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker run "${args[@]}" "$1" >/dev/null
}

smoke() {
  for _ in $(seq "${RETRIES:-15}"); do
    if curl -fsS -m 2 "http://127.0.0.1:${port}/health" >/dev/null &&
      curl -fsS -m 2 "http://127.0.0.1:${port}/" | grep -qF "\"version\":\"$1\""; then
      return 0
    fi
    sleep "${INTERVAL:-2}"
  done
  return 1
}

if [[ $image == *.dkr.ecr.*.amazonaws.com/* ]]; then
  region=$(cut -d. -f4 <<<"$image")
  aws ecr get-login-password --region "$region" |
    docker login -u AWS --password-stdin "${image%%/*}"
fi
# Pull first, so a bad tag never takes down the running container.
docker pull "$image"
previous=$(docker inspect -f '{{.Config.Image}}' "$name" 2>/dev/null || true)

if start "$image" && smoke "$expected"; then
  echo "Deployed $image"
  exit 0
fi

echo "Deploy of $image failed" >&2
docker logs --tail 50 "$name" >&2 || true
if [[ -z $previous ]]; then
  echo "No previous image to roll back to" >&2
  exit 1
fi
if start "$previous" && smoke "${previous##*:}"; then
  echo "Rolled back to $previous" >&2
  exit 1
fi
echo "ROLLBACK FAILED: manual action required" >&2
exit 2
