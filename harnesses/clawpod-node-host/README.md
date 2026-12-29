# clawpod-node-host CLI Harness

Guide ClawPod Node app onboarding with three commands. The agent pod already has
Tailscale installed; this Harness checks its connection and initiates sign-in when
needed. Tailscale installation instructions apply to the user's computer.

| Command | Behavior |
| --- | --- |
| `agent.status` | Read agent Tailscale state. `NeedsLogin` asks for sign-in; `Running` advances to computer Tailscale setup. |
| `agent.login` | Return the agent's sign-in link, then recheck status. Already connected agents are unchanged; any other state starts sign-in. |
| `installer.info` | Select an offline installer by the user's OS/CPU and return setup/operation guidance. |

Use these commands through `cli_harness`, or invoke the Python entrypoint:

```sh
python3 clawpod_node_host.py --json agent status
python3 clawpod_node_host.py --json agent login
python3 clawpod_node_host.py --json installer info --platform macos --arch arm64
```

Follow the Skill's eight stages: agent Tailscale sign-in → computer Tailscale
installation/sign-in → OS/CPU confirmation → installer selection → actual Gateway
address/token handoff → user installs/starts Node app → exact device approval and
connection verification → node-tool use. Reuse stages already verified. Device
pairing uses Gateway tools; this Harness neither generates enrollment IDs nor
approves a request by a display name.

`installer.info` performs no network access, authentication, installation, or
state mutation. It reads `installer-manifest.json`, synchronized from
`node/release.json`, and returns the matching installer URL/hash/size. It can run
without Tailscale: stage ordering belongs to the Skill, not metadata lookup.
It reports `remoteAvailability: unchecked`. An optional `--gateway-url` is checked against the
app's root-WebSocket contract; a mismatch is a warning only, and endpoint reachability is not tested.
The agent obtains actual Gateway Tailscale addresses, endpoint, and token/password
with available authorized tools. Follow the Skill to store a missing Gateway secret,
update the same pointer when the active value changes, and reuse it when unchanged.
The main delivers the value to the requesting user through `room_send.useSecrets`,
with the pointer and placeholder in tool arguments and plaintext only in the
delivered room message. Workers report to the main instead of sending to rooms.
Gateway `config.get` and `openclaw config get` redact credentials.

The package uses Python's standard library. `scripts/install.py --bin-dir <dir>`
creates only the local **Harness command wrapper**, for callers wanting a
`clawpod-node-host` executable. It does not generate a node installation script.

Version 0.7.26 selects Node 0.3.19 installers (Linux x64, macOS arm64, Windows x64). On macOS the
app icon no longer shows as noise at small sizes.

Version 0.7.25 selected Node 0.3.18 installers (Linux x64, macOS arm64, Windows x64). On Windows, an
update from the ClawPod desktop app that fails ends with an error at once and can be run again.

Version 0.7.24 selected Node 0.3.17 installers (Linux x64, macOS arm64, Windows x64), which
leave the ClawPod desktop app's call window out of macOS screenshots and release held keys and
mouse buttons when a connection stops (Linux, Windows).

