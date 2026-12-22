#!/bin/sh
# Checks the C++ rules against the browser game's rules. Needs node and g++.
# Contraction is off because Apple chips otherwise round sums differently from JavaScript.
set -e; cd "$(dirname "$0")"; T=$(mktemp -d)
g++ -std=c++20 -O2 -ffp-contract=off -Wall -Wextra -Wshadow -Wno-missing-field-initializers -fno-exceptions -fno-rtti ${SAN:+-fsanitize=address,undefined} parity.cpp ../Unreal/Source/FrontlineCommand/Rules/FLRules.cpp -o "$T/p"
node parity.js > "$T/log"; "$T/p" < "$T/log"
