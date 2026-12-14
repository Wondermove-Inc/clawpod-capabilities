"""Offline installer selection and guidance for the standalone ClawPod Node app."""
from __future__ import annotations

import ipaddress
import json
import re
from pathlib import Path
from urllib.parse import unquote_to_bytes, urlsplit

REPOSITORY = "https://github.com/Wondermove-Inc/clawpod-capabilities"
TARGETS = {
    ("linux", "x64"): ("linux-x64", "deb"),
    ("macos", "arm64"): ("darwin-arm64", "pkg"),
    ("windows", "x64"): ("win32-x64", "exe"),
}


def release_manifest() -> dict:
    """Read the package-local copy: registry installs need no sibling node tree."""
    value = json.loads(Path(__file__).with_name("installer-manifest.json").read_text(encoding="utf-8"))
    if not isinstance(value, dict) or value.get("schemaVersion") != 1:
        raise ValueError("unsupported installer manifest")
    return check_release(value)


def check_release(value: dict) -> dict:
    if not isinstance(value, dict):
        raise ValueError("unsupported installer manifest")
    version = value.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("invalid installer version")
    tag = f"node-v{version}"
    if value.get("releaseTag") != tag or value.get("releaseUrl") != f"{REPOSITORY}/releases/tag/{tag}":
        raise ValueError("invalid installer release")
    if "installerSourceCommit" in value and (
        not isinstance(value["installerSourceCommit"], str)
        or not re.fullmatch(r"[a-f0-9]{40}", value["installerSourceCommit"])
    ):
        raise ValueError("invalid installer source commit")
    for key in ("runtimeVersion", "nodeVersion"):
        if not isinstance(value.get(key), str) or not re.fullmatch(r"\d+\.\d+\.\d+", value[key]):
            raise ValueError("invalid runtime version")
    if value.get("channel") not in {"preview", "stable"} or not isinstance(value.get("signed"), bool):
        raise ValueError("invalid release metadata")
    validation = value.get("validation")
    # Release validation keys vary between releases (e.g. linuxOfflineInstall → linuxOfflineUpgrade); accept any
    # camelCase key with a known status, but always require the Windows and login-startup records.
    if (
        not isinstance(validation, dict)
        or not {"nativeWindows", "desktopLoginStartup"} <= set(validation)
        or any(not isinstance(key, str) or not re.fullmatch(r"[a-z][A-Za-z0-9]{0,63}", key) or status not in {"passed", "not-run", "failed"} for key, status in validation.items())
    ):
        raise ValueError("invalid validation metadata")
    artifacts = value.get("artifacts")
    # A release may ship only some targets.
    if not isinstance(artifacts, list) or not 1 <= len(artifacts) <= len(TARGETS):
        raise ValueError("invalid installer artifacts")
    seen = set()
    for artifact in artifacts:
        if not isinstance(artifact, dict):
            raise ValueError("invalid installer artifact")
        target = (artifact.get("platform"), artifact.get("arch"))
        if target not in TARGETS or target in seen:
            raise ValueError("unsupported or duplicate installer target")
        seen.add(target)
        suffix, extension = TARGETS[target]
        filename = f"ClawPod-Node-{version}-{suffix}.{extension}"
        if artifact.get("filename") != filename or artifact.get("url") != f"{REPOSITORY}/releases/download/{tag}/{filename}":
            raise ValueError("invalid installer download URL")
        if not isinstance(artifact.get("sha256"), str) or not re.fullmatch(r"[a-f0-9]{64}", artifact["sha256"]):
            raise ValueError("invalid installer checksum")
        for flag in ("signed", "notarized", "stapled"):
            if flag in artifact and type(artifact[flag]) is not bool:
                raise ValueError("Invalid installer signing flag")
        if artifact.get("notarized") is True and artifact.get("signed", value["signed"]) is not True:
            raise ValueError("Notarized artifact must be signed")
        if artifact.get("stapled") is True and artifact.get("notarized") is not True:
            raise ValueError("Stapled artifact must be notarized")
        if type(artifact.get("bytes")) is not int or artifact["bytes"] <= 0:
            raise ValueError("invalid installer size")
    return value


def ipv4_number(part: str) -> int:
    """Parse a WHATWG IPv4 component, including legacy hexadecimal and octal."""
    if not part:
        raise ValueError("empty IPv4 component")
    radix = 10
    if part.lower().startswith("0x"):
        radix, part = 16, part[2:]
    elif len(part) > 1 and part.startswith("0"):
        radix, part = 8, part[1:]
    if not part:
        return 0
    digits = {10: r"[0-9]+", 8: r"[0-7]+", 16: r"[0-9a-fA-F]+"}
    if not re.fullmatch(digits[radix], part):
        raise ValueError("invalid IPv4 component")
    return int(part, radix)


