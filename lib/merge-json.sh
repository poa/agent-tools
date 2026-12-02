#!/usr/bin/env bash
# merge-json.sh [-d|--diff [--ref <file>]...] <target> <array key> <layer>...
# Writes <target> as: its current content, then each layer on top (later layers win, objects merge deeply).
# The array under <array key> is joined across all of them in order, without duplicates; "-" for none.
# Writes only when the result differs, keeps the old file as <target>.bak, and prints each live value it overwrote.
# A missing layer is skipped.
# --diff writes nothing. It prints, per key (or <array key> item):
#   live-only  <target> has it, no layer does: copy it into a layer by hand, or leave it machine-only
#   differs    a layer sets another value: the next write replaces the live value
#   repo-only  a layer has it, <target> doesn't: the next write adds it
# --ref <file>: a layer the agent applies at runtime, not written into <target> (Claude Code's --settings file).
#   It counts for live-only and differs, never for repo-only. Only with --diff.
set -euo pipefail
# Git Bash: a native jq.exe ends lines with CRLF and can't read <(...) paths, so layers are real files
case $OSTYPE in msys* | cygwin*) jq() { command jq "$@" | tr -d '\r'; return "${PIPESTATUS[0]}"; } ;; esac

diff=0 refs=()
while [[ ${1:-} == -d || ${1:-} == --diff || ${1:-} == --ref ]]; do
  if [[ $1 == -d || $1 == --diff ]]; then diff=1; shift; else [[ -f ${2:-} ]] && refs+=("$2"); shift 2; fi
done
[[ $# -ge 3 ]] || { echo "Usage: merge-json.sh [-d|--diff [--ref <file>]...] <target> <array key|-> <layer>..." >&2; exit 2; }
command -v jq >/dev/null || { echo "jq is needed to write $1" >&2; exit 1; }
target=$1 key=$2
shift 2
layers=()
for l; do [[ -f $l ]] && layers+=("$l"); done

# merged($k): the input array of objects merged in order, with the arrays under $k joined
merge='def merged($k): (reduce .[] as $l ({}; . * $l)) as $m
  | if $k == "-" or all(.[]; has($k) | not) then $m
    else $m + {($k): (reduce ([.[][$k] // []] | add[]) as $p ([]; if any(.[]; . == $p) then . else . + [$p] end))}
    end;'
# Input: target, $nref ref files, then the layers. Prints one line per difference (see --diff above).
compare='
  def leaves($p): if type == "object" and length > 0 then (to_entries[] as $e | $e.value | leaves($p + [$e.key])) else [$p, .] end;
  def show: map(if type == "number" then "[\(.)]" else ".\(.)" end) | join("");
  def lmap: [leaves([])] | map({key: (.[0] | tojson), value: .[1]}) | from_entries;
  .[0] as $live | (.[1:] | merged($k)) as $all | (.[1 + $nref:] | merged($k)) as $written
  | ($all | lmap) as $a | ($live | lmap) as $l
  | ($live | leaves([]) | . as [$p, $v]
      | if $p == [$k] and ($v | type) == "array" then ($v - ($all[$k] // []))[] | "live-only  \($p | show) item \(tojson)"
        elif ($a | has($p | tojson)) | not then "live-only  \($p | show) = \($v | tojson)"
        elif $a[$p | tojson] != $v then "differs    \($p | show): live \($v | tojson), repo \($a[$p | tojson] | tojson)"
        else empty end),
    ($written | leaves([]) | . as [$p, $v]
      | if $p == [$k] and ($v | type) == "array" then ($v - ($live[$k] // []))[] | "repo-only  \($p | show) item \(tojson)"
        elif ($l | has($p | tojson)) | not then "repo-only  \($p | show) = \($v | tojson)"
        else empty end)'
# compare_files <ref count> <file>...
compare_files() { local n=$1; shift; jq -r -s --arg k "$key" --argjson nref "$n" "$merge$compare" "$@"; }

if [[ $diff = 1 ]]; then
  [[ -f $target ]] || { echo "no file: $target (the next write creates it)"; exit 0; }
  all=("${refs[@]}" "${layers[@]}")
  out=$(compare_files "${#refs[@]}" "$target" "${all[@]}")
  if [[ -n $out ]]; then printf '%s\n%s\n' "$target (layers: ${all[*]:-none})" "$out"; else echo "no differences: $target"; fi
  exit 0
fi

base=$target overwritten=''
if [[ ! -f $target ]]; then base=$(mktemp); echo '{}' > "$base"; trap 'rm -f "$base"' EXIT; fi
current=$(jq -c . "$base")
new=$(jq -s --arg k "$key" "$merge"' merged($k)' "$base" "${layers[@]}")
[[ $(jq -S -c . <<<"$current") != "$(jq -S -c . <<<"$new")" ]] || exit 0
if [[ -f $target ]]; then
  overwritten=$(compare_files 0 "$target" "${layers[@]}" | sed -n 's/^differs    /overwrote  /p')
  cp -p "$target" "$target.bak"
fi
printf '%s\n' "$new" > "$target.tmp" && mv "$target.tmp" "$target"
echo "wrote: $target (layers: ${layers[*]})"
[[ -z $overwritten ]] || printf '%s\nprevious file: %s.bak\n' "$overwritten" "$target"
