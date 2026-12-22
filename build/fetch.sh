#!/usr/bin/env bash
# Fetches what fetched.properties pins and puts the files the site serves, each with its license, into a directory for
# site.py --fetched. A shell script, since the shared fetch rule is one.
#
#     fetch.sh DIRECTORY
set -euo pipefail

[ $# = 1 ] || { echo "usage: fetch.sh DIRECTORY" >&2; exit 2; }
here=$(cd "$(dirname "$0")" && pwd)
. "$here/../.github/actions/porelo-fetch/pinned.sh"

pin() { # <key>: its value in fetched.properties
    sed -n "s/^$1=//p" "$here/fetched.properties"
}

taken() { # <name> <directory> <pattern in the package>...: the pinned package's files that match, and its license
    local name=$1 into=$dir/site/$2 url
    shift 2
    url=$(pin "$name.url")
    mkdir -p "$into"
    pinned_fetch "$url" "$(pin "$name.sha256")" "$dir/${url##*/}"
    tar -xzf "$dir/${url##*/}" -C "$into" --strip-components=1 --wildcards package/LICENSE "${@/#/package/}"
    mv "$into/LICENSE" "$into/LICENSE.txt"
}

dir=$1
# Nothing of an earlier pin stays to be served.
rm -rf "${dir:?}/site"
taken mermaid mermaid dist/mermaid.min.js
mv "$dir/site/mermaid/dist/mermaid.min.js" "$dir/site/mermaid/"
rmdir "$dir/site/mermaid/dist"
for font in inter jetbrains-mono; do
    taken "$font" "fonts/$font" wght.css wght-italic.css 'files/*-wght-*.woff2'
done
