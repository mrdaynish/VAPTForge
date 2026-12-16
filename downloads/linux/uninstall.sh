#!/bin/sh
# Remove only the user installation. Keep all vaults and backups.
set -eu
[ "$(id -u)" -ne 0 ] || { echo 'Run as the installing user, without sudo.' >&2; exit 1; }
case "${HOME:-}" in /*) ;; *) exit 1;; esac
base="$HOME/.local/lib/vaptforge"
bin="$HOME/.local/bin/vaptforge"
share=${XDG_DATA_HOME:-"$HOME/.local/share"}
case "$share" in /*) ;; *) share="$HOME/.local/share";; esac
desktop="$share/applications/vaptforge.desktop"
if [ -L "$base" ] || [ "$(cat "$base/.vaptforge-managed" 2>/dev/null || :)" != vaptforge-linux-v1 ]; then
    echo "No managed user installation. For a system installation use sudo apt remove vaptforge."
    exit 0
fi
if [ "$(readlink "$bin" || :)" = "$base/AppRun" ]; then rm -- "$bin"; fi
if [ -f "$desktop" ] && [ ! -L "$desktop" ] && grep -qx 'X-VAPTForge-Managed=true' "$desktop"; then rm -- "$desktop"; fi
rm -rf -- "$base"
printf 'User installation removed. Data retained at %s\n' "$share/vaptforge/private/"
