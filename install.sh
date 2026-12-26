#!/bin/sh
# sh install.sh [--offline-dir <release files>] install --client codex
set -eu
release=https://github.com/shoswaller/CyberOrg/releases/download/v1.3.0
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) target=linux-x64 ;;
    Darwin-arm64) target=macos-arm64 ;;
    Darwin-x86_64) target=macos-x64 ;;
    *) echo 'No native archive for this platform. Follow the Python steps in install.md.' >&2; exit 1 ;;
esac
archive="CyberOrg-v1.3.0-$target.zip"
source_dir=
if [ "${1:-}" = --offline-dir ]; then
    if [ "$#" -lt 3 ] || [ -z "$2" ]; then
        echo 'Expected --offline-dir <folder> followed by installer arguments.' >&2
        exit 1
    fi
    source_dir=$(CDPATH= cd -P -- "$2" && pwd -P)
    shift 2
fi
if [ "$#" -eq 0 ]; then
    echo 'Usage: sh install.sh install --client workbuddy|doubao|codex|claude' >&2
    exit 1
fi
command -v unzip >/dev/null || { echo 'Missing unzip. Follow the Python steps in install.md.' >&2; exit 1; }
temp_root=$(CDPATH= cd -P -- "${TMPDIR:-/tmp}" && pwd -P)
work=$(mktemp -d "$temp_root/CyberOrg.XXXXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
trap 'exit 1' HUP INT TERM
for asset in SHA256SUMS "$archive"; do
    if [ -n "$source_dir" ]; then
        cp "$source_dir/$asset" "$work/$asset"
    else
        curl -q -fsSL --proto '=https' --proto-redir '=https' --max-time 180 --retry 2 \
            -o "$work/$asset" "$release/$asset"
    fi
done
expected=$(awk -v file="$archive" '{ sub(/\r$/, "") }
    $2 == file && NF == 2 && length($1) == 64 && $1 ~ /^[[:xdigit:]]+$/ { print tolower($1) }
' "$work/SHA256SUMS")
if command -v sha256sum >/dev/null; then
    digest=$(sha256sum < "$work/$archive")
else
    digest=$(shasum -a 256 < "$work/$archive")
fi
if [ -z "$expected" ] || [ "$expected" != "${digest%% *}" ]; then
    echo "SHA256 verification failed for $archive. The installer was not started." >&2
    exit 1
fi
unset UNZIP UNZIPOPT
mkdir "$work/bundle"
unzip -q "$work/$archive" -d "$work/bundle"
chmod +x "$work/bundle/cyber-org"
"$work/bundle/cyber-org" "$@"
