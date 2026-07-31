#!/bin/sh
set -eu

base_url=https://raw.githubusercontent.com/hfl0506/diagen/main
install_dir=${DIAGEN_INSTALL_DIR:-"$HOME/.local/bin"}
target=$install_dir/diagen

command -v curl >/dev/null 2>&1 || {
    echo "diagen: curl is required" >&2
    exit 1
}
command -v python3 >/dev/null 2>&1 || {
    echo "diagen: python3 is required" >&2
    exit 1
}

mkdir -p "$install_dir"
temp=$(mktemp "${TMPDIR:-/tmp}/diagen.XXXXXX")
trap 'rm -f "$temp"' EXIT HUP INT TERM

curl -fsSL "$base_url/diagen" -o "$temp"
chmod 755 "$temp"
mv "$temp" "$target"
trap - EXIT HUP INT TERM

echo "Installed diagen to $target"
case ":$PATH:" in
    *":$install_dir:"*) ;;
    *) echo "Add $install_dir to PATH to run: diagen" ;;
esac
