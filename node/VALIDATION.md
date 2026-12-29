# ClawPod Node 0.3.19 validation scope

Only the macOS app icon changed from 0.3.18: the three entries that macOS misread at 16 to 32 points on
standard-resolution displays are gone, and it scales a larger one down. Node commands, the browser,
`remote_computer` actions, notifications, the setup page, saved settings, and the Agent tools are
unchanged. Agent runtime and installers built from `d876dafe77f9d026cf8cbf2020f6c25dafc36536`, Node.js 24.15.0. Skill/Harness version:
`0.7.26`. Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes
and SHA-256 values.

- Shipped targets: Linux x64 (DEB, 9,296 payload files), macOS Apple Silicon (PKG, 9,238), Windows
  x64 (EXE, 9,251). Intel Macs are not supported.
- Icon: drawn through macOS 27.3's icon service from the signed app of the final PKG at 16, 20, 24, 32,
  48 and 64 points, standard and Retina, without noise. A test app that showed the 0.3.18 icon showed the
  new one after its files and folder date were replaced, as the macOS Installer does.
- The build's excluded-edge, load-site, package-exemption, closed-world, node-pty and sharp/libvips
  checks passed for the three targets. The release trace gate matched the reviewed record on the
  Linux payload (13 scenarios).
- Node tests: 145 passed (22 default skips). Browser UI tests against the packaged Linux payload: 14
  passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.18 -> 0.3.19 upgrade while running
  with saved settings, authentication and `notifications.json` preserved byte for byte.
- Extracted Linux and Windows installers equal their payloads. License notices match
  `agent/dependency-inventory.json` for the three payloads.