def normalized_host(host: str) -> str:
    if ":" in host:
        if "%" in host:
            raise ValueError("IPv6 zone identifiers are not supported")
        address = ipaddress.IPv6Address(host)
        if address.ipv4_mapped is not None:
            # WHATWG URL (the app's parser) serializes mapped addresses as hex groups;
            # Python's own str() form differs between 3.12 patch releases.
            value = int(address.ipv4_mapped)
            return f"::ffff:{value >> 16:x}:{value & 0xFFFF:x}"
        return str(address)
    host = unquote_to_bytes(host).decode("utf-8").lower()
    # Leave Unicode domain conversion to the app's WHATWG parser. Python's
    # IDNA2003 codec can silently retarget names (straße -> strasse).
    # WHATWG domain parsing allows underscores and does not enforce DNS label
    # lengths/hyphen placement. Reject URL delimiters, not valid app hostnames.
    if not host or re.search(r"[\x00-\x20\x7f#%/:<>?@\[\\\]\^|]", host):
        raise ValueError("invalid hostname")
    parts = host.split(".")
    if len(parts) > 1 and parts[-1] == "":
        parts.pop()
    try:
        ipv4_number(parts[-1])
        numeric = True
    except ValueError:
        numeric = re.fullmatch(r"[0-9]+", parts[-1]) is not None
    if not numeric:
        return host
    # A domain ending in a number must parse entirely as IPv4. The last
    # component fills the remaining bytes (127.1 and 2130706433 are loopback).
    if len(parts) > 4:
        raise ValueError("too many IPv4 components")
    numbers = [ipv4_number(part) for part in parts]
    if any(number > 255 for number in numbers[:-1]) or numbers[-1] >= 256 ** (5 - len(numbers)):
        raise ValueError("IPv4 component out of range")
    value = numbers[-1] + sum(number * 256 ** (3 - index) for index, number in enumerate(numbers[:-1]))
    return str(ipaddress.IPv4Address(value))


def gateway_address(raw: str) -> dict:
    """Match the app's root-URL and private-WS transport contract, without secrets."""
    raw = raw.strip()
    message = "Use a ws:// or wss:// Gateway root URL with a valid host and port, without credentials, path, query, or fragment."
    if not re.fullmatch(r"wss?://[^/?#\s\\]+/?", raw, re.IGNORECASE):
        raise ValueError(message)
    try:
        parsed = urlsplit(raw)
        host = parsed.hostname
        port = parsed.port
        if not host or "@" in parsed.netloc or port == 0:
            raise ValueError(message)
        host = normalized_host(host)
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            address = None
    except (ValueError, UnicodeError):
        raise ValueError(message) from None
    private = host == "localhost" or host.endswith((".localhost", ".local"))
    if address is not None:
        if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
            address = address.ipv4_mapped
        networks = ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "169.254.0.0/16", "::1/128", "fc00::/7", "fe80::/10")
        private = any(address in ipaddress.ip_network(network) for network in networks)
    if parsed.scheme == "ws" and not private:
        raise ValueError("Use ws:// for private or Tailscale IPs, localhost, .localhost, or .local names; use wss:// for other hosts.")
    authority = f"[{host}]" if ":" in host else host
    if port is not None and port != (443 if parsed.scheme == "wss" else 80):
        authority += f":{port}"
    # Keep the response field for existing consumers; Node 0.1.1 needs no opt-in.
    return {"url": f"{parsed.scheme}://{authority}", "privateWsOptInRequired": False}