Version 0.7.23 selected Node 0.3.16 installers (Linux x64, macOS arm64, Windows x64), which
also leave out the packages behind code the node host never runs, so they install fewer than
half the files of 0.3.15; node commands, the browser, `remote_computer`, notifications, and
desktop setup are unchanged.
Version 0.7.22 selected Node 0.3.15 installers (Linux x64, macOS arm64, Windows x64), which
carry only the packages the node host can reach, so they are much smaller and install fewer
files; the setup page, connections, and Agent tools are unchanged.
Version 0.7.21 removed local refusals: `agent.login` starts sign-in in any non-`Running`
state (with a warning), an invalid or public plaintext `--gateway-url` is only a
`GATEWAY_URL_NOT_APP_ROOT` warning while the installer is still returned, and `--json`,
`--target`, and installer options on agent commands no longer refuse the call.
Version 0.7.20 selected Node 0.3.14 installers (Linux x64, macOS arm64, Windows x64), whose
setup page is redesigned: **Agents** lists each agent with its real state (**Connect an agent**
adds one), **Save and connect** saves and connects in one step, **Connect**, **Reconnect**, and
**Disconnect** replace Start connection, Reconnect, and Stop, and switches on **General** apply
when changed. The guidance uses these labels and names the 0.3.13 ones for older apps.
Version 0.7.18 selected Node 0.3.13 installers, in which
macOS `type` sends one key event per character, so apps that read one key at a time receive every
character, and a rejected element action returns the new element list even with
`observe_after: none`. The Skill operations reference says when to use `element_click`,
`set_value`, `paste`, or coordinates. Version 0.7.17 selected Node 0.3.12 installers, in which
`remote_computer` can click accessibility elements and set field values by element id
(`element_click`, `set_value`) on macOS, Windows, and Linux nodes that advertise
`remote_computer.v2`; a failed screenshot or observation keeps desktop ownership; and a lost
desktop helper is replaced on the next request. The Skill operations reference describes element
actions. Version 0.7.16 selected Node 0.3.11 installers. On macOS,
the Node service and the tools the Agent runs now run under the ClawPod Node app, so Full Disk
Access and Automation granted to ClawPod Node apply to them; Windows and Linux are unchanged.
Version 0.7.15 selected Node 0.3.10 installers, which
hide (macOS) or minimize (Windows, Linux X11) the notification-selected app the Agent typed into
when its `remote_computer` session ends, so that app's next messages arrive as notifications again.
Version 0.7.14 selected Node 0.3.9 installers, in which each app chosen under This computer > Notifications also chooses which Agent connections
receive its notifications, and the macOS Desktop access page lists Full Disk Access.
Version 0.7.13 selected Node 0.3.8 installers, which
can forward notifications from apps the user selects to the Agent's main session (off by
default) and sign the Windows installer. The setup page adds This computer > Notifications
and Logs, and the authentication field is now **Connection credential** (Agent connections;
This computer > Desktop access, Notifications, Logs, General). Version 0.7.12 selected Node
0.3.7, which recovers automatically from a WebSocket connection attempt that stalls before
the Gateway opens it. Intel Macs are no longer supported: `installer.info` rejects macOS
x64 with `INSTALLER_TARGET_UNSUPPORTED`, and the 0.3.3 Intel fallback list is removed.
Version 0.7.11 selected Node 0.3.6 and described its sidebar setup page. Version 0.7.10 selected Node 0.3.5. Version 0.7.9 selected Node 0.3.4. Version 0.7.8 selected Node 0.3.3 installers and added guidance for its
Connections / This computer tabs and for connecting one computer to several Agents
(Add connection; each Agent pairs separately; the desktop is shared without
automatic input sequencing). Version 0.7.7 added Node 0.2.4 accessibility
completeness, image-coordinate, and key-input guidance. Installer checksums and signing status come from the bundled manifest.
Gateway secret storage, rotation, and room delivery remain unchanged.
Managed CLI and OS-specific Desktop access guidance remain available.
All desktop components are included in ClawPod Node. macOS grants belong to
ClawPod Node; Windows and Linux use their interactive desktop facilities.
The existing automatic private/Tailscale IP `ws://` behavior, token/password
handoff, command schemas, and exact device approval remain unchanged.
Update both Skill and Harness to 0.7.26. Use Node 0.2.4 or later (0.3.19 current)
and an updated controlling Agent for the corrected `remote_computer` behavior.

Node GUI work uses `remote_computer` with an explicit `node`; CLI uses
`exec host=node` with `node`, and browser uses `target=node` with `node`.
To switch monitors, request a fresh screenshot or observe with `display_id` and
omit `frame_id`. The old monitor's frame still returns `STALE_FRAME`. Use the new
response's `frameId` as `frame_id` and coordinates within viewport.imageWidth × viewport.imageHeight for input. Text-only and image observations of the
same display share full-viewport coordinates. Release before handing the desktop
over. The Skill explains acquisition and OS permission recovery. Local
`computer` remains the agent pod desktop. System audio is not captured.

See `TEST.md` for fixture and real-process validation. No live Tailscale account
is changed by the test suite.

For managed CLI, update the controlling Agent as well as Node. Use `exec` with
`host: "node"` and the target `node`, then `process` with the returned handle for
background status, output, terminal input, and cancellation. No SSH is required.

Accessibility queries match names or readable values, not roles. Check the
returned observation scope, completeness, and reasons before treating an empty
result as absence. See the Skill operations reference for partial results and
key input through the text field.
