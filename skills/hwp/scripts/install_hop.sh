#!/bin/bash
# Install or update HOP (HWP/HWPX desktop editor, MIT, github.com/golbin/hop) and the two libraries this skill uses
# (python-hwpx for documents, @rhwp/core for PDF and pictures).
# Safe to run again: downloads only when the release changed, and puts the menu entry and desktop icon back.
# Usage: bash install_hop.sh        Afterwards: /workspace/application/hop/hop [file.hwpx]
D=/workspace/application/hop
URL=https://github.com/golbin/hop/releases/latest/download
case $(uname -m) in x86_64) deb=HOP-linux-x64.deb ;; *) deb=HOP-linux-arm64.deb ;; esac
mkdir -p "$D" && cd "$D" || { echo "Cannot write to $D; HOP was not installed."; exit 0; }

python3 -c "import hwpx" 2>/dev/null || PIP_ROOT_USER_ACTION=ignore pip install -q --retries 1 --break-system-packages python-hwpx 2>&1 | grep -i error
[ -d "$(npm root -g)/@rhwp/core" ] || npm install -g --fetch-retries=1 @rhwp/core 2>&1 | grep -i 'npm err'

missing=
python3 -c "import hwpx" 2>/dev/null || missing="$missing python-hwpx"
[ -d "$(npm root -g)/@rhwp/core" ] || missing="$missing @rhwp/core"
[ -z "$missing" ] || echo "NOT INSTALLED:$missing. Without python-hwpx no document can be made, filled in or converted; without @rhwp/core there is no PDF or preview. Run this again when the network is back."

sum=$(curl -fsSL -m 30 "$URL/SHA256SUMS.txt" | awk -v f="./$deb" '$2 == f || "./" $2 == f {print $1}')
if [ ! -x app/usr/bin/hop-desktop ] || { [ -n "$sum" ] && [ "$sum" != "$(cat app.sha256 2>/dev/null)" ]; }; then
  if curl -fsSL -m 600 -o new.deb "$URL/$deb" && rm -rf new && dpkg-deb -x new.deb new && [ -x new/usr/bin/hop-desktop ]; then
    got=$(sha256sum < new.deb | cut -d' ' -f1)
    [ "$got" = "$sum" ] || echo "WARNING: $deb does not match the published SHA-256 (${sum:-not available}); installed anyway."
    rm -rf app && mv new app && echo "$got" > app.sha256
  else
    echo "HOP could not be downloaded from $URL/$deb.$([ -n "$missing" ] || echo " Everything without a window still works.") Run this again later for HOP."
  fi
  rm -rf new new.deb
fi

# Older installs kept an AppImage behind the `current` link; it stays as the fallback.
[ -x app/usr/bin/hop-desktop ] || [ -e current ] || exit 0
cat > hop <<'LAUNCH'
#!/bin/bash
# Opens HOP, with a file if given. Written by install_hop.sh.
D=/workspace/application/hop
export DISPLAY=${DISPLAY:-:99} LANG=ko_KR.UTF-8 LC_ALL=C.UTF-8  # LANG alone picks the Korean menus
exec > $D/hop.log 2>&1  # it traces every network call
[ -x $D/app/usr/bin/hop-desktop ] && exec $D/app/usr/bin/hop-desktop "$@"
exec "$(readlink -f $D/current)" --appimage-extract-and-run "$@"
LAUNCH
chmod +x hop

apps=${XDG_DATA_HOME:-$HOME/.local/share}/applications
desk=$(xdg-user-dir DESKTOP 2>/dev/null); desk=${desk:-$HOME/Desktop}
icon=$D/app/usr/share/icons/hicolor/256x256/apps/hop-desktop.png; [ -f "$icon" ] || icon=x-office-document
mkdir -p "$apps" "$desk"
cat > "$apps/hop.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=HOP (한글 문서)
Comment=HWP and HWPX document editor
Exec=$D/hop %f
Icon=$icon
StartupWMClass=hop-desktop
Categories=Office;WordProcessor;
MimeType=application/x-hwp;application/vnd.hancom.hwp;application/vnd.hancom.hwpx;application/hwp+zip;
ENTRY
install -m 755 "$apps/hop.desktop" "$desk/hop.desktop"
# XFCE asks "Untrusted application launcher" on double-click unless the icon carries its own checksum.
bus=; [ -n "$DBUS_SESSION_BUS_ADDRESS" ] || bus=dbus-run-session
$bus gio set -t string "$desk/hop.desktop" metadata::xfce-exe-checksum "$(sha256sum < "$desk/hop.desktop" | cut -d' ' -f1)" 2>/dev/null
# The system knows *.hwp but takes .hwpx for a ZIP, so double-clicking one would open the archive tool.
mime=${XDG_DATA_HOME:-$HOME/.local/share}/mime
mkdir -p "$mime/packages"
cat > "$mime/packages/hop.xml" <<'MIME'
<?xml version="1.0" encoding="UTF-8"?>
<mime-info xmlns="http://www.freedesktop.org/standards/shared-mime-info">
  <mime-type type="application/vnd.hancom.hwpx"><comment>HWPX document</comment><glob pattern="*.hwpx" weight="80"/></mime-type>
</mime-info>
MIME
update-mime-database "$mime" 2>/dev/null
update-desktop-database "$apps" 2>/dev/null
xdg-mime default hop.desktop application/x-hwp application/vnd.hancom.hwpx 2>/dev/null
echo "HOP is ready: $D/hop [file.hwpx]"