def guidance(platform: str, filename: str) -> dict:
    install = {
        "linux": f"On a Debian/Ubuntu x64 desktop, open the DEB in the package installer or run sudo dpkg -i {filename}.",
        "macos": "Open the PKG and complete the installer, then open ClawPod Node from Applications.",
        "windows": "Run the EXE as your normal user, then open ClawPod Node from the Start menu.",
    }
    removal = {
        "linux": "Remove the package with sudo dpkg -r clawpod-node.",
        "macos": "Run /Applications/ClawPod Node.app/Contents/Resources/Uninstall ClawPod Node.command before moving the app to Trash. Each configured account on a shared Mac must run this command first.",
        "windows": "Uninstall ClawPod Node from Windows Installed apps.",
    }
    desktop = {
        "macos": "In Desktop access, allow ClawPod Node in Screen & System Audio Recording and Accessibility (Device Control & Data Access on macOS 27). Use Open settings and Check again if needed. An ad-hoc app update may require removing the stale permission entry and adding the current app from Applications. Screen capture only; audio is not collected.",
        "windows": "Check Desktop access in your logged-in, unlocked desktop. No macOS-style permission switch is needed; UAC/secure desktops and elevated applications may reject ordinary input.",
        "linux": "Check Desktop access in a graphical session (glibc 2.36 or newer). X11 needs a reachable display and XTest. Wayland needs RemoteDesktop/ScreenCast portals and user screen/input sharing consent when control starts.",
    }
    return {
        "preparation": [
            "Step 1: run agent.status; if NeedsLogin, run agent.login, send the link to the user, and recheck Running. Keep an existing connection.",
            "Step 2: help the user install Tailscale from https://tailscale.com/download and sign in to the same tailnet on their computer; verify communication.",
            "Steps 3–4: confirm the computer OS/CPU and use installer.info to select its matching Node app. Metadata lookup does not perform sign-in.",
        ],
        "setup": [
            "Download the selected installer from its release and compare its SHA-256 with the manifest before opening it. Remote availability has not been checked.",
            "Give the requesting user the Gateway host's verified Tailscale IP, complete reachable WebSocket root URL, and a display name. Use ws://IP:PORT for a plain WebSocket listener; use wss:// only for a TLS endpoint. Tailscale sign-in does not add TLS. Confirm the actual listener/proxy port; do not infer it from a dashboard URL.",
            "Verify the active Gateway token/password from its authorized source; config.get and openclaw config get redact secrets. Find the matching stored Gateway pointer with the secret catalog or memory_secret_search. If absent, save it with memory_secret; if the active value changed, update that same pointer with memory_secret_update. Reuse a verified unchanged value to preserve delegations. The main sends the actual value to the requesting user with room_send using the request room, a placeholder in content, and useSecrets [{name: pointerId, placeholder}]. The runtime substitutes the credential in the delivered message; a pointer or masked value is not a completed handoff. Keep the credential separate from the URL, send without files, and confirm success. Workers report the pointer to their main. Explain which Node authentication field to paste it into.",
            install[platform],
            desktop[platform] + " Desktop components are inside ClawPod Node; no separate helper installation is needed. Missing GUI permission does not block Gateway connection setup.",
            "Open ClawPod Node. Its setup page opens in your default browser (Korean or English). Under Agents in the sidebar, select the agent or choose Connect an agent, then under Settings enter the supplied Address, this computer's name, and the credential in the separate Connection key field (Password when the sign-in method under More options is password); an Agent name is optional and labels it in the app only. Desktop access (Desktop status on Windows and Linux), Notifications, Logs, and General (login startup, appearance, language) are under This computer. If this computer already connects to another Agent, choose Connect an agent instead of editing that agent; each Agent pairs separately. Node 0.3.13 and earlier name these Agent connections, Add connection, and Connection settings.",
            "Select Save and connect (0.3.13 and earlier: Save settings, then Start connection). Private and Tailscale IP ws:// connections are always enabled; there is no checkbox to turn on.",
            "Approve the matching new device in the Agent Control UI using its device/request identity, then confirm the connection there. Existing pairing and command approval rules apply.",
            "Select the connected Node ID with nodes action=status and check advertised capabilities. GUI: remote_computer with node, status → acquire → input using returned frameId as frame_id → release. Use viewport.imageWidth × imageHeight coordinates without rescaling or monitor offsets; zoom pixels are not input coordinates. To switch displays, take a fresh screenshot/observe with display_id and no frame_id, then use its new frame. Key chords use text. With Node 0.3.12 or later and an Agent that supports it, observe elements have id and actions: element_click with element_id runs an element action, and set_value with element_id writes text or a number without key presses; read elementResults (verified, not_applied, unverified). Get element ids with observe (leave query out to find unnamed text fields). Use element_click for buttons, checkboxes, menu items and tabs, set_value to fill or replace a whole field, and paste to insert at the cursor. Use coordinates for drag, hover, right-click and double-click, and left_click the coordinate to press an element that lists no actions. Node 0.2.4 or later plus an updated Agent report observation scope, complete, and reasons; queries match names/values, not roles. Empty partial results do not prove absence; old nodes have unknown completeness. CLI: exec host=node with node; use process with a returned sessionId for managed work. Browser: browser target=node with node needs a compatible installed browser, not necessarily Chrome. Local computer targets the pod. Several Agents connected to one computer share its desktop without automatic input sequencing: acquire, act, and release promptly. Updating this capability alone updates neither runtime.",
        ],
        "operations": {
            "start": "Select Connect on the agent's page in the ClawPod Node setup page (Start connection in 0.3.13 and earlier).",
            "restart": "Select Reconnect to restart the node with saved settings. Saving an agent that has a key connects or reconnects only that agent; switches on General (login startup, appearance, language) restart nothing.",
            "stop": "Select Disconnect (Stop in 0.3.13 and earlier). The agent stays off when the app is reopened or you sign in again, until Connect or a save that connects it is selected.",
            "startup": "Open at login (macOS), Start with Windows, or Open at sign-in (Linux) under This computer > General registers startup for the current user and their logged-in desktop session as soon as it is switched (0.3.13 and earlier: Start ClawPod Node when I sign in, then Save computer settings).",
            "status": "Running reports the local process only. Check the Agent Control UI for authenticated, paired, connected status; inspect timestamped failures in the app.",
            "close": "Closing the setup browser tab leaves the node running. Reopening ClawPod Node reuses its setup server.",
            "upgrade": "Install the newer matching package. Use Node 0.2.4 or later (0.3.14 current; 0.3.0 or later for several Agent connections) with an updated controlling Agent for accessibility completeness and corrected observation guidance; updating Skill/Harness alone upgrades neither. Upgrades preserve settings and identity and attempt to resume previously active users.",
            "uninstall": removal[platform] + " User settings and device identity remain for reinstall; remove the separate .clawpod-node directory only when you intend to discard them.",
        },
        "stateDirectory": "%USERPROFILE%\\.clawpod-node" if platform == "windows" else "~/.clawpod-node",
        "stateCompatibility": "The app has its own state and startup service. Existing ~/.openclaw state is preserved. Use the app controls and OS package removal for this installation.",
        "network": "Complete agent and computer Tailscale sign-in and verify communication before connecting the Node app. Private and Tailscale IP ws:// connections need no opt-in. Use the Tailscale IP for a plain WebSocket listener. Localhost, .localhost, and .local names also support ws://; other hostnames, including .ts.net DNS names, require a real wss:// endpoint. Match the actual listener/proxy scheme and port.",
    }


