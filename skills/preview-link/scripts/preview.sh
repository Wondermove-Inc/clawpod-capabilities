#!/usr/bin/env bash
# Public link to something running on this machine, through a Cloudflare quick tunnel. No account needed.
#   preview.sh start 5173            an app or server on this port (or its address: http://192.168.0.7:8080)
#   preview.sh start ./dist          a folder of finished files (single-page apps too: unknown paths open index.html)
#        --hours 48                  how long it stays open (default 24), or --until '2026-12-31 21:00' (Korean time)
#        --mail a@x.com,b@y.com      only these people can open it (they confirm by e-mail in the browser)
#   preview.sh list                  links that are open now
#   preview.sh stop [5173|./dist|the link]    close one, or all

set -uo pipefail
base=$HOME; [ -d /workspace ] && [ -w /workspace ] && base=/workspace
state=$base/.preview-link; bin=$base/.local/bin/cloudflared
export TZ=${TZ:-Asia/Seoul}
mkdir -p "$state" "${bin%/*}"
die() { echo "$1" >&2; exit 1; }
when() { date -d "@$1" '+%Y-%m-%d %H:%M %Z'; }
full() { case $1 in *://*) echo "${1%/}" ;; *[!0-9]*) realpath -m -- "$1" ;; *) echo "$1" ;; esac; }   # a bare number is a port
key() { case $1 in *[!0-9]*) echo "x$(printf %s "$1" | cksum | cut -d' ' -f1)" ;; *) echo "$1" ;; esac; }
mine() { [ -s "$1" ] && kill -0 "$(cat "$1")" 2>/dev/null && tr '\0' ' ' < "/proc/$(cat "$1")/cmdline" 2>/dev/null | grep -qF -e "$2"; }   # a pid can be reused by something else
close() {
  local s=$state/$1
  mine "$s.pid" "$bin" && kill -- "-$(cat "$s.pid")" 2>/dev/null
  mine "$s.web" "$state/web.py" && kill -- "-$(cat "$s.web")" 2>/dev/null
  rm -f "$s".*
}
links() { local f; for f in "$state"/*.pid; do [ -e "$f" ] && basename "$f" .pid; done; }
install() {
  [ "${1:-}" != --update ] && "$bin" --version >/dev/null 2>&1 && return
  local a; case $(uname -m) in x86_64|amd64) a=amd64 ;; aarch64|arm64) a=arm64 ;; *) die "cloudflared has no build for $(uname -m)" ;; esac
  curl -fsSL --retry 3 -o "$bin.new" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$a" || die "Could not download cloudflared from GitHub. Check the internet connection and run it again."
  chmod 755 "$bin.new" && mv "$bin.new" "$bin"
}
code() { curl -sk -o /dev/null -m 10 -w '%{http_code}' "$@" 2>/dev/null; }

start() {
  local what=${1:-} hours='' until='' mail='' mailed='' timed='' secs origin='' k s url='' host='' c d i
  shift || true
  while [ $# -gt 0 ]; do case $1 in
    --hours) hours=${2:-none}; timed=1; shift; shift || true ;; --until) until=${2:-none}; timed=1; shift; shift || true ;; --mail) mail=${2:-}; mailed=1; shift; shift || true ;; *) die "Unknown option: $1" ;;
  esac; done
  [ -n "$what" ] || die "Give a port or a folder: preview.sh start 5173"
  if [ -n "$until" ]; then secs=$(( $(date -d "$until" +%s 2>/dev/null || echo 0) - $(date +%s) )); [ "$secs" -gt 0 ] || die "--until needs a time still to come, e.g. '$(date -d tomorrow '+%Y-%m-%d') 21:00'"
  else
    [[ ${hours:=24} =~ ^[0-9]+(\.[0-9]+)?$ ]] && secs=$(awk -v h="$hours" 'BEGIN { printf "%d", h * 3600 }') && [ "$secs" -gt 0 ] || die "--hours needs a number above 0, e.g. 48"
  fi
  install; what=$(full "$what"); k=$(key "$what"); s=$state/$k
  if mine "$s.pid" "$bin" && [ -s "$s.url" ]; then
    if [ -z "$mailed" ] || [ "$mail" = "$(cat "$s.mail")" ]; then
      echo "$(cat "$s.url")"; echo "Already open until $(when "$(cat "$s.until")")$([ -s "$s.mail" ] && echo ", only for: $(cat "$s.mail")"). The app answers with code $(code "$(cat "$s.origin")/")."
      [ -z "$timed" ] || echo "The end time stays as it is; to change it, stop and start again (the address changes)."
      return
    fi
    echo "Who may open it changed, so the old link closes and the address changes."
  fi
  close "$k"
  case $what in
    *://*) origin=$what ;;
    *[!0-9]*)
      [ -d "$what" ] || die "Neither a port nor a folder: $what"
      cat > "$state/web.py" <<'PY'
import functools, http.server, os, re, sys
class H(http.server.SimpleHTTPRequestHandler):
    left = None
    def guess_type(self, path):
        t = super().guess_type(path)
        return t + '; charset=utf-8' if t.startswith('text/') else t
    def send_head(self):
        p = self.translate_path(self.path)
        if not os.path.exists(p) and 'text/html' in self.headers.get('Accept', '') and os.path.exists(os.path.join(self.directory, 'index.html')):
            self.path = '/index.html'
        part = re.fullmatch(r'bytes=(\d+)-(\d*)', self.headers.get('Range', ''))
        self.left = None
        if part and os.path.isfile(p) and int(part[1]) < os.path.getsize(p):      # phones play video only in parts
            size = os.path.getsize(p)
            a, b = int(part[1]), min(int(part[2] or size - 1), size - 1)
            f = open(p, 'rb')
            f.seek(a)
            self.left = b - a + 1
            self.send_response(206)
            for h in (('Content-Type', self.guess_type(p)), ('Content-Range', f'bytes {a}-{b}/{size}'), ('Content-Length', str(self.left)), ('Accept-Ranges', 'bytes')):
                self.send_header(*h)
            self.end_headers()
            return f
        return super().send_head()
    def copyfile(self, src, out):
        if self.left is None:
            return super().copyfile(src, out)
        while self.left > 0 and (d := src.read(min(self.left, 65536))):
            out.write(d)
            self.left -= len(d)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(H, directory=sys.argv[1]))
print(s.server_port, flush=True)
s.serve_forever()
PY
      setsid timeout "${secs}s" python3 "$state/web.py" "$what" > "$s.port" 2> "$s.weblog" < /dev/null &
      echo $! > "$s.web"
      for i in $(seq 50); do [ -s "$s.port" ] && break; sleep .1; done
      [ -s "$s.port" ] || { c=$(tail -3 "$s.weblog"); close "$k"; die "The folder could not be served: $c"; }
      origin=http://localhost:$(cat "$s.port") ;;
    *)
      for i in $(seq 20); do for c in http https; do [ "$(code "$c://localhost:$what/")" != 000 ] && { origin=$c://localhost:$what; break 2; }; done; sleep 1; done
      [ -n "$origin" ] || die "Nothing answers on http://localhost:$what. Start the app first, then run this again." ;;
  esac
  # Vite, webpack, Django and others turn away unknown host names: then the app gets to see its own.
  c=$(code "$origin/"); d=$(code -H 'Host: preview-check.trycloudflare.com' "$origin/")
  [ "$c" != "$d" ] && [ "$d" -ge 400 ] && host=${origin#*://}
  setsid timeout "${secs}s" "$bin" tunnel --config /dev/null --no-autoupdate --no-tls-verify --url "$origin" ${host:+--http-host-header "$host"} ${mail:+--allowed-mail "$mail"} > "$s.log" 2>&1 < /dev/null &
  echo $! > "$s.pid"; echo $(( $(date +%s) + secs )) > "$s.until"; printf %s "$mail" > "$s.mail"; echo "$what" > "$s.what"; echo "$origin" > "$s.origin"
  for i in $(seq 40); do
    url=$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$s.log" | grep -v '//api\.' | head -1); [ -n "$url" ] && break
    kill -0 "$(cat "$s.pid")" 2>/dev/null || break; sleep .5
  done
  if [ -z "$url" ]; then
    d=$(tail -5 "$s.log"); close "$k"
    case $d in *429*) die "Cloudflare is limiting new links from this address. Links already open keep working. It can last an hour or more; trying again and again does not help." ;; *) echo "$d" >&2; die "Cloudflare gave no link. Try again in a minute." ;; esac
  fi
  echo "$url" > "$s.url"
  # A new name takes a while to work: hand it over only when it opens.
  for i in $(seq 30); do c=$(code --doh-url https://1.1.1.1/dns-query "$url/"); case $c in 000|502|530) sleep 2 ;; *) break ;; esac; done
  echo "$url"
  case $c in 000|502|530) echo "Not open yet (code $c). Try the link again in a minute." ;; *) echo "Opens (code $c$([ -n "$mail" ] && [ "$c" = 302 ] && echo ', the sign-in page'))." ;; esac
  echo "Until $(when "$(cat "$s.until")"), or until this machine restarts. $([ -n "$mail" ] && echo "Only for: $mail" || echo 'Anyone with the link can open it.')"
}

stop() {
  local want=$1 f k hit=''
  [ -n "$want" ] || { for k in $(links); do close "$k"; done; echo "All links are closed."; return; }
  want=$(full "$want")
  for k in $(links); do [ "$want" = "$(cat "$state/$k.what")" ] || [ "$want" = "$(cat "$state/$k.url" 2>/dev/null)" ] && hit="$hit $k"; done
  if [ -z "$hit" ]; then for k in $(links); do f=$(cat "$state/$k.what"); [ "${want##*/}" = "${f##*/}" ] && hit="$hit $k"; done; [ "$(wc -w <<< "$hit")" -le 1 ] || hit=''; fi      # the same folder name, asked for from somewhere else
  [ -n "$hit" ] || { echo "No open link for $1. Open now:" >&2; list >&2; exit 1; }
  for k in $hit; do echo "Closed: $(cat "$state/$k.what")  $(cat "$state/$k.url" 2>/dev/null)"; close "$k"; done
}

list() {
  local k
  for k in $(links); do
    if mine "$state/$k.pid" "$bin"; then echo "$(cat "$state/$k.what")  $(cat "$state/$k.url" 2>/dev/null)  until $(when "$(cat "$state/$k.until")")$([ -s "$state/$k.mail" ] && echo "  only for $(cat "$state/$k.mail")")"; else close "$k"; fi
  done
}

case ${1:-} in
  start) shift; start "$@" ;;
  list) list ;;
  stop) stop "${2:-}" ;;
  update) install --update; "$bin" --version ;;
  *) sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//' ;;
esac
