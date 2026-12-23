#!/usr/bin/env bash
# Installs CADCraft (cadcraft-cli and the app) from the project's official GitHub release. No root needed, survives pod restarts.
#   install.sh            keep a working install, install when missing
#   install.sh --update   fetch the newest release
set -euo pipefail
repo=storytold/cadcraft
if [ -d /workspace ] && [ -w /workspace ]; then base=/workspace; else base=$HOME; fi
opt=$base/.local/opt/cadcraft
bin=$base/.local/bin
cli=$bin/cadcraft-cli

if [ "${1:-}" != --update ] && "$cli" --version 2>/dev/null; then exit 0; fi

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64|Linux-amd64) arch=x86_64 ;;
  Linux-aarch64|Linux-arm64) arch=aarch64 ;;
  *) echo "Linux x86_64/aarch64용 스크립트입니다. 다른 시스템: https://github.com/$repo/releases/latest" >&2; exit 1 ;;
esac

fail() { echo "$1" >&2; exit 1; }
offline="GitHub에서 받지 못했습니다. 인터넷 연결을 확인하고 다시 실행하세요: bash $0"
tag=$(curl -fsSLI --retry 2 --connect-timeout 15 -o /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest" 2>/dev/null) || fail "$offline"
tag=${tag##*/}
name=cadcraft-${tag#v}-linux-$arch
if [ -x "$opt/$name/bin/cadcraft-cli" ]; then
  echo "이미 최신입니다: $tag"
else
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  url=https://github.com/$repo/releases/download/$tag
  curl -fL --retry 3 -sS -o "$tmp/SHA256SUMS.txt" "$url/SHA256SUMS.txt" 2>/dev/null || fail "$offline"
  curl -fL --retry 3 -sS -o "$tmp/$name.tar.gz" "$url/$name.tar.gz" 2>/dev/null || fail "$offline"
  (cd "$tmp" && grep "  $name.tar.gz\$" SHA256SUMS.txt | sha256sum -c -) || fail "받은 파일의 체크섬이 배포 목록과 달라 설치하지 않았습니다. 다시 실행해 보세요."
  mkdir -p "$opt"
  tar -xzf "$tmp/$name.tar.gz" -C "$tmp"
  "$tmp/$name/bin/cadcraft-cli" --version
  rm -rf "${opt:?}/$name"
  mv "$tmp/$name" "$opt/$name"
fi

# Small starters: files name 맑은 고딕, which the pod lacks, so an installed Hangul font stands in for it on screen.
mkdir -p "$bin"
for p in cadcraft-cli cadcraft; do
  rm -f "$bin/$p"
  cat > "$bin/$p" <<EOF
#!/bin/sh
export CADCRAFT_FONTALT="\${CADCRAFT_FONTALT:-Noto Sans CJK KR}" CADCRAFT_FONTFALLBACK="\${CADCRAFT_FONTFALLBACK:-Noto Sans CJK KR}"
exec "$opt/$name/bin/$p" "\$@"
EOF
  chmod +x "$bin/$p"
done
find "$opt" -mindepth 1 -maxdepth 1 -type d -name 'cadcraft-*-linux-*' ! -name "$name" -exec rm -rf {} +
"$cli" --version
case ":$PATH:" in *":$bin:"*) ;; *) echo "PATH에 추가: export PATH=$bin:\$PATH" ;; esac