- Windows: installer, uninstaller, notification identity package and desktop helper are Authenticode
  signed by Wondermove Co.,Ltd (DigiCert, timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the app
  and the PKG, stapling, Gatekeeper, `codesign --verify --deep --strict`. The signed runtime, native
  modules, a node-pty spawn, a sharp resize and the Agent CLI ran in place.

Not tested in this release: installation, upgrade, removal, app launch and login startup on a real
Mac or Windows device; the icon on macOS before 27.3; every node command, element actions,
notifications and the browser on real macOS and Windows desktops; production Gateway pairing; the full
monorepo test suite.

# ClawPod Node 0.3.18 validation scope (previous release)

Only the Windows installer changed from 0.3.17: a silent install that fails ends with an error instead
of a message window, `version.json` is copied last, so a half-finished install is not taken for the
new version, and an install whose `node.exe` does not start can be repaired by installing again. Node commands, the browser, `remote_computer` actions, notifications, the setup page,
saved settings, and the Agent tools are unchanged. Agent runtime and installers built from
`0224e200641610f3ef113e4304ad57934fccfcc2`, Node.js 24.15.0. Skill/Harness version: `0.7.25`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

- Shipped targets: Linux x64 (DEB, 9,296 payload files), macOS Apple Silicon (PKG, 9,238), Windows
  x64 (EXE, 9,251). Intel Macs are not supported.
- The build's excluded-edge, load-site, package-exemption, closed-world, node-pty and sharp/libvips
  checks passed for the three targets. The release trace gate matched the reviewed record on the
  Linux payload (13 scenarios).
- Node tests: 145 passed (22 default skips). Browser UI tests against the packaged Linux payload: 14
  passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.17 -> 0.3.18 upgrade while running
  with two saved connections and a notification app targeting only the default connection: settings,
  authentication and `notifications.json` preserved byte for byte.
- Extracted Linux and Windows installers equal their payloads. License notices match
  `agent/dependency-inventory.json` for the three payloads.
- Windows: installer, uninstaller, notification identity package (`0.3.18.0`) and desktop helper are
  Authenticode signed by Wondermove Co.,Ltd (DigiCert, timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the app
  and the PKG, stapling, Gatekeeper, `codesign --verify --deep --strict`, entitlements and usage
  descriptions as in 0.3.17. The signed runtime, native modules, a node-pty spawn, a sharp resize and
  the Agent CLI ran in place.

Not tested in this release: installation, upgrade, removal, app launch and login startup on a real
Mac; every node command, element actions, notifications and the browser on real macOS and Windows
desktops; production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.17 validation scope

macOS screenshots leave out the call window of the ClawPod desktop app; keys and mouse buttons that
an agent holds are released when its connection stops or the node quits (Linux, Windows). Node
commands, the browser, `remote_computer` actions, notifications, the setup page, saved settings, and
the Agent tools are unchanged. Agent runtime and installers built from
`df6ca2071124c167cd8ceaae1d99734532b4b6fc`, Node.js 24.15.0. Skill/Harness version: `0.7.24`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

- Shipped targets: Linux x64 (DEB, 9,296 payload files), macOS Apple Silicon (PKG, 9,238), Windows
  x64 (EXE, 9,251). Intel Macs are not supported.
- The build's excluded-edge, load-site, package-exemption, closed-world, node-pty and sharp/libvips
  checks passed for the three targets. The release trace gate matched the reviewed record on the
  Linux payload (13 scenarios).
- Native helpers: the Linux helper was rebuilt in a Debian 12 container (minimum glibc **2.36**;
  `libblkid` and `libmount` differ from 0.3.16 by a Debian package update); the Windows helper source
  is unchanged and was rebuilt; the macOS helper was rebuilt on the Mac build host, where the macOS
  text input regression test passed.
- Held keys: SIGTERM left Shift and the left button pressed with the 0.3.16 helper in Xvfb, and both
  are released with this source. On Windows the node tells the helper to release and waits 0.5 s
  before it ends it; not run on a Windows desktop.
- Call window: a separate program with the same ScreenCaptureKit filter showed the screen below the
  window; on a real Mac the app's window carries the expected name and bundle id. Not run with this
  installer.
- Node tests: 144 passed (22 default skips). Browser UI tests against the packaged Linux payload: 14
  passed. The node protocol test passed against the Linux payload.
- Linux: offline fresh install, reinstall and removal; offline 0.3.16 -> 0.3.17 upgrade while running
  with two saved connections and a notification app targeting only the default connection: settings,
  authentication and `notifications.json` preserved byte for byte (9,296 installed files, equal to
  the payload).
- Extracted Linux and Windows installers equal their payloads. License notices match
  `agent/dependency-inventory.json` for the three payloads.
- Windows: installer, uninstaller, notification identity package (`0.3.17.0`) and desktop helper are
  Authenticode signed by Wondermove Co.,Ltd with the certificate renewed on 2026-12-29 (DigiCert,
  timestamped; same subject as before).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the app
  and the PKG, stapling, Gatekeeper, `codesign --verify --deep --strict`, entitlements and usage
  descriptions as in 0.3.16. The signed runtime, native modules, a node-pty spawn, a sharp resize and
  the Agent CLI ran in place.

Not tested in this release: installation, upgrade, removal, app launch and login startup on a real
Mac or Windows device; every node command, element actions, notifications and the browser on real
macOS and Windows desktops; production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.16 validation scope

The installers also leave out the packages behind code the node host never runs: the other CLI
commands, model streams, PDF and web parsing, image understanding, the memory index, and the MCP
SDK's server parts (reviewed exclusion tables, each entry with its proof; the build fails when a
proof goes stale). Node commands, the browser, `remote_computer`, notifications, desktop setup,
saved settings, and the Agent tools are unchanged. Agent runtime and installers built from
`cb166c7ba63f7506003b29e2c263260547cdf056`, Node.js 24.15.0. Skill/Harness version: `0.7.23`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

| Target | Installer 0.3.15 → 0.3.16 | Payload files 0.3.15 → 0.3.16 | Payload bytes 0.3.15 → 0.3.16 |
| --- | ---: | ---: | ---: |
| Linux x64 DEB | 94,307,996 → 58,030,372 | 20,613 → 9,329 | 424.4 MB → 256.8 MB |
| macOS arm64 PKG | 121,342,481 → 70,354,722 | 20,554 → 9,271 | 383.5 MB → 230.2 MB |
| Windows x64 EXE | 128,959,096 → 98,211,552 | 20,570 → 9,284 | 582.9 MB → 404.4 MB |

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- The build's excluded-edge, load-site, package-exemption, closed-world, node-pty and
  sharp/libvips checks passed for every shipped target (157 packages; 156 on Windows), and for a
  `darwin-x64` payload-only run, which stops at its missing native helper (not shipped).
- Release trace gate on the Linux payload: 13 node host scenarios (every system command, PTY,
  `remote_computer`, a headless browser session with a sharp-resized screenshot and the `user`
  profile, channel/provider tokens in the environment, preserved and invalid config, refused,
  `wss` fingerprint, wrong fingerprint and `NODE_EXTRA_CA_CERTS` gateways, CLI help/version,
  desktop readiness) matched the reviewed record: same command results, no new failed module
  resolution, no new probe of a missing file.
- Native helper sources are unchanged since 0.3.15. The Linux helper rebuilt in a Debian 12
  container is identical to 0.3.15 (minimum glibc **2.36**); the Windows helper was rebuilt with
  the bundled .NET 8 SDK and the sparse package identity; the macOS helper was rebuilt on the Mac
  build host, where the macOS text input regression test passed.
- Node tests: 143 passed (22 default skips). Browser UI tests against the packaged Linux payload
  in headless Chromium: 14 passed. The node protocol test (`payload.test.mjs`) passed against the
  Linux payload.
- Linux: offline fresh install, the node protocol, reinstall and removal; offline 0.3.15 → 0.3.16
  upgrade while running with two saved connections and a notification app targeting only the
  default connection: settings, authentication and `notifications.json` preserved byte for byte,
  the app still targets only the default connection, and files the new package no longer carries
  (for example `pdfjs-dist`, `openai`, `hono`, `linkedom`, `sqlite-vec`, unreached plugin
  scripts) are gone (9,329 installed files, equal to the payload).
- Extracted contents of the three platform installers compared with their payloads; no build
  intermediates or build-machine paths in any payload; the macOS PKG archive table, scripts and
  payload record root only, with no AppleDouble entries and `agent/native` 0755. The Windows
  installer removes `app`, `agent`, `runtime`, `service` and `identity` before installing and
  on uninstall, which covers every payload directory.
- License notices: in each payload every shipped package is listed in
  `agent/dependency-inventory.json` with its package name, version and license, keeps the same
  license files as its installed source copy, and `runtime/LICENSE`, `agent/LICENSE` and
  `THIRD-PARTY-NOTICES.md` are present.
- Windows: installer, uninstaller, notification identity package (`0.3.16.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper; `codesign --verify --deep --strict` on the expanded app.
  `Contents/MacOS/ClawPodNode` has exactly `com.apple.security.automation.apple-events = true`,
  `runtime/bin/node` keeps its five `com.apple.security.cs.*` entitlements, and Info.plist has
  `NSAppleEventsUsageDescription` and `NSLocalNetworkUsageDescription`. In the expanded app the
  signed runtime (JIT, WebAssembly), native modules (sharp, node-pty), Agent CLI, a node-pty spawn
  (its `spawn-helper` keeps the exec bit and its signature) and a sharp resize ran in place.

Not tested in this release: on a real Mac, install, upgrade over 0.3.15, removal, app launch and
login startup (including the installed file count and `codesign --verify --deep --strict` after an
upgrade); on a Windows device, installation, upgrade over 0.3.15, removal, install time compared
with 0.3.15, the ConPTY worker, notification access consent and identity registration; PTY,
browser session and `user` profile, sharp, `remote_computer`, notifications and desktop readiness
on real macOS and Windows desktops; the macOS `--serve` supervisor smoke; element actions,
hide/minimize on release and real notification forwarding on real desktops; `wss` with a
certificate fingerprint and the `NODE_EXTRA_CA_CERTS` respawn on macOS and Windows; production
Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.15 validation scope (previous release)

The installers carry only the packages the node host can reach (with their dependencies), without
docs, source maps, type declarations, Gateway-only parts, or the Node.js C headers; the node host
no longer turns on plugins because of environment variables or config keys. The setup page,
connections, saved settings, and the Agent tools are unchanged. Agent runtime and installers built
from `a306a805e4db6809d756514a32dd6ca267e7f12c`, Node.js 24.15.0. Skill/Harness version: `0.7.22`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

| Target | Installer 0.3.14 → 0.3.15 | Payload files 0.3.14 → 0.3.15 | Payload bytes 0.3.14 → 0.3.15 |
| --- | ---: | ---: | ---: |
| Linux x64 DEB | 175,883,540 → 94,307,996 | 69,622 → 20,613 | 981.0 MB → 424.4 MB |
| macOS arm64 PKG | 262,720,442 → 121,342,481 | 69,563 → 20,554 | 900.7 MB → 383.5 MB |
| Windows x64 EXE | 206,562,632 → 128,959,096 | 66,853 → 20,570 | 1,090.8 MB → 582.9 MB |

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- The build's load-site, closed-world, node-pty and sharp/libvips checks passed for every
  shipped target (and for a `darwin-x64` payload-only run, which stops at its missing native
  helper; not shipped).
- All three native helpers were rebuilt from this source: Linux in a Debian 12 container (minimum
  glibc **2.36**), Windows with the bundled .NET 8 SDK and the sparse package identity, macOS on
  the Mac build host. The macOS text input regression test passed on the build host.
- Node tests: 132 passed (20 default skips). Browser UI tests against the packaged Linux payload
  in headless Chromium: 14 passed. The node protocol test (`payload.test.mjs`) passed against the
  Linux payload.
- Linux: offline fresh install, the node protocol, reinstall and removal; offline 0.3.14 → 0.3.15
  upgrade while running with two saved connections and a notification app targeting only the
  default connection: settings, authentication and `notifications.json` preserved byte for byte,
  the app still targets only the default connection, and files the new package no longer carries
  (for example `@lancedb`, `docs`, `runtime/include`) are gone (20,613 installed files, equal to
  the payload).
- Extracted contents of the three platform installers compared with their payloads; no build
  intermediates or build-machine paths in any payload; the macOS PKG archive table, scripts and
  payload record root only, with no AppleDouble entries and `agent/native` 0755. The Windows
  installer removes `app`, `agent`, `runtime`, `service` and `identity` before installing and
  on uninstall, which covers every payload directory.
- License notices: in each payload every shipped package is listed in
  `agent/dependency-inventory.json` with its package name, version and license, keeps the same
  license files as its installed source copy, and `runtime/LICENSE`, `agent/LICENSE` and
  `THIRD-PARTY-NOTICES.md` are present.
- Windows: installer, uninstaller, notification identity package (`0.3.15.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper; `codesign --verify --deep --strict` on the expanded app.
  `Contents/MacOS/ClawPodNode` has exactly `com.apple.security.automation.apple-events = true`,
  `runtime/bin/node` keeps its five `com.apple.security.cs.*` entitlements, and Info.plist has
  `NSAppleEventsUsageDescription` and `NSLocalNetworkUsageDescription`. In the expanded app the
  signed runtime (JIT, WebAssembly), native modules, Agent CLI, a node-pty spawn (its
  `spawn-helper` keeps the exec bit and its signature) and a sharp resize ran in place.

Not tested in this release: on a real Mac, install, upgrade over 0.3.14, removal, app launch and
login startup (including the installed file count and `codesign --verify --deep --strict` after an
upgrade); on a Windows device, installation, upgrade, removal, install time compared with 0.3.14,
the ConPTY worker, notification access consent and identity registration; the macOS `--serve`
supervisor smoke; element actions, hide/minimize on release and real notification forwarding on
real desktops; browser automation through the node against a real browser, including the `user`
profile through the bundled `npx`; `wss` with a certificate fingerprint and the
`NODE_EXTRA_CA_CERTS` respawn; production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.14 validation scope (previous release)

The setup page is redesigned for people who aren't developers: light, dark, and automatic themes;
an **Agents** list with each agent's real state and a plain cause when it can't connect; an
address accepted as pasted; **Save and connect**; **Connect**, **Reconnect**, and **Disconnect**;
switches that apply when changed; notification app choices saved as they are made without
restarting a running reader; logs folded by section. Connections, saved settings, and the Agent
tools are unchanged. Agent runtime and installers built from
`3853d43012e0b409fbba3823b3fb034b23f52526`, Node.js 24.15.0. Skill/Harness version: `0.7.19`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- All three native helpers were rebuilt from this source: Linux in a Debian 12 container (minimum
  glibc **2.36**), Windows with the bundled .NET 8 SDK and the sparse package identity, macOS on
  the Mac build host. The macOS text input regression test passed on the build host.
- Node tests: 101 passed (20 default skips). Browser UI tests against the packaged Linux payload
  in headless Chromium: 14 passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.13 → 0.3.14 upgrade while
  running with two saved connections and a notification app targeting only the default
  connection: settings, authentication and `notifications.json` preserved byte for byte, and the
  app still targets only the default connection.
- Extracted contents of the three platform installers compared with their payloads; no build
  intermediates or build-machine paths in any payload; the macOS PKG archive table, scripts and
  payload record root only, with no AppleDouble entries and `agent/native` 0755.
- Windows: installer, uninstaller, notification identity package (`0.3.14.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper. In the expanded PKG, `Contents/MacOS/ClawPodNode` has
  exactly `com.apple.security.automation.apple-events = true`, `runtime/bin/node` keeps its five
  `com.apple.security.cs.*` entitlements, and Info.plist has `NSAppleEventsUsageDescription` and
  `NSLocalNetworkUsageDescription`. The signed runtime, native modules and Agent CLI ran in place.

Not tested in this release: the new setup page in a browser on a real Mac, Windows or Linux
desktop from these installers (only headless tests against the Linux payload); element actions
and per-character `type` on real desktops; on a real Mac, install, upgrade, removal, app launch
and login startup; the macOS `--serve` supervisor smoke was not rerun; native Windows
installation/execution, notification access consent and identity registration; hide/minimize on
release and real notification forwarding on each OS; browser automation through the node against
a real browser; production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.13 validation scope (previous release)

macOS `type` sends one key event per character, so apps that read one key at a time (such as
Calculator) receive every character; CRLF is two events and characters longer than one event are
split without breaking surrogate pairs. A rejected element action returns the new element list
(a text observation) also with `observe_after: none`. Windows and Linux typing is unchanged.
The bundled Agent runtime includes the updated element action guidance. Agent runtime and
installers built from `a183a0e3a03ef55c0124e43036c3cb2eacfffcb3`, Node.js 24.15.0.
Skill/Harness version: `0.7.18`. Recorded from `release.json`; `prepare_release.py check`
matched the three installers' bytes and SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- All three native helpers were rebuilt from this source: Linux in a Debian 12 container (minimum
  glibc **2.36**), Windows with the bundled .NET 8 SDK and the sparse package identity, macOS on
  the Mac build host (macOS 27.2.1). The macOS text input regression test
  (`node/test/native-text-input-macos.swift`) passed on the build host.
- Node tests: 95 passed (16 default skips). Packaged browser UI tests: 10 passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.12 → 0.3.13 upgrade while
  running with two saved connections and a notification app targeting only the default
  connection: settings, authentication and `notifications.json` preserved byte for byte, and the
  app still targets only the default connection.
- Extracted contents of the three platform installers compared with their payloads; no node-gyp
  build intermediates or build-machine paths in any payload; the macOS PKG archive table, scripts
  and payload record root only, with no AppleDouble entries and `agent/native` 0755.
- Windows: installer, uninstaller, notification identity package (`0.3.13.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper. In the expanded PKG, `Contents/MacOS/ClawPodNode` has
  exactly `com.apple.security.automation.apple-events = true`, `runtime/bin/node` keeps its five
  `com.apple.security.cs.*` entitlements, and Info.plist has `NSAppleEventsUsageDescription` and
  `NSLocalNetworkUsageDescription`. The signed runtime, native modules and Agent CLI ran in place.

Not tested in this release: per-character `type` into Calculator or other apps on a real Mac from
this installer (only the Swift regression test); element actions from these installers on real
macOS, Windows or Linux desktops; on a real Mac, install, upgrade, removal, app launch and login
startup; the macOS `--serve` supervisor smoke was not rerun; native Windows installation/execution,
notification access consent and identity registration; hide/minimize on release and real
notification forwarding on each OS; browser automation through the node against a real browser;
production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.12 validation scope (previous release)

Remote computer element actions: `remote_computer` can click accessibility elements and set
field values by element id (`element_click`, `set_value`) on macOS (AX), Windows (UI Automation),
and Linux (AT-SPI) nodes that advertise `remote_computer.v2`. A failed screenshot or observation
keeps desktop ownership, a lost desktop helper is replaced on the next request, Windows error
codes are normalized, macOS zoom keeps Retina resolution, and Linux observations no longer read
text field contents. The bundled Agent runtime includes the browser element-bound ref fixes.
Agent runtime and installers built from `71c523db7ff6f9fb5c17c8cab977c106417a85c7`, Node.js
24.15.0. Skill/Harness version: `0.7.17`. Recorded from `release.json`;
`prepare_release.py check` matched the three installers' bytes and SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- All three native helpers were rebuilt from this source: Linux in a Debian 12 container (minimum
  glibc **2.36**), Windows with the bundled .NET 8 SDK and the sparse package identity, macOS on
  the Mac build host (macOS 27.2.1).
- Node tests: 95 passed (16 default skips). Packaged browser UI tests: 10 passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.11 → 0.3.12 upgrade while
  running with two saved connections and a notification app targeting only the default
  connection: settings, authentication and `notifications.json` preserved byte for byte, and the
  app still targets only the default connection.
- Extracted contents of the three platform installers compared with their payloads; no node-gyp
  build intermediates or build-machine paths in any payload; the bundled Agent runtime contains
  `remote_computer.v2`; the macOS PKG archive table, scripts and payload record root only, with no
  AppleDouble entries and `agent/native` 0755.
- Windows: installer, uninstaller, notification identity package (`0.3.12.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper. In the expanded PKG, `Contents/MacOS/ClawPodNode` has
  exactly `com.apple.security.automation.apple-events = true`, `runtime/bin/node` keeps its five
  `com.apple.security.cs.*` entitlements, and Info.plist has `NSAppleEventsUsageDescription` and
  `NSLocalNetworkUsageDescription`. The signed runtime, native modules and Agent CLI ran in place.

Not tested in this release: element actions from these installers on real macOS, Windows or Linux
desktops (Linux was checked during development with Xvfb, AT-SPI and GTK4 in a container; Windows
and macOS helpers by standalone checks only); on a real Mac, install, upgrade, removal, app launch
and login startup; the macOS `--serve` supervisor smoke was not rerun; native Windows
installation/execution, notification access consent and identity registration; hide/minimize on
release and real notification forwarding on each OS; browser automation through the node against
a real browser; production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.11 validation scope

macOS permission attribution: the Node service and the tools the Agent runs on a Mac run under the
ClawPod Node app (the login item runs `Contents/MacOS/ClawPodNode --serve`, and the restart after
installing opens the app), so Full Disk Access and Automation granted to ClawPod Node apply to them
and permission prompts name ClawPod Node. The app executable carries the Apple Events entitlement
and Info.plist declares Apple Events and local network usage descriptions. Windows and Linux are
unchanged. Agent runtime and installers built from `bfcd87803691bed4c2d273d872f1822fae514500`,
Node.js 24.15.0. Skill/Harness version: `0.7.16`. Recorded from `release.json`;
`prepare_release.py check` matched the three installers' bytes and SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- All three native helpers were rebuilt from this source: Linux in a Debian 12 container (minimum
  glibc **2.36**), Windows with the bundled .NET 8 SDK and the sparse package identity, macOS on
  the Mac build host.
- Node tests: 95 passed (16 default skips). Packaged browser UI tests: 10 passed.
- macOS supervisor smoke (`node/test/macos-open-settings-smoke.py`) on the Mac build host
  (macOS 27.2.1) with an isolated fixture app compiled from the same app delegate source: quiet
  start, repeated reopen, quiet flag handling, and the `--serve` supervisor (child exit status,
  SIGTERM forwarding, no LaunchServices registration, opening the app while it runs) passed. The
  run used a copy in which the Finder reopen call `open -a` was changed to `open -g -a` so the
  test did not take focus on that computer.
- Linux: offline fresh install, reinstall and removal; offline 0.3.10 → 0.3.11 upgrade while
  running with two saved connections and a notification app targeting only the default
  connection: settings, authentication and `notifications.json` preserved byte for byte, and the
  app still targets only the default connection.
- Extracted contents of the three platform installers compared with their payloads; no node-gyp
  build intermediates or build-machine paths in any payload; the macOS PKG archive table, scripts
  and payload record root only, with no AppleDouble entries and `agent/native` 0755.
- Windows: installer, uninstaller, notification identity package (`0.3.11.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper. In the expanded PKG, `Contents/MacOS/ClawPodNode` has
  exactly `com.apple.security.automation.apple-events = true`, `runtime/bin/node` keeps its five
  `com.apple.security.cs.*` entitlements, and Info.plist has `NSAppleEventsUsageDescription` and
  `NSLocalNetworkUsageDescription`. The signed runtime, native modules and Agent CLI ran in place.

Not tested in this release: on a real Mac, install, upgrade (including the login item rewrite),
removal, app launch and login startup, the permission prompts naming ClawPod Node, and Full Disk
Access and Automation applying to the tools the Agent runs (pending device verification); native
Windows installation/execution, notification access consent and identity registration;
hide/minimize on release and real notification forwarding on each OS; production Gateway pairing;
the full monorepo test suite.

# ClawPod Node 0.3.10 validation scope

Hide-on-release: when a `remote_computer` session ends, the app the Agent last typed into is hidden
(macOS) or minimized (Windows, Linux X11) if it is still in front and is selected for notification
forwarding, so its next messages arrive as notifications again. Pointer-only and look-only sessions,
other apps, nodes without notification forwarding and Linux Wayland are unchanged; a minimize can
be delayed on a hung window without delaying the release. Agent runtime and installers built from
`6d266658aa0c9da9f6dc4cd1a49d3aec06396aaf`, Node.js 24.15.0. Skill/Harness version: `0.7.15`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- All three native helpers were rebuilt for this change: Linux in a Debian 12 container (minimum
  glibc **2.36**), Windows with the bundled .NET 8 SDK and the sparse package identity, macOS on
  the Mac build host.
- Node tests: 91 passed (16 default skips). Packaged browser UI tests: 10 passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.9 → 0.3.10 upgrade while
  running with two saved connections and a 0.3.9 notification app targeting only the default
  connection: settings, authentication and `notifications.json` preserved byte for byte, and the
  app still targets only the default connection.
- Extracted contents of the three platform installers compared with their payloads; no node-gyp
  build intermediates or build-machine paths in any payload; the macOS PKG archive table, scripts
  and payload record root only, with no AppleDouble entries and `agent/native` 0755.
- Windows: installer, uninstaller, notification identity package (`0.3.10.0`, publisher equals the
  certificate subject) and desktop helper are Authenticode signed by Wondermove Co.,Ltd (DigiCert,
  timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper; the signed runtime, native modules and Agent CLI ran in
  place.

Not tested in this release: hide/minimize on release on real desktops (Windows not verified on a
device; macOS to be confirmed on RND); Windows unpackaged Electron apps, Linux apps whose WM_CLASS
differs from the notification app id, and Wayland are not matched (unchanged); native Windows
installation/execution, notification access consent and identity registration; native macOS
install, upgrade, removal, app launch and login startup; real notification forwarding on each OS;
production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.9 validation scope

Per-app notification targets release: each app selected for notification forwarding chooses which
Agent connections receive it (0.3.8 selections keep going to all connections until saved again);
the macOS Desktop access page lists Full Disk Access (not part of the desktop check); the setup
page has a favicon. Agent runtime and installers rebuilt from
`2886c062a8eece76013993152b48c544c12d0451`, Node.js 24.15.0. Skill/Harness version: `0.7.14`.
Recorded from `release.json`; `prepare_release.py check` matched the three installers' bytes and
SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- Node tests: 91 passed (15 default skips). Packaged browser UI tests: 10 passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.8 → 0.3.9 upgrade while
  running with two saved connections and a 0.3.8 notification app list: settings and
  authentication preserved byte for byte, and the saved app targets both connections.
- Extracted contents of the three platform installers compared with their payloads; no node-gyp
  build intermediates or build-machine paths in any payload, and the macOS PKG archive table
  records root only, with installer scripts owned by root and no AppleDouble entries;
  `agent/native` is readable (0755) again as in 0.3.8. (The first 0.3.9 assets were replaced
  the same day with this rebuild, which also carries one agent-side wording change to the
  node notification instruction.)
- Windows: installer, uninstaller, notification identity package and desktop helper are
  Authenticode signed by Wondermove Co.,Ltd (DigiCert, timestamped).
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper; the signed runtime, native modules and Agent CLI ran in
  place.

Not tested in this release: native Windows installation/execution, notification access consent
and identity registration; native macOS install, upgrade, removal, app launch and login startup;
per-app targets and real notification forwarding on each OS; production Gateway pairing; the
full monorepo test suite.

# ClawPod Node 0.3.8 validation scope

Notification-forwarding release: OS notifications from apps the user selects (off by default)
reach the Agent's main session on macOS, Linux and Windows; the Overview shows the real Gateway
connection state, process output moves to a Logs page, the Gateway token field is now
**Connection credential**, and the app uses the ClawPod Desktop icon. Agent runtime and
installers rebuilt from `ccb7da321a90ea95f96c110a323e9729899f3c43`, Node.js 24.15.0, all three
native desktop helpers rebuilt. Skill/Harness version: `0.7.13`. Recorded from `release.json`;
`prepare_release.py check` matched the three installers' bytes and SHA-256 values.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported.
- Node tests: 84 passed (13 default skips). Packaged browser UI tests: 8 passed.
- Linux: offline fresh install, reinstall and removal; offline 0.3.7 → 0.3.8 upgrade while
  running with two saved connections, settings and authentication preserved byte for byte, and
  notifications off by default after the upgrade.
- Extracted contents of the three platform installers compared with their payloads.
- Windows: installer, uninstaller, notification identity package and desktop helper are
  Authenticode signed by Wondermove Co.,Ltd (DigiCert, timestamped); the identity package
  publisher matches the certificate subject.
- macOS Apple Silicon: Developer ID signature with hardened runtime, Apple notarization of the
  app and the PKG, stapling, Gatekeeper; the signed runtime, native modules and Agent CLI ran in
  place.

Not tested in this release: native Windows installation/execution, notification access consent
and identity registration; native macOS install, upgrade, removal, app launch and login startup;
real notification forwarding on each OS (macOS Full Disk Access, Windows consent, Linux
GNOME/KDE); production Gateway pairing; the full monorepo test suite.

# ClawPod Node 0.3.7 validation scope (previous release)

Connection-recovery release: an unresponsive WebSocket opening handshake now ends at the existing
handshake timeout (10 seconds by default) and the normal reconnect follows; a user-stopped
connection stays stopped. Agent runtime and installers rebuilt from
`08b5a314244296508c297650031c03450ecf912a` (contains fix `f82c4106a8767304caeb5a81987e7728f42b89da`),
Node.js 24.15.0. Skill/Harness version: `0.7.12`. Recorded from the published `release.json`; on
2026-12-02 the three installers downloaded without authentication and matched their published
SHA-256 values, byte sizes, and `prepare_release.py check`. The setup-page labels that the Skill names
were found in the 0.3.7 DEB (`app/public/index.html`, `i18n.js`).

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). Intel Macs
  are not supported; the earlier 0.3.3 Intel fallback was removed from the Harness.
- Gateway-related tests: 164 passed. Node tests: 61 passed (13 default skips). Packaged
  browser UI tests: 8.
- Real Linux and macOS Apple Silicon apps: automatic reconnect after an unresponsive attempt,
  and no reconnect after a user stop.
- Linux: offline 0.3.6 → 0.3.7 upgrade with settings and authentication preserved.
- Extracted contents of the three platform installers compared.
- macOS Apple Silicon: signed runtime, app launch and IPC, single and multiple Gateway
  connections, Developer ID signature, Apple notarization, stapling, Gatekeeper.

Not tested in this release: native Windows installation/execution and publisher signing;
native macOS install, upgrade, removal and login startup; production Gateway pairing; new
desktop input actions; the full monorepo test suite.

# ClawPod Node 0.3.6 validation scope (previous release)

Setup-UI refinement release (language toggle, Gateway example, setup step order).
Installer source: `8a552ed7508c36ddb2ca9411d2a48cae92ae44ee`; bundled Agent runtime unchanged
(`b6f10ed616d73b8ed38c7307dbf06102108cf8a7`, runtime 2026.4.11, Node.js 24.15.0).
Skill/Harness version: `0.7.11`. Recorded from the published `release.json`; on 2026-11-06
the three installers downloaded without authentication and matched their published
SHA-256 values, byte sizes, and `prepare_release.py check`. The setup-page labels in the
Skill were read from the 0.3.6 DEB (`app/public/index.html`, `i18n.js`).

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). No macOS
  Intel package; Intel Macs keep the 0.3.3 build (`installer-fallback.json`).
- Node tests: 61 passed on rerun (13 default skips). The first run failed one existing
  test that asserted a fixed order for parallel stops; the unchanged rerun passed.
  Packaged browser UI tests: 8.
- Runtime and native files byte-compared with 0.3.5 on all three platforms.
- Linux: real 0.3.5 → 0.3.6 upgrade with settings and authentication preserved.
- macOS Apple Silicon: Developer ID signature, Apple notarization, stapling.

Not tested in this release: native Windows installation/execution and publisher signing;
native macOS install, upgrade, login startup; production Gateway pairing; new desktop
input actions.

# ClawPod Node 0.3.5 validation scope (previous release)

Settings-screen UI/UX release. Installer source: `dd56a3917dfe151305fb13518326d0472d77e397`;
bundled Agent runtime unchanged from 0.3.4 (`b6f10ed616d73b8ed38c7307dbf06102108cf8a7`,
runtime 2026.4.11, Node.js 24.15.0). Skill/Harness version: `0.7.10`. Recorded from the
published `release.json`; on 2026-11-06 the three installers downloaded without
authentication and matched their published SHA-256 values, byte sizes, and
`prepare_release.py check`.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). No macOS
  Intel package; Intel Macs keep the 0.3.3 build (`installer-fallback.json`).
- Node tests: 61 passed (13 default skips run separately). Packaged browser UI tests: 8.
- Runtime and native files byte-compared with 0.3.4 on all three platforms; new UI source
  matches the release source.
- Linux: offline Debian 12 without preinstalled Node.js, 0.3.4 → 0.3.5 upgrade, settings
  and authentication preserved, running app restarted, single and multiple connections,
  user state retained after removal.
- macOS Apple Silicon: Developer ID signature, Apple notarization, stapling, Gatekeeper;
  signed runtime, app IPC/permission state, single and multiple connections.

Not tested in this release: native Windows installation/execution and publisher signing;
native macOS install, upgrade, login startup and removal; production Gateway pairing; new
desktop input actions (0.3.4 native implementation preserved).

# ClawPod Node 0.3.4 validation scope (previous release)

Bundled Agent runtime and installer source: `b6f10ed616d73b8ed38c7307dbf06102108cf8a7`
(runtime 2026.4.11, Node.js 24.15.0), freshly built from the `perf/browser-computer-tools`
branch. Skill/Harness version: `0.7.9`. Recorded from the published `release.json`; on
2026-10-29 the three installers downloaded without authentication and matched their
published SHA-256 values, byte sizes, and `prepare_release.py check`.

- Shipped targets: Linux x64 (DEB), macOS Apple Silicon (PKG), Windows x64 (EXE). No macOS
  Intel package; Intel Macs keep the 0.3.3 build (`installer-fallback.json`).
- Browser/remote-computer TypeScript tests: 186 passed. Node tests: 61 passed (12 default
  skips run separately). Packaged Linux browser UI tests: 7. Compiled Linux X11 tests: 3.
- Linux: offline Debian 12 without preinstalled Node.js, 0.3.3 → 0.3.4 upgrade, settings
  and authentication preserved, running app restarted, single and multiple connections,
  user state retained after removal.
- macOS Apple Silicon: Developer ID signature, Apple notarization, stapling, Gatekeeper;
  signed runtime, app IPC, single and multiple connections; isolated-window screen
  capture, Unicode paste/typing, click/drag, and key-press cancellation.
- Bundled Agent dist and dependencies compared against this source build on all three
  platforms (versions and lockfile hashes).

Not tested in this release: fresh Mac install, login startup, upgrade and removal;
production Gateway pairing; native Windows execution and publisher signing.

# ClawPod Node 0.3.3 validation scope (previous release)

Bundled Agent runtime source: `5ba295f82b724de46f436178e6a30b1917e35786`
(runtime 2026.4.11, Node.js 24.15.0). Installer source:
`d4b469b1bc6ca8177ff7c0e9430c92536ebb3dd5`. Skill/Harness version: `0.7.8`.
Recorded from the published `release.json`; on 2026-10-12 all four installers
downloaded without authentication and matched their published SHA-256 values,
byte sizes, and `prepare_release.py check`.

- Node tests: 61 passed, 11 opt-in tests classified separately. Browser UI tests
  on the UI extracted from the real installers: 7 passed.
- Linux: offline 0.3.2 → 0.3.3 upgrade, configuration and authentication
  preserved, active app restart, single and multiple connection protocols, and
  user settings retained after removal.
- macOS Apple Silicon and Intel (Rosetta): Developer ID signature, Apple
  notarization, stapling, Gatekeeper, signed runtime, app IPC readiness, single
  and multiple connections, package extraction, CPU-specific helper inventory and
  pi-tui native loader.
- Windows: package extraction only.

Not tested in this release: fresh Mac install, login startup, upgrade and removal;
physical Intel Mac; Mac desktop actions and production Gateway pairing; native
Windows execution and publisher signing. Whether the macOS 28 compatibility
warning disappears needs confirmation on an affected Mac.

# ClawPod Node 0.2.4 validation scope (previous release)

Bundled Agent runtime and installer source:
`4ba5a0fb5301a08c6d94b0202c2aba2a8749f872`. Skill/Harness version: `0.7.5`.
This section describes prepared artifacts; it does not claim a public release
has been published or existing installations have been upgraded.

- Scoped Agent source tests: 134 passed across 10 files, including provider
  schemas, local/remote registration and observation metadata boundaries.
  Type checking, lint, remaining check gates, fresh Agent and Control UI builds
  passed. An initial new-test lint error was corrected before the final gates.
- Node app/packaging tests: 49 passed, eight platform/opt-in skips. Native Swift,
  C# and C++ fixtures passed deep traversal, limits, queries and partial results.
- Signed staged Mac apps: Apple Silicon and Intel under Rosetta passed runtime,
  LaunchServices and packaged CLI → Gateway fixture → native helper → public
  response checks. Both returned the exact Korean QAAX marker, normalized image
  coordinates and truthful partial observation metadata. The installed 0.2.3
  app was not replaced. Physical Intel hardware was not tested.
- Before/after Mac fixture: the old traversal missed the nested field three out
  of three times; the patched traversal found it three out of three times.
  Broader observation took 277–400 ms; a focused single-result query took about
  0.9 ms. No fixed input delay was added. These are fixture measurements, not a
  cross-platform performance guarantee.
- Final Linux DEB: offline Debian 12 installation, bundled runtime and CLI passed.
  A separate GTK/AT-SPI fixture verified names, Korean values, unnamed fields,
  protected values and complete/partial reporting. Two installed X11 tests and
  one packaged CLI test passed, retaining input/screenshot/cleanup coverage.
- Final Windows EXE: all 59,559 extracted payload files matched the prepared
  payload and source identity. Compilation and fixtures passed; interactive
  Windows execution was not available.
- Capability checks: 68 repository tests with six skipped, 192 Harness tests,
  and two actual Agent parser/prepare/run integration tests passed.
- No full Agent suite, real Wayland compositor, physical Intel machine or
  desktop login-startup pass is claimed. Heavy local jobs ran serially under
  memory limits and headroom monitoring.

### Final signed installers

Both Mac PKGs passed Developer ID signing, Apple notarization, package/app
staple validation, Gatekeeper assessment and strict code-signature checks.
Final extraction verified 62,259 Apple Silicon and 62,257 Intel payload files;
signed binaries were validated separately from their unsigned originals.
All four installer hashes and source/version identities match the public release
manifest and the bundled Harness manifest. Only four installers, four checksum
files and sanitized `release.json` are prepared for public distribution; private
build reports and signing material are excluded. Publication is a separate step.

| Target | Bytes | SHA-256 |
| --- | ---: | --- |
| linux-x64 | 176230540 | `3ef28ff1aabfe391182a2a8b44154ed22580e67da6c9957b0e057e834d00ff0d` |
| macos-arm64 | 263483616 | `6982dc5a6e2def90a2fd30d8e798d27528062431eb465a2b27b279425809bcea` |
| macos-x64 | 231300395 | `cad710824d69e744bbb88cf25fe2aa3ec2c4fb42a32338cd7e641f308839d9e2` |
| windows-x64 | 203328539 | `514debf0ad7af50e0032e62e319954db61cf1b2090c7ead544b8d6e3437c4ee4` |

## Previous release: ClawPod Node 0.2.3

Bundled Agent runtime and installer source:
`abe6b2e1b218b3ca6f0426e8b545fa90a1c236aa`. Both were rebuilt for this release.
The manifest records the final installer bytes, including Mac signing and staple
changes. Release `node-v0.2.3` was published from capabilities commit `19ef46a`.
On 2026-09-17, all nine public release files downloaded without authentication:
four installers, four checksum files, and sanitized `release.json`. `verify_stage`
confirmed exact installer hashes and byte sizes, metadata contents, and the
complete file set.

- Fresh Agent and Control UI builds: PASS. Native helpers and installer packages
  built for all four targets; build completion alone is not native execution.
- Final scoped source tests: 149 passed. `pnpm check` and format checks: PASS.
- Node suite: 49 passed, eight platform/opt-in tests skipped.
- Final capabilities checks: repository unittest ran 68 tests with six skipped;
  Harness tests passed 192 and actual Agent integration passed two. Manifest
  checks against installer bytes, Registry synchronization, and validation PASS.
- Both Mac PKGs: Developer ID signing, Apple notarization, staple validation,
  and Gatekeeper assessment PASS. Final package inspection passed for 62,259
  Apple Silicon and 62,257 Intel payload files.
- Both signed staged Mac apps: LaunchServices launch and setup IPC PASS; screen
  recording and accessibility permissions reported granted. Apple Silicon runtime
  checks and Intel runtime checks under Rosetta passed JIT, Wasm, workers, native
  bindings, and PTY. Bundled Node/native GUI and CLI checks passed for both builds.
  Existing installed apps and their configurations were not replaced.
- Mac desktop checks switched with fresh screenshots from display 2 (3008×1692)
  to display 4 (2560×1440, origin −2560,252) and back on the first attempt.
  Screenshot and subsequent same-display observe used a 1200×675 viewport;
  release succeeded. A cross-display stale frame was rejected on the read-only
  `cursor_position` action. Observe-only switching, stale-frame rejection for
  input, and exact accessibility element coordinate mapping have source-test
  coverage; they are not claimed as live desktop checks.
- Linux final DEB: offline `dpkg` installation with networking disabled PASS.
  The later GUI fixture installed test dependencies with network access.
- Linux installed tests: two native GUI tests and one real packaged CLI test
  passed after providing session D-Bus/AT-SPI. Native tests cover input ownership
  and cleanup; CLI checks cover Unicode, stderr, exit code 7, and managed process
  operations. On one 3008×1692 display, screenshot and observe both returned a
  1200×675 viewport, and release succeeded. This is not a Linux multi-display
  switch test. Real-application accessibility element bounds remain unverified.
- Windows EXE extraction: all 59,559 extracted files matched the prepared
  payload hashes and source identity. Native runtime execution: NOT RUN; no
  Windows runtime was available.
- Desktop login-startup: NOT RUN. No full-suite pass is claimed. The full Agent
  run was interrupted after memory pressure and failures. A serial retry of the
  20 previously failing files produced 209 passed and two failed tests: 18 files
  passed and two failed. Both remaining assertions also fail on pristine
  `74368cf239`: CLI model normalization expects `opus` instead of
  `claude-opus-4-8`, and the thinking-default assertion expects `low` instead of
  `adaptive`. These are verified pre-existing failures, not a full-suite pass.

The broad `nativeMacOS` manifest field remains `not-run`: Intel execution used
Rosetta on Apple Silicon, not physical Intel hardware. Production Gateway pairing
is not claimed. Windows publisher signing is not included; the release-wide
`signed` field stays false while both Mac artifacts carry their verified signing,
notarization, and staple flags.

Final artifact hashes:

| Target | Bytes | SHA-256 |
| --- | ---: | --- |
| linux-x64 | 176255260 | `8befa2624528290368f0ded7d30ba487f10e621c8bde1336f0f03fc38e6b380e` |
| darwin-arm64 | 263476673 | `67eaaf2ec82a766616ac8117cc9a84a18bb6725e0ffc01be8ced150d4b7e15b9` |
| darwin-x64 | 231255286 | `612c91dcbea3f0b857c56f1837e7d5a54ac3b2bb648f075b9108bce09d152248` |
| win32-x64 | 203357349 | `3241eb14633736a3b9b83e34c0e7973df1c9935e935d81905e87de71207dce8e` |

## Previous release: ClawPod Node 0.2.2

The following evidence and hashes apply only to 0.2.2.

The user launchers clear `CLAWPOD_NODE_NO_BROWSER` only when opening settings.
macOS initial launch and Finder reopen, Windows app shortcut, and Linux desktop
launch therefore open the default browser. Quiet installer/service startup and
non-open control commands retain their existing behavior. An existing setup
server is reused; opening settings does not restart the paired worker.

Installer/launcher source: `55e6a76857d2391763fc795dfd775cbcf49fe0e2`.
Bundled Agent runtime source: `f55bbd3bdde877b2be2e66fa4e58ba7ad28f0d33`.
The unchanged runtime was reused; Mac native launchers were rebuilt for both
architectures. Build reports keep these two source identities separate.

- `pnpm check` and `pnpm build`: PASS.
- Capabilities repository suite: 67 tests, six skipped, no failures. Harness
  suite: 184 passed. Actual Agent parser/prepare/run integration: two passed.
- Node suite: 49 passed, eight platform/opt-in tests skipped, zero failures.
- macOS app-delegate regression: old source reproduces inherited quiet mode;
  patched source passes initial launch, explicit open, repeated Finder reopen,
  retained native-app PID, and quiet non-open commands. This uses a separate
  AppKit fixture identity; it is not a production desktop IPC or GUI-input test.
- Linux final DEB: offline install/reinstall/remove and real bundled CLI fixture
  PASS. Two installed-launcher calls with inherited quiet mode each invoke the
  browser shim; both reuse the same authenticated, working setup endpoint.
- macOS final ARM package: deep/strict signature and bundled CLI fixture PASS.
  Existing production app, pairing and GUI permission entries were not replaced.
- Both Mac packages and Windows EXE: extraction, source/version identity and
  every prepared payload file's contents checked against the extracted package.
- Windows and Intel Mac native execution, actual Linux graphical browser launch,
  login-startup and production Gateway pairing are not claimed. Browser invocation
  on Linux was captured by an `xdg-open` shim.

Both Mac installers were replaced on 2026-09-16 at the operator's request with
Developer ID signed, Apple-notarized packages with stapled tickets. Windows
publisher signing is not included. Gateway token/authentication errors are a
separate issue and are not fixed by this launcher patch. Installing the updated
Node app is required; an Agent image rollout alone does not update a user's app.

Artifact hashes:

| Target | Bytes | SHA-256 |
| --- | ---: | --- |
| darwin-arm64 | 263428683 | `a6374d3d716fe13405ba290ecd611ed3dbf36899c77e7681e20fe224e2e0d2c4` |
| darwin-x64 | 231233396 | `7332387d85059aa14ad3c27906df22064ee7e0778fe7122124f6798e70f5591f` |
| linux-x64 | 176241640 | `630fb5c0adbac2fb991ce6a7c14f4cfe415c87b53f9d222c2101d7574f682ee9` |
| win32-x64 | 203317999 | `6e4ad2b28231dc4dcdc46a9f3750317700b41076b8b0775fc151abb1d6385727` |

The manifest's broad `nativeMacOS` field remains `not-run`: both architectures
have not been executed natively. Apple Silicon coverage is reported above.

The staged public release contains four installers, four basename-only checksum
files and sanitized `release.json`. Local build reports are not public assets.
The public release tag identifies a reviewed capabilities commit, separately
from the Agent runtime and installer source commits above. Public downloads
must be checked without authentication after publication.

### Mac signing replacement verification (2026-09-16)

- Both PKGs: Apple notarization Accepted with no issues, staple validation PASS,
  and Gatekeeper install assessment accepted as Notarized Developer ID.
- Staged apps: strict nested signature checks and Gatekeeper execution assessment
  PASS; native helper hashes match both embedded manifests.
- Runtime checks: Apple Silicon native and Intel under Rosetta PASS (JIT, Wasm,
  workers, native modules, PTY). App launch and setup IPC PASS for both builds.
- Source content comparison and package readback PASS. Changes are signing and
  the dependent native executable digests; application behavior is unchanged.
- No installation over the user's current app, live GUI input/capture with the
  new signing identity, or physical Intel Mac validation is claimed.
- Installer version remains 0.2.2. Previously downloaded Mac files and capability
  manifests have old checksums: re-download the installer and update the
  clawpod-node-host Skill/Harness to 0.7.3.

Superseded Mac hashes (retained only as replacement history):

- arm64: `2e0473e0ba0837003a39e1a9eb1c24f28948002d700c83785916e9d2acc46eae`
- x64: `0be1038284a7c419f85ddf1bf01d45d8034450e9cc91265324e8b14227484276`

The final 0.2.2 hashes are in the historical table above. That release tag was
not moved; this signed asset replacement does not change the original source provenance.
