#!/bin/bash
# Gets Porelo Control Tower for a Mac with Apple silicon: downloads the newest build, checks it and opens its disk
# image. It installs nothing itself, needs no administrator and changes no setting. The site serves it:
#
#     curl -fsSL https://porelo-ai.github.io/install-mac.sh | bash
#
# For the bash 3.2 macOS has. All of it is in functions, called on the last line, so a download cut off runs nothing.

say() {
    printf '%s\n' "$*"
}

stop() {
    printf '%s\n' "$*" >&2
    exit 1
}

get() { # <curl option>... <address>
    curl -fL --proto '=https' --proto-redir '=https' --connect-timeout 30 --retry 3 "$@"
}

# What was downloaded and has not passed every check yet goes when the script ends, however it ends.
unchecked=
clean_up() {
    if [ -n "$unchecked" ]; then
        rm -rf "$unchecked"
    fi
}

main() {
    set -euo pipefail
    local from=https://fuinorg.jfrog.io/artifactory/porelo-dist-macos/snapshots
    local listing version name downloads folder number file

    [ "$(uname -s)" = Darwin ] || stop "This script is for a Mac. For other computers see https://porelo-ai.github.io"
    # A terminal that runs under Rosetta calls Apple silicon x86_64.
    if [ "$(uname -m)" != arm64 ] && [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" != 1 ]; then
        stop "Porelo Control Tower needs a Mac with Apple silicon. There is none for a Mac with an Intel processor."
    fi

    listing=$(get -sS "$from/") || stop "The list of versions could not be read from $from/. Try again later."
    # By each number of the version, so build 583 comes after build 99.
    version=$(printf '%s\n' "$listing" \
        | sed -nE 's#.*href="([0-9]+\.[0-9]+\.[0-9]+)(%7[Ee]|~)snapshot\.([0-9]+)/".*#\1~snapshot.\3#p' \
        | sort -t . -k 1,1n -k 2,2n -k 3,3n -k 4,4n | tail -n 1)
    [ -n "$version" ] || stop "No version was found at $from/."
    name=porelo-frontend-$version-macos-arm64

    downloads=$HOME/Downloads
    mkdir -p "$downloads"
    folder=$downloads/porelo-control-tower-$version
    number=2
    # Only ever a folder this run made, since it is deleted when a check fails.
    until mkdir "$folder" 2>/dev/null; do
        [ -e "$folder" ] || stop "No folder could be made in $downloads."
        folder=$downloads/porelo-control-tower-$version-$number
        number=$((number + 1))
    done
    trap clean_up EXIT
    trap 'exit 130' HUP INT TERM
    unchecked=$folder

    say "Downloading Porelo Control Tower $version"
    get -# -o "$folder/$name.dmg" "$from/$version/$name.dmg" \
        || stop "The app could not be downloaded. Nothing was kept. Try again later."
    for file in SHA256SUMS "$name.sigstore.json"; do
        get -sS -o "$folder/$file" "$from/$version/$file" \
            || stop "$file could not be downloaded. Nothing was kept. Try again later."
    done

    say "Checking the download"
    cd "$folder"
    # A list that leaves the app out would pass without having checked it.
    awk -v file="$name.dmg" '$2 == file || $2 == "*" file { found = 1 } END { exit !found }' SHA256SUMS \
        || stop "SHA256SUMS does not name the app. The download was deleted; do not use it."
    shasum -a 256 -c SHA256SUMS \
        || stop "The app is not the file that was published. The download was deleted; try again."
    if command -v gh >/dev/null 2>&1 && gh attestation verify --help >/dev/null 2>&1; then
        gh attestation verify "$name.dmg" --repo porelo-ai/porelo-frontend --bundle "$name.sigstore.json" \
            || stop "It is not proven that Porelo's own build made the app. The download was deleted; do not use it."
    else
        say "Left out: the check that Porelo's own build made the app. It needs GitHub's command line, gh 2.49 or newer."
    fi
    unchecked=

    say "The checked app is in $folder"
    open "$name.dmg" || stop "The disk image could not be opened. Open $folder/$name.dmg yourself."
    say ""
    say "Now drag Porelo Control Tower into Applications. macOS may ask for an administrator's name and password."
    say "What comes next: https://porelo-ai.github.io/frontend/macos/"
}

main "$@"
