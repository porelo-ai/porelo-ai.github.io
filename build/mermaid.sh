#!/usr/bin/env bash
# Fetches the pinned Mermaid (mermaid.properties) and puts its script and its license into a directory, for
# site.py --mermaid. A shell script, since the shared fetch rule is one.
#
#     mermaid.sh DIRECTORY
set -euo pipefail

[ $# = 1 ] || { echo "usage: mermaid.sh DIRECTORY" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../.github/actions/porelo-fetch/pinned.sh"

pin() { # <key>: its value in mermaid.properties
    sed -n "s/^$1=//p" "$here/mermaid.properties"
}
url=$(pin url)
mkdir -p "$1"
pinned_fetch "$url" "$(pin sha256)" "$1/${url##*/}"
tar -xzf "$1/${url##*/}" -C "$1" --strip-components=1 package/LICENSE
tar -xzf "$1/${url##*/}" -C "$1" --strip-components=2 package/dist/mermaid.min.js
