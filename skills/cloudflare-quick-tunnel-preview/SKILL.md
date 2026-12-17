---
name: cloudflare-quick-tunnel-preview
description: "Use when the user wants a temporary public URL for a page, app, or demo running on localhost, without a Cloudflare account. Not for production hosting; for ClawPod webhook setup use clawpod-cloud-webhooks."
---
# Cloudflare Quick Tunnel Preview

Use only for temporary, accountless `trycloudflare.com` previews. Do not use for named tunnels, custom domains, production traffic, credentials, OAuth, or persistent hosting.

1. Check that the content has no secrets or privileged controls and is served on a loopback port (`python3 -m http.server 8080 --bind 127.0.0.1` for static files).
2. Use `/workspace/.local/bin/cloudflared`: the Gateway accepts the binary and state paths only under `/workspace` or the harness folder (not `$HOME` or `/usr/local/bin`). If it is not there yet, install the official latest release:
   `A=$(uname -m | sed 's/x86_64/amd64/;s/aarch64/arm64/'); mkdir -p /workspace/.local/bin && curl -fsSL -o /workspace/.local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$A && chmod 755 /workspace/.local/bin/cloudflared`.
3. Run `preflight` with that path, a loopback IP literal, the port, and an owner-only state root such as `/workspace/.tunnel-state` (`mkdir -p -m 700`), then `start` with the shortest practical TTL, without pausing. Resolve failures rather than weakening checks.
4. Report the URL and expiry in the user's local time: `expiresAt` is epoch seconds, so `TZ=Asia/Seoul date -d @<expiresAt> '+%Y-%m-%d %H:%M KST'`. Check it is live before sharing: `curl -sI --doh-url https://1.1.1.1/dns-query <url>` (a new hostname can stay unresolvable on this machine's own DNS for a minute or two; retry for up to a minute). Never promise availability or stable naming.
5. Use `inspect` or `status` to verify state; malformed state, changed binaries, foreign PIDs, expiry, or auth/config-state findings are hard failures. Run idempotent `stop` when done; it terminates only a process whose ownership identity still matches.

The Harness keeps bounded sanitized logs and minimal mode-0600 state. Quick Tunnels are public Cloudflare endpoints without an SLA, access policy, or stable hostname.
