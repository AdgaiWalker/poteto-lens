#!/bin/bash
# Official construct-A runner. Uses Pi only. thinking=low (effort). Resume-safe.
# $1 = prompt file; writes .out next to it. Exit 2 on failure for supervise.
set -e
f=$(readlink -f "$1"); o="${f%.prompt}.out"
[ -s "$o" ] && exit 0
P=$(cat "$f")
cd /tmp
if timeout 240 pi -p --thinking low --model magpie/opencode-go/deepseek-v4.1-flash "$P" > "$o.tmp" 2>&1; then
  mv "$o.tmp" "$o"; exit 0
fi
# keep .tmp for diagnosis; do not create empty .out
exit 2
