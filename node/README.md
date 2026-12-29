# ClawPod Node downloads

Install ClawPod Node on your computer to connect it to an existing ClawPod Agent.
Download just the installer matching **that computer's** operating system and CPU.
You do not need access to the Agent source repository, npm, or a separate Node.js
installation. Installation is offline; connecting requires access to your Gateway.

## Download 0.3.19

| Computer | Installer |
| --- | --- |
| Linux x64, Debian/Ubuntu desktop | [Download DEB](https://github.com/Wondermove-Inc/clawpod-capabilities/releases/download/node-v0.3.19/ClawPod-Node-0.3.19-linux-x64.deb) |
| macOS Apple Silicon | [Download PKG](https://github.com/Wondermove-Inc/clawpod-capabilities/releases/download/node-v0.3.19/ClawPod-Node-0.3.19-darwin-arm64.pkg) |
| Windows x64 | [Download EXE](https://github.com/Wondermove-Inc/clawpod-capabilities/releases/download/node-v0.3.19/ClawPod-Node-0.3.19-win32-x64.exe) |

[Release page and individual SHA-256 files](https://github.com/Wondermove-Inc/clawpod-capabilities/releases/tag/node-v0.3.19)
· [Release notes](RELEASE-NOTES-0.3.19.md)

Final installer hashes and exact byte sizes are recorded in
[release.json](release.json). See [validation scope](VALIDATION.md) for execution
coverage and remaining limits.

Version 0.3.19 changes the macOS app icon only: it no longer shows as colored noise at small sizes on
standard-resolution displays. Everything else is the same as in 0.3.18.

Since version 0.3.18 the ClawPod desktop app 0.1.20 updates the Node: the app offers a newer Node in its
panel and tray, and downloads and installs it. On Windows, an update that fails ends with an error at
once instead of waiting behind a message window, and a half-finished install can be run again. Node
commands, the browser, `remote_computer` actions, notifications, the setup page, saved settings, and
the Agent tools are unchanged.

Version 0.3.17 supports calls from the ClawPod desktop app: on macOS, what an agent sees of the
screen leaves out the app's call window. A key or mouse button that an agent holds down is let go
when its connection stops or the node quits; on Linux and Windows it could stay pressed. Node
commands, the browser, `remote_computer` actions, notifications, the setup page, saved settings,
and the Agent tools are unchanged.

Version 0.3.16 also leaves out the packages behind code the node host never runs: the other CLI
commands, model streams, PDF and web parsing, image understanding, the memory index, and the MCP
SDK's server parts. Installing and upgrading write fewer than half the files of 0.3.15 (about 9,300
instead of about 20,600 on Linux), and the installers shrink again. Node commands, the browser,
`remote_computer`, notifications, desktop setup, saved settings, and the Agent tools are unchanged.

Version 0.3.15 makes the installers much smaller: they carry only the packages the node host can
reach, without docs, source maps, type declarations, Gateway-only parts, or the Node.js C headers,
so installing and upgrading write far fewer files (about 20,600 instead of about 69,600 on Linux),
which matters most on Windows. Channel SDKs (Matrix, LINE, Lark, Discord, Slack, Telegram), LanceDB,
and Jimp, which the node host never used, are no longer included, and the node host no longer turns
on plugins because of environment variables or config keys. The setup page, connections, saved
settings, and the Agent tools are unchanged.

Version 0.3.14 redesigns the setup page for people who aren't developers, with light, dark, and
automatic themes. **Agents** in the sidebar shows each agent's real state, with a plain cause when
it can't connect, and **Connect an agent** adds one. The form takes the address as pasted (also
without `ws://` or with `http(s)://`), and **Save and connect** saves and connects in one step;
**Connect**, **Reconnect**, and **Disconnect** replace Start connection, Reconnect, and Stop. Login
startup, appearance, language, and notification app choices apply as soon as they are changed;
apps show bundled logos, and saving app choices no longer restarts a running notification reader.
Logs fold by section, and **Copy diagnostics** shows the text to copy by hand when the clipboard
is blocked. Connections, settings, and the Agent tools are unchanged. Update the app on the
computer to get the new page.

Version 0.3.13: on macOS, `type` sends one key event per character, so apps that read one key at
a time, such as Calculator, receive every character (they kept only the first one before). A
rejected element action now returns the new element list also when the Agent asked for no
observation, as its message says. Windows and Linux typing is unchanged. Update the app on the
computer to get these changes; the Agent's guidance on when to use element actions ships with the
Agent image.

Version 0.3.12 lets the Agent click accessibility elements and set field values by element id
(`element_click`, `set_value`) through `remote_computer` on macOS, Windows, and Linux, like the
pod's `computer` tool. Text goes in without key presses, so any language works. The Agent uses
this only with nodes that advertise `remote_computer.v2`; older nodes keep coordinate input. A
failed screenshot or observation no longer ends the Agent's desktop ownership, and a desktop
helper that stops responding is replaced on the next request without restarting the app.
Windows error codes match the other platforms, macOS zoom keeps Retina resolution, and Linux
observations no longer read text field contents (GTK4 hidden entries exposed their plaintext).
Browser automation on the computer uses element-bound refs for every snapshot. Update the app on
the computer, and use an Agent that supports element actions, to get these changes.

Version 0.3.11 changes macOS only: the Node service and every tool the Agent runs on the Mac now
run under the **ClawPod Node** app, so Full Disk Access and Automation granted to ClawPod Node apply
to them, and permission prompts name ClawPod Node instead of Installer or `node`. Login startup and
the restart after installing go through the app; installing 0.3.11 updates an existing login item,
and accounts with login startup off stay off. Automation is asked the first time for each app the
Agent controls. Windows and Linux are unchanged. Update the app on the computer to get this change.

Version 0.3.10 hides (macOS) or minimizes (Windows, Linux X11) the app the Agent typed into with
`remote_computer` when the Agent's session ends, if that app is still in front and is selected under
**This computer → Notifications**. Messengers mark new messages as read while their window is in
front, so hiding it lets the next reply reach the Agent as a notification again. Other apps,
pointer-only or look-only sessions, computers without notification forwarding, and Linux Wayland are
unchanged. Update the app on the computer to get this change.

Version 0.3.9 lets each app selected under **This computer → Notifications** choose which Agent
connections receive its notifications (checking an app selects every connection; settings saved by
0.3.8 keep going to all connections until saved again). On macOS, **This computer → Desktop
access** also lists Full Disk Access, which only notification forwarding needs; it does not change
the desktop check. The setup page shows the ClawPod icon in the browser tab. Update the app on the
computer to get these changes.

Version 0.3.8 can forward OS notifications to the Agent (macOS, Linux, Windows). It is off by
default: in **This computer → Notifications**, select apps, and only new notifications from those
apps (app name, title, body) reach the main session of every running Agent connection. macOS
needs Full Disk Access; Windows needs notification access allowed once. The Overview shows the real
Gateway connection state, **This computer → Logs** shows process output, the Gateway token field is
now called **Connection credential**, and the app uses the ClawPod Desktop icon. The Windows
installer is now code signed by Wondermove Co.,Ltd. Update the app on the computer to get these
changes; updating the Agent image does not change it.

Version 0.3.7 recovers automatically when a WebSocket connection attempt stalls before the
Gateway opens it: the existing handshake timeout (10 seconds by default) ends the attempt and
the usual reconnect follows. Healthy connections are not dropped periodically, and a connection the user
stopped stays stopped. Update the app on the computer to get the fix; updating the Agent
image does not change it. The setup UI is unchanged. Intel Macs are not supported. Version 0.3.6 refined the setup UI: a 한국어 | English language toggle, the Gateway
example `ws://192.168.0.100:18789`, and setup steps ordered as allow desktop access, then
enter the Gateway address and token from your Agent. Version 0.3.5 redesigned the
settings screens (dark sidebar and cards, connection search,
separate connection overview/settings, desktop permissions, and general settings, plus a
better first-connection and mobile layout). It keeps the 0.3.4 Agent runtime, Node.js,
dependencies, and native features unchanged, as well as the existing connection,
authentication, saving, run-control, and permission-request behavior. This
release ships Linux x64, macOS Apple Silicon, and Windows x64 only.

Version 0.3.3 adds a Korean/English setup UI (browser language by default; a
manual choice persists) and separates the **Connections** (연결) tab from the
**This computer** (이 컴퓨터) tab for login startup and desktop permissions. Saving
computer settings or changing the language no longer restarts a running
connection. Mac packages ship only the helpers for their CPU.
Version 0.3.2 added optional connection names, Version 0.3.1 the connection list,
and Version 0.3.0 connecting one computer to several Agents at once.
Settings, pairing, authentication, and the bundled Agent runtime are preserved on upgrade.

Version 0.2.4 improved accessibility observation of deeply nested controls and
reports scope, completeness, and limits instead of silently treating partial
results as complete. Update both the Node app and the controlling Agent.
Version 0.2.3 introduced monitor switching and shared image/observation coordinates.

Version 0.2.2 fixed opening the setup page from the app on macOS, Windows, and
Linux, including after a silent installer restart. Open the installed app to
show its settings in the default browser without stopping the existing node.

Version 0.2.1 introduced improvements to commands on the connected computer. The Agent can start
background commands, inspect output, provide terminal input, and cancel the same
execution through ClawPod Node. No SSH server is needed. Update the controlling
Agent as well as the Node app; updating this capability alone upgrades neither.
Existing remote desktop control and Desktop access remain available.

Both Mac installers have verified Developer ID signatures, Apple notarization,
and stapled tickets, and passed Gatekeeper assessment. Windows installers were not publisher signed
until 0.3.8.

Private/Tailscale IP `ws://` support, app icons, saved settings, and device identity
are retained. Use `ws://` for a plain listener and `wss://` for an actual TLS endpoint.

## Install and connect

1. The agent checks its own Tailscale sign-in. If signed out, it starts sign-in,
   gives you the login link, and verifies the connection after you sign in.
2. Install [Tailscale](https://tailscale.com/download) on your computer if missing,
   sign in to the same intended tailnet, and verify communication with the agent.
   Existing installations and active sign-ins are reused.
3. Confirm your computer's OS and CPU with the agent.
4. Download the matching ClawPod Node installer listed above.
5. The agent provides the actual Gateway Tailscale address, complete WebSocket
   URL, and active Gateway token separately (or the password for password mode).
6. Install the DEB/PKG/EXE and open **ClawPod Node**. Under **This computer** in the
   sidebar, check **Desktop access** using the OS guidance below. Under **Agents**, select the
   agent or **Connect an agent**, and in **Settings** enter the supplied **Address**, **This
   computer's name**, and token/password (**Connection key**) in their respective fields (an agent
   name is optional). Select **Save and connect** (0.3.13 and earlier: **Save settings**, then
   **Start connection**).
7. The agent identifies and approves your exact pending device request at the
   Gateway, then verifies that the device is connected.
8. Ask the agent to work on the connected computer. It selects the Node ID and
   uses `remote_computer` for GUI, `exec host=node` for CLI, or `browser target=node`
   for a compatible installed browser. Every route selects the intended node;
   local `computer` still operates the agent pod.

**Running** on the local setup page only means the local process has started.
It does not prove that the Gateway accepted authentication, approved pairing, or
connected the device. Use the Control UI's device/connection state for that.

The Gateway must be reachable from your computer. This guided connection flow
prepares Tailscale on both sides before starting the Node app. The Node package
does not bundle or install Tailscale.
For a plain Gateway listener on a private or Tailscale IP, use `ws://IP:PORT`,
for example `ws://100.64.1.2:18789`. These connections are always enabled, without
a checkbox. Localhost, `.localhost`, and `.local` names also support `ws://`.
Use `wss://` when the actual endpoint provides TLS. Other hostnames,
including Tailscale `.ts.net` names, require TLS in the app; use the Tailscale IP
for plain WebSocket access. Tailscale sign-in does not add TLS to the Gateway.

Node.js and the node-host runtime are included. A browser is not included: remote
browser automation needs a compatible browser installed on the computer. This
package does not run another AI agent or provision a Gateway.

## Desktop access

| Platform | Required environment and setup |
| --- | --- |
| macOS | Allow **ClawPod Node** in Screen & System Audio Recording and Accessibility (Device Control & Data Access on macOS 27). These are normal OS permission requests owned by the installed app. |
| Windows | Use your logged-in, unlocked desktop. No macOS-style permission switch is needed. UAC/secure desktops and elevated windows may reject ordinary input. |
| Linux X11 | A reachable X display and XTest are required. The native helper requires glibc 2.36 or newer, such as Debian 12 or Ubuntu 24.04. |
| Linux Wayland | RemoteDesktop/ScreenCast portals are required. When control starts, choose a screen and approve input in the system sharing dialog. Real compositor validation is still pending. |

On Linux, accessibility `observe` requires a working session D-Bus and AT-SPI.
Missing accessibility services do not establish that screenshot or input is unavailable.

On macOS, use **Open settings** and **Check again** when a permission prompt does
not appear. If the switches are enabled but a fresh check still denies access
after an ad-hoc signed update, remove stale entries and add the current **ClawPod
Node** from Applications. An existing desktop session may need **Reconnect** after
grants change; this restarts the node, so coordinate it with active work.
There is no separate ClawPod Remote Computer app to install or grant permissions.
Desktop permission and Gateway pairing are separate: missing GUI permission does
not prevent configuring the CLI connection.

Clipboard paste on X11 needs a clipboard manager to preserve an existing
clipboard; Wayland paste needs the Clipboard portal. These paste limitations do
not mean all desktop observation or control is unavailable. The macOS permission
label mentions audio, but this release captures screens only.

## Switch monitors during remote desktop work

The agent keeps the explicit Node ID on every `remote_computer` call. After
acquiring the desktop, it switches monitors with a fresh `screenshot` or `observe`
request using `display_id` and omitting `frame_id`. Supplying the old monitor's
frame still returns `STALE_FRAME`. Subsequent inputs use the new response's
`frameId` as `frame_id` and coordinates within `viewport.imageWidth` × `viewport.imageHeight`, including
text-only observations. Do not rescale or add monitor offsets. Zoom attachment
pixels are not input coordinates. Release desktop
control before handing it to the user or another agent session.

Use ClawPod Node **0.2.4 or later** (0.3.19 current) and an updated controlling
Agent. Skill/Harness **0.7.26** supplies the updated guidance; installing it alone
updates neither app.

## Connect one computer to several Agents

Node 0.3.0 and later can keep connections to several Agents at the same time.
Select **Connect an agent** (**+ Add connection** in 0.3.13 and earlier), enter that
Agent's Gateway URL and credential, and
approve the new device request in that Agent's Gateway; each Agent pairs
separately. Each connection has its own state, authentication, work folder,
managed browser profile, and local port range, and starts, reconnects, stops, or
is removed without affecting the others. An optional agent name labels it in
the app only; this computer's name sent to the Agent is unchanged.
Saving an agent that has a key connects or reconnects only that agent.

All connections share the physical keyboard, mouse, and screens. The app does
not sequence desktop input between Agents, so acquire the desktop, act, and
release it promptly. **Remove connection** stops that connection and removes its
saved credentials while keeping device identity and browser profile.

## Daily use and removal

- Closing the setup browser tab leaves the node running.
- **Reconnect** restarts the node using saved settings.
- **Disconnect** (**Stop** in 0.3.13 and earlier) stays in effect after reopening the app or
  signing in again. Choose **Connect** to resume.
- **Open at login** (macOS), **Start with Windows**, or **Open at sign-in** (Linux) under
  **General** uses your logged-in user account; it is not a system service that runs before login.
- Reinstalling the same app preserves its saved settings and device identity.

| Platform | Application | Removal |
| --- | --- | --- |
| Linux | `/opt/clawpod-node` | `sudo dpkg -r clawpod-node` |
| macOS | `/Applications/ClawPod Node.app` | Run `Uninstall ClawPod Node.command` in `Contents/Resources`, then move the app to Trash |
| Windows | `%LOCALAPPDATA%\ClawPodNode` | Uninstall **ClawPod Node** through Installed apps |

On shared Macs, each configured account should run the unregister command before
the shared application is deleted. Uninstallation retains the separate
`.clawpod-node` directory in your home folder for reinstall. It does not modify
your existing `.openclaw` installation. Use the app controls and removal steps above. Do not run both old and new installations for the same intended node
without checking which one is connected.

## Agent-assisted setup

Use the updated `clawpod-node-host` Skill with its linked Harness. For example,
through the agent's `cli_harness` tool, invoke the Harness command `installer.info`
with `platform` and `arch`. The CLI equivalent is:

```sh
clawpod-node-host --json installer info --platform macos --arch arm64
```

The response supplies the selected download, checksum, setup, and management
instructions. The agent should also look up and provide the Gateway host's actual
Tailscale DNS name/IP, the complete reachable WebSocket endpoint, and the actual
Gateway token separately, then show which app fields to fill. Password-mode
Gateways need the active password instead. These deployment values are obtained
with the agent's available tools; they are not part of the public manifest.
Selection is based on the user's computer, not the agent pod.
The Harness includes its release manifest, so this lookup requires neither a
checkout of this repository nor a network request. It does not claim a remote
download or Gateway connection was tested.

## Maintainers

See [release preparation](RELEASING.md). Installer source stays in the Agent
repository. This public repository carries download metadata, capability guidance,
and release assets. The installers contain distributable JavaScript runtime code,
dependencies, and license files; keeping the source repository private does not
hide the code shipped inside an installer.

## Accessibility observations

An `observe` query matches names or readable values, not element roles. Check
`observation.scope`, `complete`, and `reasons`; empty partial results do not prove
absence. Linux Wayland observations remain desktop-wide and coordinate-free.
Nodes without this metadata have unknown completeness. Use screenshots when an
application does not expose useful accessibility information.

Key input uses `text`, such as `Enter`, `meta+a`, or `ctrl+a`; literal multilingual
text uses `paste`. A Chrome installation is not required for remote GUI control.
Use an installed browser, and check compatible executable configuration before
using the separate `browser target=node` route.
