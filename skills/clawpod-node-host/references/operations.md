# App operations and recovery

Use these controls for the standalone ClawPod Node app.

## Local controls

- Closing the setup browser tab leaves the node running. On macOS, Windows, and Linux, reopening the app opens the setup page in the default browser and reuses its server, including after a silent installer restart. It does not stop the running node.
- The setup page has a sidebar. **Agents** lists each agent with its state (**Connect an agent** adds one; search appears with six or more). An agent's page shows its state with **Connect**, or **Reconnect** and **Disconnect**, and its **Settings** with **Remove connection**. Under **This computer**, **Desktop access** (**Desktop status** on Windows and Linux) checks permissions, **Notifications** chooses apps, **Logs** shows logs and **Copy diagnostics**, and **General** holds login startup, appearance, and language. The page follows the browser language until one is chosen; the choice persists. Node 0.3.13 and earlier name these **Agent connections**, **+ Add connection**, **Connection settings**, **Start connection**, and **Stop**.
- **Reconnect** restarts the node using saved settings.
- Saving an agent that has a key also connects it, and the button says so: **Save and connect**, **Save and reconnect** for a connected agent, or **Save** when no key will be kept. Switches on **General** apply when changed and restart no connection.
- **Disconnect** persists across reopening the app and signing in again. Select **Connect** to reconnect.
- **Open at login** (macOS), **Start with Windows**, or **Open at sign-in** (Linux) under **This computer** › **General** registers startup for the current user and their logged-in desktop as soon as it is switched; it resumes only agents left connected. It is not a pre-login system/root service.
- A blank **Connection key** (or **Password**) field keeps the saved value only when the sign-in method is unchanged. Switching methods requires a new value. Under **More options**, checking **Delete the saved key when saving** and saving deletes the key and disconnects that agent.

Read timestamped local errors, check the saved endpoint/authentication mode, and compare with Gateway device status. Keep diagnostic evidence redacted. When the requesting user needs the active credential to reconnect, verify that the saved Gateway secret still matches the active credential, update the same pointer if it changed, and deliver it with `room_send.useSecrets` as described in [onboarding](onboarding.md). Tell the user to save the updated value in Node before reconnecting. Local **Running** alone does not prove connection. Use `node-connect` when available for failures to connect or pair after correct setup.

## State, upgrade, and removal

The app keeps settings, Gateway authentication, device identity, and CLI state under `~/.clawpod-node` (`%USERPROFILE%\.clawpod-node` on Windows). It does not migrate or modify `~/.openclaw` or existing OpenClaw services.

| Platform | Application | Login startup | Removal |
| --- | --- | --- | --- |
| Linux | `/opt/clawpod-node` | systemd user unit `clawpod-node.service` | `sudo dpkg -r clawpod-node` |
| macOS | `/Applications/ClawPod Node.app` | LaunchAgent `cloud.clawpod.node` | Run `Uninstall ClawPod Node.command` in the app's `Contents/Resources`, then move the app to Trash. |
| Windows | `%LOCALAPPDATA%\ClawPodNode` | Scheduled task `ClawPod Node <account hash>` | Use Installed apps. |

On a shared Mac, each configured account must run the unregister command before the shared app is moved to Trash; that command unregisters only the current account.

Upgrades stop app processes before replacing files, preserve settings and identity, and attempt to resume previously active users. Removal unregisters startup and removes application files while retaining user settings for reinstall. Explain that preserving the state also preserves saved authentication and paired identity. Remove the separate app state directory only when the user's requested removal includes discarding those values; do not delete it as a routine repair or touch `~/.openclaw`.

Use installer `0.3.15` and Skill/Harness `0.7.22`. Intel Macs are not supported. Node 0.2.4 or later provides the accessibility observation update; 0.3.0 or later supports several Agent connections. An app upgrade uses a matching installer. Updating this capability alone does not upgrade an installed Node or the Gateway Agent.


