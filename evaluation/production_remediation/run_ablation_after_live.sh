#!/bin/sh
set -eu
# Keep inference single-tenant during the paired experiment.
i=0
while ! test -f evaluation/production_remediation/raw_responses/recovery.jsonl ||
        test "$(wc -l < evaluation/production_remediation/raw_responses/recovery.jsonl)" -lt 5
do
  i=$((i + 1))
  test "$i" -lt 150
  sleep 4
done
exec python3 evaluation/production_remediation/ablation.py
