#!/bin/sh
# Really takes the graphics card away from a test, several times, and shows what the engine makes of it.
# Read README.md beside this file first. From the workspace root:
#
#     sh engine/platform/lose/lose.sh [ARGUMENTS FOR blood test]
set -e
cd "$(dirname "$0")/../../.."
command -v clang > /dev/null || { echo "lose.sh: this needs clang, which comes with LLVM for Windows, and the Windows SDK" >&2; exit 2; }
out=$(mktemp -d)
trap 'rm -f "$out"/lose.dll "$out"/lose.lib "$out"/lose.exp; rmdir "$out"' EXIT
clang -O2 -Wall -shared -o "$out/lose.dll" engine/platform/lose/lose.c -ld3d12 -ldxgi
began=$(date '+%Y-%m-%dT%H:%M:%S')
result=0
# The test needs a path that Windows understands. The cache of verdicts would skip a run that passed before.
LOSE_DLL=$(cygpath -m "$out/lose.dll") BLOOD_NO_VERDICT_CACHE=1 blood "$@" test engine/platform -k "really lost" --show-output || result=$?
# These losses never reach the driver, so its log must stay as it was.
powershell -NoProfile -Command "\$e = @(Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='nvlddmkm','Display','amdkmdag','igfx'; StartTime=[datetime]'$began'} -ErrorAction SilentlyContinue); 'lines in the log of the graphics driver since ${began}: ' + \$e.Count; \$e | Select-Object TimeCreated, ProviderName, Id | Format-Table -AutoSize"
exit $result