## Several Agents on one computer

Node 0.3.0 and later keep connections to several Agents at once. To add this
Agent to a computer already connected elsewhere, the user selects **Connect an
agent** (**Add connection** in 0.3.13 and earlier) and enters this Agent's Gateway
URL and credential, then this Agent
approves the exact new device request in its own Gateway. Each connection has
its own state, authentication, work folder, managed browser profile, and local
port range; start, reconnect, stop, credential changes, and removal affect only
that connection. An optional **Agent name** (**Connection name** in 0.3.13 and
earlier) labels it in the app only; **This computer's name**, which the Agent sees, is unchanged and can repeat across
connections, so pair by device/request identity. On app login startup only
connections that were running resume.

**Remove connection** stops only the selected connection and removes its saved
credentials; device identity and browser profile stay. Removing the default
connection leaves it unconfigured. All connections share the physical keyboard,
mouse, screens, and any browser session the user explicitly chose. The app does
not sequence desktop input between Agents: check `status`, acquire, act on fresh
frames, and release promptly so another Agent can work.

## Use the selected node

Use `nodes` with `action: "status"` to identify the connected Node ID. Inspect
its advertised capabilities; an older Gateway Agent or Node may not provide
`remote_computer` even though CLI commands work.

- GUI: call `remote_computer` with `action: "status"` and `node`, then `acquire` with the same `node`. Use the returned `frameId` as `frame_id` for input. Select the initial `display_id` when acquiring if needed. Keep `node` on every call and `release` when finished or handing the desktop over.
- CLI: use `exec` with `host: "node"` and the selected `node`. No SSH server is needed. On macOS/Linux use `/bin/sh` syntax; on Windows use `cmd.exe` syntax or explicitly invoke PowerShell.
- Browser: use `browser` with `target: "node"` and `node`. The node needs a compatible installed browser and browser proxy capability.

`computer` always targets the agent pod, not the connected computer. Desktop
ownership coordinates `remote_computer` calls; it does not lock unrelated CLI or
browser work. People and other tools can change the screen, so inspect fresh
observations before acting. Main agents and workers must use their own acquisition
and returned frame; release the desktop before another session takes over.

### Switch monitors and keep coordinates aligned

Use Node **0.2.4 or later** (0.3.15 current) and an updated controlling Agent. Updating the
Skill/Harness alone changes guidance and installer lookup, not either runtime.

1. Keep the explicit `node` on every `remote_computer` call. Use `status` to
   identify available display IDs, then acquire the intended desktop.
2. To switch monitors while holding the desktop, request a fresh `screenshot` or
   `observe` with the target `display_id` and **omit `frame_id`** on that request.
   Supplying the old monitor's frame still correctly returns `STALE_FRAME`.
   Use the new response's `frameId` as `frame_id` and its viewport coordinates
   for subsequent inputs; do not reuse the old monitor's frame or coordinates.
3. Use coordinates in the returned image: `viewport.imageWidth` × `viewport.imageHeight`. Do not rescale them to native screen dimensions or add a monitor offset. On the same display, text-only
   and image observations use the same viewport coordinate space with this
   update. Zoom attachment pixels are not full-viewport coordinates. Refresh the
   observation after display layout or resolution changes.
4. Release the desktop before handing it to the user or another session.

