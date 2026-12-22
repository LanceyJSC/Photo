#!/bin/bash
# Compiles the real fight code against small stand-ins for Unreal and plays every unit type against every other.
# Fails on a crash, a bad number or a camera under the ground. Keep one with: run.sh keep <folder>
set -e; cd "$(dirname "$0")"; HERE="$PWD"; S="$HERE/../../Unreal/Source/FrontlineCommand"; C="$HERE/../../Unreal/Content"; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; mkdir -p "$T/Rules"
cp "$S"/FL{Assets,Rig,Fight,Units}.h "$S"/FL{Rig,Fight}.cpp "$T"; cp "$S"/Rules/* "$T/Rules"; cp unreal_standin.h fights.cpp "$T"
for f in "$T"/FL*; do sed -E -e '/#include "(FL|Rules)/!{/#include/d;}' -e '/generated\.h/d' -e 's/GENERATED_BODY\(\)/typedef AActor Super;/' "$f" > "$T/x"; { [[ $f == *.h ]] && echo '#pragma once'; echo '#include "unreal_standin.h"'; cat "$T/x"; } > "$f"; done
# Apple's address checker freezes at start-up on macOS 26, so a Mac only looks for undefined behaviour
[ "$(uname)" = Darwin ] && SAN="${SAN--fsanitize=undefined}"
${CXX:-g++} -std=c++20 -O1 -w ${SAN--fsanitize=address,undefined} -DCONTENT="L\"$C\"" -DCONTENT_A="\"$C\"" -I"$T" "$T/fights.cpp" "$T/FLFight.cpp" "$T/FLRig.cpp" "$T/Rules/FLRules.cpp" -o "$T/fights"
[ "$1" = keep ] && { cp "$T/fights" "$2/fights"; exit; }
U=$(grep -oE '^\{"[a-z0-9]+",ENation::\w+,EType::(Tank|Artillery|Fighter|Bomber|Infantry)' "$T/Rules/FLCards.inl" | cut -d'"' -f2 | awk 'NR%2==1'); i=0
for a in $U; do for b in $U HQ_ru; do i=$((i+1)); echo "$a $b $((i%2)) $((i%7==0)) $((i%3>0)) $((i%5==0)) $((i%4==0)) $((i%3==0)) $i 1 3 5 7"; done; done > "$T/cases"
export ASAN_OPTIONS=detect_leaks=0; xargs -P4 -L1 "$T/fights" < "$T/cases" 2> "$T/said" >/dev/null || true; grep -aE "NOT FINITE|camera low|ERROR|runtime error|no card" "$T/said" > "$T/bad" || true
N=$(grep -acE " vs .*: [0-9.]+ s" "$T/said" || true); [ "$N" = "$i" ] && [ "$i" -gt 0 ] || echo "only $N of $i fights finished" >> "$T/bad"
[ -s "$T/bad" ] && { sort "$T/bad" | uniq -c | head; exit 1; }; echo "OK: $i fights"
