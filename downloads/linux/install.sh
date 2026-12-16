#!/bin/sh
# User installation from the verified local Debian archive. No networking.
set -eu
fail() { printf 'VAPTForge: %s\n' "$*" >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || fail "Run as your normal desktop user, without sudo."
[ "$(uname -m)" = x86_64 ] || fail "This build requires x86-64."
case "${HOME:-}" in /*) ;; *) fail "HOME must be absolute.";; esac
case "$HOME" in *[!a-zA-Z0-9_./\ -]*) fail "Unsupported characters in HOME for desktop shortcut. Use the Debian package instead.";; esac
for tool in sha256sum dpkg-deb; do command -v "$tool" >/dev/null || fail "$tool is required."; done
dir=$(dirname "$(readlink -f "$0")")
file=${1:-"$dir/vaptforge_4.0.0_amd64.deb"}
[ -f "$file" ] || fail "Place vaptforge_4.0.0_amd64.deb beside install.sh or pass its path."
expected='63aafd027b4673ec42f1de2df6d6e964e31a7c4a6abe20613fe5b422c3b7ed93'
actual=$(sha256sum < "$file")
[ "${actual%% *}" = "$expected" ] || fail "Debian package checksum mismatch."
base="$HOME/.local/lib/vaptforge"
bin="$HOME/.local/bin/vaptforge"
share=${XDG_DATA_HOME:-"$HOME/.local/share"}
case "$share" in /*) ;; *) share="$HOME/.local/share";; esac
desktop="$share/applications/vaptforge.desktop"
[ ! -L "$base" ] || fail "Refusing to replace a symlink."
if [ -e "$base" ]; then
    [ "$(cat "$base/.vaptforge-managed" 2>/dev/null || :)" = vaptforge-linux-v1 ] || fail "Installation path is already in use."
fi
if [ -e "$bin" ] || [ -L "$bin" ]; then
    [ "$(readlink "$bin" || :)" = "$base/AppRun" ] || fail "Refusing to replace $bin"
fi
if [ -e "$desktop" ] || [ -L "$desktop" ]; then
    [ ! -L "$desktop" ] && grep -qx 'X-VAPTForge-Managed=true' "$desktop" || fail "Refusing to replace an unrelated desktop entry."
fi
umask 022
mkdir -p "$HOME/.local/lib" "$HOME/.local/bin" "$share/applications"
stage=$(mktemp -d "$HOME/.local/lib/.vaptforge.XXXXXXXX")
cleanup() {
    if [ -d "$stage/previous" ] && [ ! -e "$base" ]; then mv "$stage/previous" "$base" || return; fi
    rm -rf -- "$stage"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
dpkg-deb -x "$file" "$stage/extracted"
app="$stage/extracted/usr/lib/vaptforge"
"$app/AppRun" --version
sed -e "s|^Exec=.*|Exec=\"$bin\"|" -e "s|^Icon=.*|Icon=$base/vaptforge.svg|" "$stage/extracted/usr/share/applications/vaptforge.desktop" >"$stage/user.desktop"
echo 'X-VAPTForge-Managed=true' >> "$stage/user.desktop"
if command -v desktop-file-validate >/dev/null; then desktop-file-validate "$stage/user.desktop"; fi
if [ -d "$base" ]; then mv "$base" "$stage/previous"; fi
mv "$app" "$base"
ln -sfn "$base/AppRun" "$bin"
install -m 644 "$stage/user.desktop" "$desktop"
printf 'Installed. Open VAPTForge in Applications or run "%s"\n' "$bin"
case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo 'For this shell, run: export PATH="$HOME/.local/bin:$PATH"';; esac
