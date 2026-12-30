#!/bin/sh
# Makes ../flex_reference.blood from what a browser measures. Run it here with the path of Edge or Chrome:
#   sh make.sh "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
# The page needs no network. A new browser version may place a tree differently, so look at the diff.
set -eu
page="file:///$(cygpath -m "$PWD/flex.html" 2>/dev/null || echo "$PWD/flex.html")"
profile=$(mktemp -d)
trap 'rm -rf "$profile"' EXIT
"$1" --headless=new --disable-gpu --no-first-run --disable-background-networking --disable-component-update \
    --user-data-dir="$(cygpath -m "$profile" 2>/dev/null || echo "$profile")" --dump-dom "$page" > "$profile/page.txt"
{
    echo '/// 320 random flex trees and where a browser puts their boxes. `reference/make.sh` writes this file.'
    echo 'namespace gui_check'
    echo
    echo '/// One box a line, parents before their children. `reference/flex.html` says what the columns are.'
    echo 'pub const FLEX: str = """'
    sed 's/.*BEGIN//' "$profile/page.txt" | grep '^[0-9] [LRC] '
    echo '"""'
} > ../flex_reference.blood
