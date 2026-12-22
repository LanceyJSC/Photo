#!/bin/bash
# Builds Frontline Command on a Mac. Usage: ./build_mac.command [all|code|assets|demo|play|package]. Extra words after demo go to the game, for example: demo -FLShow
# all = code + assets + demo. Unreal is looked for in the usual places; set UE to its folder if it lives elsewhere.
set -eo pipefail
cd "$(dirname "$0")"; HERE="$PWD"; PROJ="$HERE/FrontlineCommand.uproject"
if [ -z "$UE" ]; then for d in "/Users/Shared/Epic Games"/UE_5.8* "/Users/Shared/Epic Games"/UE_5.* "$HOME/Epic Games"/UE_5.*; do [ -d "$d/Engine" ] && UE="$d" && break; done; fi
[ -d "$UE/Engine" ] || { echo "Could not find Unreal Engine. Set UE to its folder, for example: UE='/Users/Shared/Epic Games/UE_5.8' ./build_mac.command"; exit 1; }
echo "Using $UE"; ED="$UE/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"; CMD="$UE/Engine/Binaries/Mac/UnrealEditor-Cmd"; [ -x "$CMD" ] || CMD="$ED"; mkdir -p Saved
code() { "$UE/Engine/Build/BatchFiles/Mac/Build.sh" FrontlineCommandEditor Mac Development -Project="$PROJ" -WaitMutex; }
assets() {
  # The full editor (without a picture), not -run=pythonscript: the FBX importer opens a message window for warnings, which crashes a commandlet
  "$CMD" "$PROJ" "-ExecutePythonScript=$HERE/Import/import_assets.py" -unattended -nullrhi -nosound -nosplash -stdout -FullStdOutLogOutput 2>&1 | tee Saved/import.log | grep --line-buffered FLIMPORT || true
  grep -q "FLIMPORT DONE" Saved/import.log || { echo "The asset import had problems. See $HERE/Saved/import.log"; exit 1; }
}
demo() { rm -rf Saved/Demo; "$ED" "$PROJ" -game -windowed -ResX=1440 -ResY=900 -FLDemo -log "${@:2}"; ls Saved/Demo; }
play() { "$ED" "$PROJ" -game -windowed -ResX=1440 -ResY=900; }
package() { "$UE/Engine/Build/BatchFiles/RunUAT.sh" BuildCookRun -project="$PROJ" -platform=Mac -clientconfig=Shipping -build -cook -stage -pak -archive -archivedirectory="$HERE/Packaged" -nop4 -utf8output; }
case "${1:-all}" in all) code; assets; demo;; code|assets|demo|play|package) "$1" "$@";; *) echo "Unknown step: $1"; exit 1;; esac