To fill or replace a text field's whole content, use `set_value` (see
[Operate elements by id](#operate-elements-by-id)). To insert text at the cursor,
use `paste`; it handles Korean, English, and other multilingual text. A successful
input response means input was delivered, not that the app accepted or saved it.
System audio and microphone capture are not included.

Linux accessibility `observe` requires a working session D-Bus and AT-SPI.
Missing accessibility services do not establish that screenshot or input is unavailable.

X11 needs a clipboard manager to preserve an existing clipboard during paste;
Wayland paste needs a Clipboard portal. If paste reports unavailable, distinguish
that from screenshot or other input availability instead of declaring the whole
desktop unavailable.

## Managed CLI execution

Update both the controlling Agent and ClawPod Node for managed execution. Node
0.2.1 and later advertise `system.process`; older nodes retain synchronous commands.
Use `background: true` for background work or `pty: true` for terminal programs.
When `exec` returns a running `sessionId`, use `process` with that handle for
status, logs, input, EOF, or cancellation. The handle keeps the selected node;
never replace this route with SSH or a command on the agent pod.

Worker completion returns to the worker that started the command, including
successful commands with no output. Cancellation/reset stops owned remote work.
A lost connection or restart invalidates process handles; inspect the actual
result before rerunning a command that may already have changed the computer.
GUI control and browser routing remain independent of this CLI lifecycle.

## Read accessibility results correctly

`observe.query` matches an element's name or readable value, ignoring case. It is
not a role selector: a query such as `textbox` does not find every text field.
Protected values are excluded. Use an unfiltered observation or a screenshot
when the app exposes insufficient accessibility information.

With Node 0.2.4 or later and an updated Agent, check `observation.scope`, `complete`, and
`reasons`. A complete result covers only the reported application, window, or
desktop scope. Elements with verified bounds are filtered to the selected display;
Wayland reports desktop-wide text without coordinates. A partial result can still contain useful
elements; an empty partial result does not prove there is no matching element.
Older nodes without this metadata have unknown completeness. Query a known name
or value, inspect the focused window, or use a screenshot instead of repeating
an unchanged unsuccessful query.

## Operate elements by id

With Node 0.3.12 or later and an Agent that supports it (the node advertises
`remote_computer.v2`), observe elements also have `id` and `actions`, and numeric
elements show their value.

- Get ids with `observe`; `query` lists only matching elements, so omit it to find
  unnamed text fields.
- To press a button, checkbox, menu item, or tab, use `element_click` with its id
  instead of a coordinate click.
- To fill or replace a whole text field, use `set_value`; it replaces the field's
  content. To insert text at the cursor, use `paste`.
- For drag, hover, right-click, or double-click, use coordinate actions. To press
  an element that lists no actions, `left_click` its coordinate.
- `element_click` with `element_id` runs an element's action. `element_action`
  names one from `actions`; otherwise the first click-like action is used.
- `set_value` with `element_id` writes text into a text field without key presses,
  so Korean and any other language or symbol go in as written, or sets the number
  of a numeric element. Empty text clears the field. For a stored secret, pass
  `secretPointerId` instead of `text`. It does not move focus; to submit,
  `element_click` the form's submit button, or `left_click` the field and press
  Enter.
- Read `elementResults`: `verified`, `not_applied`, or `unverified`. For
  `not_applied`, `left_click` the field, select its text, and use `paste`.
- An id from an earlier observation works while that element is unchanged. If it
  changed, the result is `ELEMENT_STALE` with a fresh element list; use the new ids.
- Older nodes have no element ids; use coordinates and `paste` there.

A failed screenshot or observation that sent no input keeps desktop ownership;
continue with the returned or previous frame. If the desktop helper stops
responding, ClawPod Node starts a new one on the next request, so the app does
not need a restart. On Linux, `observe.query` matches element names only, because
observations do not read text field contents.

For key input, use `text`, for example
`remote_computer({action: "key", node: NODE_ID, frame_id: FRAME_ID, text: "Enter"})`.
The same field accepts shortcuts such as `meta+a` on macOS or `ctrl+a` on
Windows/Linux. To insert multilingual text at the cursor, use `paste` with `text`.
With Node 0.3.13 or later, macOS `type` sends every character to apps that read one
key at a time, such as calculators.

A missing Chrome installation is not a remote desktop failure. Use an installed
browser through `remote_computer`, or check compatible executable configuration
before using `browser` with `target: "node"`; do not assume Chrome is installed.
