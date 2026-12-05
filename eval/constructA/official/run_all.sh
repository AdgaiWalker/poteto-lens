#!/bin/bash
set -e
cd /workspace/poteto-lens-work/repo
LOG=eval/constructA/official/logs/run.log
FAIL=0
# list prompts missing .out
list() {
  for d in baseline rules; do
    for p in eval/constructA/official/$d/*.prompt; do
      o="${p%.prompt}.out"
      [ -s "$o" ] || echo "$p"
    done
  done
}
while true; do
  mapfile -t NEED < <(list)
  echo "$(date -R) remaining ${#NEED[@]}" | tee -a "$LOG"
  [ ${#NEED[@]} -eq 0 ] && break
  # run up to 2 at a time via xargs; collect failures
  printf '%s\n' "${NEED[@]}" | xargs -P2 -n1 -r bash -c '
    eval/constructA/run_pi_official.sh "$1"
    ec=$?
    if [ $ec -ne 0 ]; then echo FAIL "$1" >> eval/constructA/official/logs/failures.log; exit $ec; fi
    echo OK "$1" >> eval/constructA/official/logs/ok.log
  ' _
  # if any failures, backoff and count consecutive rounds that made no progress
  BEFORE=${#NEED[@]}
  mapfile -t NEED2 < <(list)
  AFTER=${#NEED2[@]}
  if [ "$AFTER" -ge "$BEFORE" ]; then
    FAIL=$((FAIL+1))
    echo "$(date -R) no progress FAIL=$FAIL" | tee -a "$LOG"
    if [ "$FAIL" -ge 2 ]; then echo "STOP consecutive no-progress 2" | tee -a "$LOG"; exit 2; fi
    sleep 60
  else
    FAIL=0
  fi
done
echo "$(date -R) DONE" | tee -a "$LOG"
