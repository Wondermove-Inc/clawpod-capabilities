---
name: preview-link
description: "Use when the user wants a temporary public link to a web app, page, or demo running on this machine, to show someone outside or open on a phone. Not for production hosting; for ClawPod webhook setup use clawpod-cloud-webhooks."
---

# Preview Link

`scripts/preview.sh` puts something running here on a public `https://….trycloudflare.com` address through a Cloudflare quick tunnel. No account, no settings; it installs `cloudflared` by itself the first time.

## Which way to share

| What | How |
|---|---|
| A running app, a demo with JavaScript or an API, something to try on a phone or show a client | This skill |
| A report, one-pager, or dashboard for people in the ClawPod room | An artifact (`artifact-design`): it stays, and it opens inside the room |
| A service people will rely on | Real hosting; say so and offer this link as a look in the meantime |

## Steps

1. Start the app in the background so that it outlives this command (`setsid nohup npm run dev > /tmp/app.log 2>&1 < /dev/null &`). For something to show a client, a build is faster and steadier than a dev server: `npm run build`, then share the folder.
2. Open the link:

```bash
P=<this skill>/scripts/preview.sh
bash $P start 5173                       # an app on this port
bash $P start ./dist                     # a folder of finished files, single-page apps included
bash $P start 5173 --hours 72                      # stays open 24 hours unless told otherwise
bash $P start 5173 --until '2026-12-31 21:00'      # Korean time
bash $P start 5173 --mail kim@client.com           # only these people; they confirm by e-mail in the browser
```

   It waits until the link really opens, then prints the link, the code the page answered with, and the end time. The same port or folder again gives the same link, so ask again rather than stop and start: every new link has a new address, and after about ten new ones in a few minutes Cloudflare gave no more for over half an hour. Until it does again, show the user screenshots or publish a static page as an artifact. Several can be open at once.
3. Look at the page once (a screenshot at phone and desktop width if it is going to a client; the local address shows the same page and avoids trouble with a brand-new name in headless Chromium). A code of 400 or more is the app's own answer: fix the app or its start address (`<link>/login`).
4. Send the link with its end time, and that anyone with the link can open it (or who can, with `--mail`). If the page shows personal or internal data, mention that and offer `--mail`. With `--mail`, tell them what they will meet: an English Cloudflare page that asks for their address and mails them a code. You can only check that the link leads there (code 302).
5. `bash $P list` shows open links, `bash $P stop 5173` (or the folder, or the link itself) closes one, `bash $P stop` closes all. Close it when the user is done.

**A page for everyone and one for a few people** need two links: two ports or folders, each with its own `start`. Whatever the public one can reach is public too, including an API behind the dev server's proxy (`vite preview` keeps that proxy). Share a built folder when the API should stay out of it.

## When the page opens but something doesn't work

- **"Blocked request", "Invalid Host header":** handled. When an app turns away unknown host names (Vite, webpack, Django), the script shows it `localhost` instead. A Django form that answers 403 still needs the link in `CSRF_TRUSTED_ORIGINS`.
- **Data doesn't load:** the page calls `http://localhost:…` from the visitor's own computer. Send API calls through the same address (the dev server's proxy, a relative `/api`), or open a second link for the API and put it in the app's settings.
- **Login returns to localhost:** the sign-in service needs the new address in its allowed redirects, and the address changes with every new link. Demo with a test account instead, or keep one link open.
- **Answers that stream in word by word arrive all at once or not at all:** quick tunnels don't carry server-sent events. WebSocket works.
- **429 with many visitors:** the limit is 200 requests at a time.
- **The link gives 502:** the app stopped. Start it again on the same port and the same link works again. Only when `list` no longer shows the link (time is up, or this machine restarted) does it need a new `start`; the address is then a different one, so send it again.

`bash $P update` fetches the newest `cloudflared`. Cloudflare gives no uptime promise for quick tunnels.

_Made by Wondermove. `cloudflared` (Apache-2.0) is downloaded from Cloudflare's GitHub releases, not bundled._
