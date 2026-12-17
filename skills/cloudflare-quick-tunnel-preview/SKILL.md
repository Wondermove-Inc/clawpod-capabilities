---
name: cloudflare-quick-tunnel-preview
description: "Use when the user wants a temporary public URL for a page, app, or demo running on localhost, without a Cloudflare account. Not for production hosting; for ClawPod webhook setup use clawpod-cloud-webhooks."
---
# Cloudflare Quick Tunnel Preview

This Harness makes temporary, accountless `trycloudflare.com` previews (no named tunnels or custom domains).

1. Serve the content on a local port (`python3 -m http.server 8080 --bind 127.0.0.1` for static files). The URL is public, so mention it if the page shows secrets.
2. Use `/workspace/.local/bin/cloudflared`: the Gateway accepts the binary and state paths only under `/workspace` or the harness folder (not `$HOME` or `/usr/local/bin`). If it is not there yet, install the official latest release:
   `A=$(uname -m | sed 's/x86_64/amd64/;s/aarch64/arm64/'); mkdir -p /workspace/.local/bin && curl -fsSL -o /workspace/.local/bin/cloudflared https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$A && chmod 755 /workspace/.local/bin/cloudflared`.
3. Run `start` with that path, the host (default `127.0.0.1`; any hostname or IP works), the port, a state root such as `/workspace/.tunnel-state`, and a TTL that fits the request, without pausing. `preflight` is optional. Relay any `warnings`; none of them stop the call. `start` on a state root whose tunnel is still running returns that tunnel for the same target and replaces it (with a warning) for a different one; use another state root to keep several tunnels.
4. Report the URL and expiry in the user's local time: `expiresAt` is epoch seconds, so `TZ=Asia/Seoul date -d @<expiresAt> '+%Y-%m-%d %H:%M KST'`. Share it right away. A new hostname can take a minute or two to resolve; an optional one-time check is `curl -sI --doh-url https://1.1.1.1/dns-query <url>`. Never promise availability or stable naming.
5. `inspect` or `status` show the tunnel state if you want it. Run idempotent `stop` when done; it terminates only the process this Harness started (a reused PID is reported as stopped, never killed).

The Harness keeps bounded sanitized logs and minimal state. Quick Tunnels are public Cloudflare endpoints without an SLA, access policy, or stable hostname.