def installer_info(args) -> tuple[dict, int]:
    out = {"ok": True, "command": "installer.info", "safetyClass": "S0", "status": "success", "effects": [], "errors": [], "redactions": ["credential"]}

    def fail(code, message, exit_code=2):
        return {**out, "ok": False, "status": "failed", "errors": [{"code": code, "message": message}]}, exit_code

    if not args.json or args.target != "local":
        return fail("INVALID_INPUT", "--json is required and --target must be local.")
    if not args.platform_name or not args.arch:
        return fail("INSTALLER_TARGET_REQUIRED", "Specify the computer's --platform linux|macos|windows and --arch x64|arm64.")
    target = (args.platform_name, args.arch)
    if target not in TARGETS:
        return fail("INSTALLER_TARGET_UNSUPPORTED", "Available installers are Linux x64, macOS arm64 (Apple Silicon), and Windows x64. Intel Macs are not supported.")
    try:
        gateway = gateway_address(args.gateway_url) if args.gateway_url is not None else None
    except ValueError as exc:
        return fail("INVALID_GATEWAY_URL", str(exc))
    try:
        manifest = release_manifest()
    except (OSError, ValueError, TypeError):
        return fail("INSTALLER_MANIFEST_INVALID", "The bundled installer manifest is missing or invalid. Reinstall this harness package.", 6)
    artifact = next((item for item in manifest["artifacts"] if (item["platform"], item["arch"]) == target), None)
    if artifact is None:
        return fail("INSTALLER_TARGET_NOT_IN_RELEASE", f"ClawPod Node {manifest['version']} has no {target[0]} {target[1]} installer.")
    out["installer"] = {key: manifest[key] for key in ("version", "runtimeVersion", "nodeVersion", "releaseTag", "releaseUrl", "channel", "signed")}
    out["installer"].update({key: artifact[key] for key in ("platform", "arch", "filename", "url", "sha256", "bytes")})
    # Release-wide signing may be mixed; report the selected installer's status.
    out["installer"].update({key: artifact[key] for key in ("signed", "notarized", "stapled") if key in artifact})
    out["installer"].update({"manifestSource": "bundled", "remoteAvailability": "unchecked"})
    out["installer"]["validation"] = {key: status for key, status in manifest["validation"].items() if key != "desktopLoginStartup"}
    # Keep public test metadata outside the legacy login-identity redaction keyspace.
    out["installer"]["validation"]["desktopStartup"] = manifest["validation"]["desktopLoginStartup"]
    out["gateway"] = gateway
    out["guidance"] = guidance(args.platform_name, artifact["filename"])
    out["nextAction"] = {"kind": "handoff", "message": "Verify the active Gateway credential, store it with memory_secret if missing, or update the same pointer with memory_secret_update only if changed. The main uses room_send.useSecrets to deliver the actual token/password to the requesting user, together with the matching installer link, verified Tailscale address, and complete connection URL in separate fields. Confirm the send succeeded. This offline lookup does not read credentials, save secrets, or send messages. Confirm release availability before describing the download as available.", "resumeCommand": None}
    return out, 0
