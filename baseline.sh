#!/usr/bin/env bash
# Run the evaluation package you are authorized to use. Preserve its original agent.
set -euo pipefail
: "${GOOGLE_CLOUD_PROJECT:?Set the intended Google Cloud project}"
: "${EVAL_WORKSPACE:?Path to a private workspace with eval.py and agent.py}"
test "$(gcloud config get-value project 2>/dev/null)" = "$GOOGLE_CLOUD_PROJECT" || {
  echo 'The active project does not match GOOGLE_CLOUD_PROJECT.' >&2
  exit 2
}
export GOOGLE_GENAI_USE_VERTEXAI=TRUE GOOGLE_CLOUD_LOCATION="${GOOGLE_CLOUD_LOCATION:-global}"
cd "$EVAL_WORKSPACE"
test -f eval.py && test -f agent.py || exit 2
umask 077
mkdir -p runs
python -u eval.py 2>&1 | tee "runs/baseline-$(date -u +%Y%m%dT%H%M%SZ).log"
