#!/bin/bash
# build.sh <folder> [compiler options]: compiles the battle film code against the stand-in for Unreal
set -e; cd "$(dirname "$0")"; HERE="$PWD"; S="$HERE/../../Unreal/Source/FrontlineCommand"; C="$HERE/../../Unreal/Content"; T="$1"; shift; mkdir -p "$T/Rules"
cp "$S"/FL{Assets,Rig,Fight,Order,Units,Battle,Fx,Doom,Land,Replay}.h "$S"/FL{Rig,Fight,Order,Battle,Fx,Doom,Land,Replay}.cpp "$T"; for X in Director Men; do [ -f "$S/FL$X.h" ] && cp "$S/FL$X.h" "$S/FL$X.cpp" "$T"; done; cp "$S"/Rules/* "$T/Rules"; cp ../fights/unreal_standin.h battle.cpp "$T"
for f in "$T"/FL*; do sed -E -e '/#include "(FL|Rules)/!{/#include "/d;}' -e '/generated\.h/d' -e 's/GENERATED_BODY\(\)/typedef AActor Super;/' "$f" > "$T/x"; { [[ $f == *.h ]] && echo '#pragma once'; echo '#include "unreal_standin.h"'; cat "$T/x"; } > "$f"; done
cd "$T"; echo "#define CONTENT L\"$C\"" > where.h; echo "#define CONTENT_A \"$C\"" >> where.h; ls FL*.cpp battle.cpp Rules/FLRules.cpp | xargs -P4 -I{} ${CXX:-g++} -std=c++20 -w -c "$@" -include where.h -I"$T" {}; ${CXX:-g++} "$@" "$T"/*.o -o "$T/battle"
