#!/bin/bash
# Install SolidCraft's command line (solidcraft-cli) from its official GitHub releases. No root needed; survives pod restarts.
#   bash install.sh            use what is installed, else fetch the latest release (about 170 MB, once)
#   bash install.sh --update   fetch the latest release if it is newer
#   bash install.sh --app      also fetch the app with a window (about 230 MB) and put it on the desktop
REPO=https://github.com/tangency-labs/solidcraft
D=/workspace/application/solidcraft; [ -d /workspace ] && [ -w /workspace ] || D=$HOME/.local/share/solidcraft
mkdir -p "$D" "$HOME/.local/bin" || { echo "Cannot write to $D"; exit 1; }
update=; app=; for a in "$@"; do case $a in --update) update=1 ;; --app) app=1 ;; esac; done
case $(uname -m) in x86_64|amd64) cpu=x86_64 ;; aarch64|arm64) cpu=aarch64 ;; *) echo "SolidCraft has no Linux build for $(uname -m)"; exit 1 ;; esac

latest() { curl -fsSLI -m 30 -o /dev/null -w '%{url_effective}' "$REPO/releases/latest" | sed -n 's#.*/tag/v##p'; }

fetch() {  # fetch <asset prefix> <folder>: download, compare with the published SHA-256, unpack, switch over
  local f="$1-$v-linux-$cpu.tar.gz" u="$REPO/releases/download/v$v" sum t="$D/.new-$2"
  sum=$(curl -fsSL -m 30 "$u/SHA256SUMS.txt" | awk -v f="$f" '{n=$2; sub(/^[*.\/]*/, "", n)} n == f {print $1}')
  for try in 1 2; do
    rm -rf "$t"; mkdir -p "$t"
    echo "Downloading $f ..."
    curl -fSL --progress-bar -m 1500 -o "$t/dl.tgz" "$u/$f" || continue
    [ -z "$sum" ] && echo "Note: no published checksum found for $f"
    if [ -n "$sum" ] && [ "$(sha256sum < "$t/dl.tgz" | cut -d' ' -f1)" != "$sum" ]; then echo "Checksum of $f does not match the published one"; continue; fi
    tar xzf "$t/dl.tgz" -C "$t" && rm "$t/dl.tgz" && rm -rf "$D/$2" && mv "$t" "$D/$2" && echo "$v" > "$D/$2/VERSION" && return 0
  done
  rm -rf "$t"; echo "Could not install $f"; return 1
}

have=$(command -v solidcraft-cli || find "$D/cli" "$D/app" -name solidcraft-cli -type f 2>/dev/null | head -1)
if [ -z "$have" ] || [ -n "$update" ]; then
  v=$(latest)
  if [ -z "$v" ]; then echo "GitHub cannot be reached."; [ -n "$have" ] || exit 1
  elif [ "$v" != "$(cat "$D/cli/VERSION" 2>/dev/null)" ]; then fetch solidcraft-cli cli || [ -n "$have" ] || exit 1; fi
fi
own=$(find "$D/cli" -name solidcraft-cli -type f 2>/dev/null | head -1)
[ -z "$own" ] || ln -sfn "$own" "$HOME/.local/bin/solidcraft-cli"

if [ -n "$app" ]; then
  v=$(latest)
  [ -z "$v" ] || [ "$v" = "$(cat "$D/app/VERSION" 2>/dev/null)" ] || fetch solidcraft app
  exe=$(find "$D/app" -type f -iname solidcraft -perm -u+x 2>/dev/null | head -1)
  if [ -n "$exe" ]; then
    printf '#!/bin/bash\n# Opens SolidCraft, with a file if given.\nexport DISPLAY=${DISPLAY:-:99}\nexec "%s" "$@"\n' "$exe" > "$D/solidcraft"; chmod +x "$D/solidcraft"
    desk=$(xdg-user-dir DESKTOP 2>/dev/null); desk=${desk:-$HOME/Desktop}; apps=$HOME/.local/share/applications; mkdir -p "$desk" "$apps"
    printf '[Desktop Entry]\nType=Application\nName=SolidCraft (3D 설계)\nExec=%s %%f\nIcon=%s\nCategories=Graphics;Engineering;\n' "$D/solidcraft" "$(find "$D/app" -name '*.png' -path '*256*' | head -1)" > "$apps/solidcraft.desktop"
    install -m 755 "$apps/solidcraft.desktop" "$desk/solidcraft.desktop"
    bus=; [ -n "$DBUS_SESSION_BUS_ADDRESS" ] || bus=dbus-run-session
    $bus gio set -t string "$desk/solidcraft.desktop" metadata::xfce-exe-checksum "$(sha256sum < "$desk/solidcraft.desktop" | cut -d' ' -f1)" 2>/dev/null
    echo "Window: $D/solidcraft [file.sc]"
  fi
fi
cli=$(command -v solidcraft-cli || echo "$own")
"$cli" --version && echo "Ready: $cli"
