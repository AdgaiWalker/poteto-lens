#!/bin/bash
# $1 = prompt file; writes .out next to it. Uses Pi only.
f=$(readlink -f "$1"); o="${f%.prompt}.out"; [ -s "$o" ] && exit 0
P=$(cat "$f"); cd /tmp && timeout 180 pi -p --model magpie/opencode-go/deepseek-v4.1-flash "$P" > "$o.tmp" 2>&1 && mv "$o.tmp" "$o"
