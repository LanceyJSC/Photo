#!/bin/bash
# Plays whole matches, computer against computer, and shows the battle film of each without drawing it: run.sh [how many matches]
# Fails if the forces on the field ever disagree with the cards, a film never ends, or a second showing differs from the first.
cd "$(dirname "$0")"; N=${1:-40}; T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT; [ "$(uname)" = Darwin ] && export CXX=clang++
./build.sh "$T" -O2 || exit 1; Q=$(((N+3)/4)); for i in 0 1 2 3; do "$T/battle" check $((i*Q)) $Q > "$T/said$i" & done; wait; cat "$T"/said*; grep -q BAD "$T"/said* && exit 1; [ $(grep -c "^matches" "$T"/said* | cut -d: -f2 | paste -sd+ - | bc) = 4 ] && echo OK || exit 1
