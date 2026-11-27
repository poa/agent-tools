#!/usr/bin/env bash
# merge-json.sh <target> <array key> <layer>...
# Writes <target> as: its current content, then each layer on top (later layers win, objects merge deeply).
# The array under <array key> is joined across all of them in order, without duplicates; "-" for none.
# Writes only when the result differs, and keeps the old file as <target>.bak. A missing layer is skipped.
set -euo pipefail
# Git Bash: a native jq.exe ends lines with CRLF and can't read <(...) paths, so layers are real files
case $OSTYPE in msys* | cygwin*) jq() { command jq "$@" | tr -d '\r'; return "${PIPESTATUS[0]}"; } ;; esac

[[ $# -ge 3 ]] || { echo "Usage: merge-json.sh <target> <array key|-> <layer>..." >&2; exit 2; }
command -v jq >/dev/null || { echo "jq is needed to write $1" >&2; exit 1; }
target=$1 key=$2
shift 2
layers=()
for l; do [[ -f $l ]] && layers+=("$l"); done

base=$target
if [[ ! -f $target ]]; then base=$(mktemp); echo '{}' > "$base"; trap 'rm -f "$base"' EXIT; fi
current=$(jq -c . "$base")
new=$(jq -s --arg k "$key" '
  (reduce .[] as $l ({}; . * $l)) as $m
  | if $k == "-" or all(.[]; has($k) | not) then $m
    else $m + {($k): (reduce ([.[][$k] // []] | add[]) as $p ([]; if any(.[]; . == $p) then . else . + [$p] end))}
    end' "$base" "${layers[@]}")
[[ $(jq -S -c . <<<"$current") != "$(jq -S -c . <<<"$new")" ]] || exit 0
[[ -f $target ]] && cp -p "$target" "$target.bak"
printf '%s\n' "$new" > "$target.tmp" && mv "$target.tmp" "$target"
echo "wrote: $target (layers: ${layers[*]})"
