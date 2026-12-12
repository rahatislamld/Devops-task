#!/usr/bin/env bash
# Runs on the GitHub runner: sends deploy.sh to the instance and waits for it.
set -euo pipefail
: "${INSTANCE_ID:?}" "${REPOSITORY:?}" "${VERSION:?}" "${AWS_REGION:?}"

account=$(aws sts get-caller-identity --query Account --output text)
image="${account}.dkr.ecr.${AWS_REGION}.amazonaws.com/${REPOSITORY}:${VERSION}"
script=$(base64 -w0 "$(dirname "$0")/deploy.sh")
params=$(jq -nc --arg s "$script" --arg i "$image" --arg v "$VERSION" \
  '{commands: ["echo \($s) | base64 -d > /tmp/deploy.sh", "bash /tmp/deploy.sh \($i) \($v)"]}')

id=$(aws ssm send-command --instance-ids "$INSTANCE_ID" \
  --document-name AWS-RunShellScript --parameters "$params" \
  --query Command.CommandId --output text)

status=Pending
for _ in $(seq 60); do
  sleep 5
  status=$(aws ssm get-command-invocation --command-id "$id" --instance-id "$INSTANCE_ID" \
    --query Status --output text 2>/dev/null || echo Pending)
  case "$status" in Pending | InProgress | Delayed) ;; *) break ;; esac
done

aws ssm get-command-invocation --command-id "$id" --instance-id "$INSTANCE_ID" \
  --query '[StandardOutputContent, StandardErrorContent]' --output text
echo "SSM status: $status"
[[ "$status" == Success ]]
