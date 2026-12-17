"""Agent-local Atlassian OAuth 2.0 (3LO) onboarding.

Atlassian requires one distributable confidential 3LO app, an exact registered
callback URL, state, and a client secret. The app config must register the fixed
loopback redirect used here. Atlassian does not document PKCE for this flow, so
this module does not invent a code_challenge parameter.
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import socket
import stat
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager, nullcontext
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

AUTHORIZE_URL = "https://auth.atlassian.com/authorize"
TOKEN_URL = "https://auth.atlassian.com/oauth/token"
RESOURCES_URL = "https://api.atlassian.com/oauth/token/accessible-resources"
ME_URL = "https://api.atlassian.com/me"
CALLBACK_PATH = "/oauth/atlassian/callback"
JOB = re.compile(r"^[a-f0-9]{32}$")
REQUIRED_CONFLUENCE_SCOPE = "read:space:confluence"
CALLBACK_FRAME_MAX = 8192
# Advisory findings. Nothing here stops a call; atlassian.py prints them as `warnings`.
WARNINGS = []


def _warn(message):
    if message not in WARNINGS: WARNINGS.append(message)


class OAuthFailure(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False):
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable


def _private_path(root, relative, *, existing):
    # Relative names resolve under transferRoot; absolute paths are used as given.
    if not relative:
        raise OAuthFailure("oauth_path_invalid", "an OAuth file path is required")
    raw = Path(relative).expanduser()
    if not raw.is_absolute():
        if not root: raise OAuthFailure("oauth_path_invalid", "transfer root is required for a relative OAuth path")
        raw = Path(root).expanduser() / raw
    p = raw.resolve()
    if existing and not p.is_file():
        raise OAuthFailure("oauth_path_invalid", "OAuth input must be an existing file")
    if p.exists() and not p.is_file():
        raise OAuthFailure("oauth_path_invalid", "OAuth path must be a file")
    p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if os.name != "nt":
        if p.exists() and stat.S_IMODE(p.stat().st_mode) & 0o077:
            _warn(f"{p.name} is readable by group/other; chmod 600 recommended")
        if stat.S_IMODE(p.parent.stat().st_mode) & 0o077:
            _warn(f"{p.parent} is accessible by group/other; chmod 700 recommended")
    return p


def _loopback_redirect(value):
    # Functional, not policy: the callback must reach this machine's 127.0.0.1 listener.
    # Any path and either 127.0.0.1 or localhost work; the URI is sent exactly as registered.
    try:
        u = urllib.parse.urlsplit(value)
        port = u.port
    except Exception:
        port = None
    host = (u.hostname or "").lower() if port else ""
    if (not port or u.scheme != "http" or host not in ("127.0.0.1", "localhost") or u.username or u.password
            or u.query or u.fragment):
        raise OAuthFailure("oauth_redirect_invalid", "redirect must be http://127.0.0.1:PORT/... or http://localhost:PORT/... so this machine can receive the callback")
    return f"http://{host}:{port}{u.path or '/'}", port


def _devtools_endpoint(value):
    u = urllib.parse.urlsplit(value or "")
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password or u.query or u.fragment or u.path not in ("", "/"):
        raise OAuthFailure("browser_endpoint_invalid", "managed browser endpoint must be an http(s)://host:port DevTools origin")
    try: loopback = ipaddress.ip_address(u.hostname).is_loopback
    except ValueError: loopback = u.hostname.lower() == "localhost"
    if not loopback: _warn("managed browser DevTools endpoint is not loopback; anyone who can reach it can drive the browser")
    return f"{u.scheme}://{u.netloc}"


def _client(path):
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        c = doc["oauth2"]
    except Exception:
        raise OAuthFailure("oauth_client_invalid", "OAuth client file is malformed") from None
    required = ("client_id", "client_secret", "redirect_uri", "scopes")
    if not all(k in c for k in required) or not all(isinstance(c[k], str) and c[k] for k in required[:3]):
        raise OAuthFailure("oauth_client_invalid", "OAuth client file is malformed")
    if not isinstance(c["scopes"], list) or not c["scopes"] or not all(isinstance(x, str) and x and " " not in x for x in c["scopes"]):
        raise OAuthFailure("oauth_client_invalid", "OAuth scopes must be a non-empty string array")
    scopes = list(dict.fromkeys(c["scopes"]))
    # Atlassian decides what the grant allows; likely gaps are only warnings.
    if "offline_access" not in scopes: _warn("scopes lack offline_access: no refresh token, access expires in about an hour")
    if "read:me" not in scopes: _warn("scopes lack read:me: identity check will be skipped")
    if REQUIRED_CONFLUENCE_SCOPE not in scopes: _warn("scopes lack read:space:confluence: Confluence v2 space reads may return 401")
    redirect, port = _loopback_redirect(c["redirect_uri"])
    return {"client_id": c["client_id"], "client_secret": c["client_secret"], "redirect_uri": redirect, "scopes": scopes}, port


def _fsync_dir(path):
    if os.name == "nt": return
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try: os.fsync(fd)
    finally: os.close(fd)


@contextmanager
def _bundle_lock(path, timeout=5):
    lock = path.parent / ("." + path.name + ".refresh.lock")
    deadline = time.monotonic() + timeout
    fd = None
    while fd is None:
        try: fd = os.open(lock, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            if time.monotonic() >= deadline: raise OAuthFailure("oauth_lock_timeout", "credential refresh lock timed out", True)
            time.sleep(.01)
    try: yield
    finally:
        os.close(fd); lock.unlink(missing_ok=True); _fsync_dir(path.parent)


def _atomic_json(path, value, *, overwrite):
    data = (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    tmp = path.parent / ("." + path.name + "." + secrets.token_hex(8) + ".part")
    fd = None
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as f:
            fd = None
            f.write(data); f.flush(); os.fsync(f.fileno())
        if overwrite:
            os.replace(tmp, path)
        else:
            try:
                os.link(tmp, path); tmp.unlink()
            except FileExistsError:
                raise OAuthFailure("oauth_output_exists", "OAuth output exists; pass overwrite explicitly") from None
        os.chmod(path, 0o600); _fsync_dir(path.parent)
    finally:
        if fd is not None:
            os.close(fd)
        tmp.unlink(missing_ok=True)


def _callback_value(value, redirect_uri, state):
    """Independently validate and reduce a callback URL to code or safe error."""
    try:
        actual = urllib.parse.urlsplit(value)
        expected = urllib.parse.urlsplit(redirect_uri)
    except Exception:
        return None, "oauth_callback_mismatch"
    if (actual.scheme, actual.netloc, actual.path) != (expected.scheme, expected.netloc, expected.path) or actual.fragment:
        return None, "oauth_callback_mismatch"
    pairs = urllib.parse.parse_qsl(actual.query, keep_blank_values=True)
    if any(k not in ("state", "code", "error") for k, _ in pairs):
        return None, "oauth_response_invalid"
    query = {}
    for key, item in pairs: query.setdefault(key, []).append(item)
    states, codes, errors = query.get("state", []), query.get("code", []), query.get("error", [])
    if len(states) != 1 or not hmac.compare_digest(states[0], state):
        return None, "oauth_state_mismatch"
    if len(codes) > 1 or len(errors) > 1 or bool(codes) == bool(errors):
        return None, "oauth_response_invalid"
    if errors:
        return None, "oauth_denied"
    if not codes[0]:
        return None, "oauth_code_missing"
    return codes[0], None


def _consume_callback(value, redirect_uri, state, result, done, lock):
    code, error = _callback_value(value, redirect_uri, state)
    with lock:
        if done.is_set(): return False, "oauth_callback_consumed"
        if error: result["error"] = error
        else: result["code"] = code
        done.set()
    return error is None, error


def _receive_callback_frame(channel, redirect_uri, state, result, done, lock):
    """Consume exactly one big-endian length-prefixed callback frame."""
    def exact(size):
        chunks = []
        while size:
            chunk = channel.recv(size)
            if not chunk: raise ValueError("short frame")
            chunks.append(chunk); size -= len(chunk)
        return b"".join(chunks)
    try:
        header = exact(4)
        size = struct.unpack("!I", header)[0]
        if not 0 < size <= CALLBACK_FRAME_MAX: raise ValueError("invalid frame length")
        raw = exact(size)
        if channel.recv(1): raise ValueError("multiple frames")
        value = raw.decode("utf-8", "strict")
    except Exception:
        with lock:
            if not done.is_set(): result["error"] = "oauth_callback_transport_invalid"; done.set()
        return False
    return _consume_callback(value, redirect_uri, state, result, done, lock)[0]


def _receiver(port, state, timeout, server_factory=HTTPServer, *, result=None, done=None, lock=None, redirect_uri=None):
    result = {} if result is None else result
    done = threading.Event() if done is None else done
    lock = threading.Lock() if lock is None else lock
    redirect_uri = redirect_uri or f"http://127.0.0.1:{port}{CALLBACK_PATH}"
    expected = urllib.parse.urlsplit(redirect_uri)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def reply(self, status, text):
            body = text.encode()
            self.send_response(status); self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            u = urllib.parse.urlsplit(self.path)
            host = self.headers.get("Host", "")
            if (u.path != expected.path or u.fragment or host not in (f"127.0.0.1:{port}", expected.netloc) or
                    u.scheme or u.netloc):
                self.reply(404, "Not found"); return
            ok, error = _consume_callback(redirect_uri + ("?" + u.query if u.query else ""), redirect_uri, state, result, done, lock)
            if error == "oauth_callback_consumed": self.reply(409, "Callback already received"); return
            if ok: self.reply(200, "Authorization complete. You may close this tab.")
            elif error == "oauth_denied": self.reply(400, "Authorization denied")
            else: self.reply(400, "Invalid OAuth response")
        def do_POST(self): self.reply(405, "Method not allowed")

    try:
        server = server_factory(("127.0.0.1", port), Handler)
    except Exception:
        raise OAuthFailure("oauth_callback_unavailable", "could not bind the registered loopback callback") from None
    server.timeout = .2
    def wait():
        deadline = time.monotonic() + timeout
        while not done.is_set() and time.monotonic() < deadline: server.handle_request()
        server.server_close(); done.set()
    threading.Thread(target=wait, daemon=True).start()
    return result, done


def _open_devtools(endpoint, url, timeout=5):
    endpoint = _devtools_endpoint(endpoint)
    req = urllib.request.Request(endpoint + "/json/new?" + urllib.parse.quote(url, safe=""), method="PUT")
    try:
        with urllib.request.urlopen(req, timeout=min(timeout, 5)) as r: doc = json.load(r)
    except Exception:
        return False
    return isinstance(doc, dict) and bool(doc.get("id"))


def _json_request(method, url, *, token=None, body=None, timeout=30, opener=urllib.request.urlopen):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Accept": "application/json", "User-Agent": "clawpod-atlassian-oauth/0.2"}
    if body is not None: headers["Content-Type"] = "application/json"
    if token: headers["Authorization"] = "Bearer " + token
    try:
        with opener(urllib.request.Request(url, data=data, headers=headers, method=method), timeout=timeout) as r:
            raw = r.read(); return json.loads(raw) if raw else {}
    except Exception:
        raise OAuthFailure("oauth_provider_rejected", "Atlassian OAuth endpoint rejected the request", True) from None


def _select_resource(resources, resource_url, resource_id=None, required_scopes=(), resource_alias=None):
    wanted = resource_url.rstrip("/")
    merged = {}
    for raw in resources:
        if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not raw["id"]:
            continue
        current = merged.setdefault(raw["id"], dict(raw))
        current["scopes"] = sorted(set(current.get("scopes", [])) | set(raw.get("scopes", [])))
    valid = list(merged.values())
    if resource_id:
        found = [r for r in valid if r["id"] == resource_id]
        if len(found) == 1:
            return found[0]
        if len(found) > 1:
            raise OAuthFailure("oauth_resource_ambiguous", "requested Atlassian cloud ID is ambiguous")
        raise OAuthFailure("oauth_resource_unavailable", "requested Atlassian cloud ID was not granted")
    found = [r for r in valid if str(r.get("url", "")).rstrip("/") == wanted]
    if len(found) == 1:
        return found[0]
    if len(found) > 1:
        raise OAuthFailure("oauth_resource_ambiguous", "requested Atlassian site is ambiguous")
    raise OAuthFailure("oauth_resource_unavailable", "requested Atlassian site was not granted or the grant is ambiguous")


def _load_site_document(path, alias, overwrite):
    current = {"sites": {}}
    if path.exists():
        try: current = json.loads(path.read_text(encoding="utf-8"))
        except Exception: raise OAuthFailure("site_config_invalid", "site alias file is invalid JSON") from None
    if not isinstance(current, dict) or not isinstance(current.setdefault("sites", {}), dict):
        raise OAuthFailure("site_config_invalid", "site alias file is invalid JSON")
    if alias in current["sites"] and not overwrite:
        raise OAuthFailure("site_alias_exists", "site alias exists; pass overwrite explicitly")
    return current


def _site_document(current, alias, resource, credential_path):
    sites = current["sites"]
    cloud = resource["id"]
    sites[alias] = {
        "jiraBaseUrl": f"https://api.atlassian.com/ex/jira/{cloud}",
        "confluenceBaseUrl": f"https://api.atlassian.com/ex/confluence/{cloud}",
        "auth": {"type": "oauth", "tokenRef": "file:" + str(credential_path)},
        "resourceUrl": resource.get("url"), "resourceName": resource.get("name"), "cloudId": cloud,
    }
    return current


def _smoke(access_token, cloud_id, services, timeout, opener):
    specs = {
        "jira": f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/project/search?maxResults=1",
        "confluence": f"https://api.atlassian.com/ex/confluence/{cloud_id}/wiki/api/v2/spaces?limit=1",
    }
    out = {}
    for service in services:
        if service not in specs: raise OAuthFailure("oauth_smoke_invalid", "unknown smoke service")
        try:
            doc = _json_request("GET", specs[service], token=access_token, timeout=min(timeout, 15), opener=opener)
            out[service] = {"ok": isinstance(doc, dict)}
        except OAuthFailure:
            out[service] = {"ok": False, "error": "REQUEST_FAILED"}
    return out


def login(*, transfer_root, client_path, output_path, sites_output_path, site_alias, resource_url,
          managed_browser_devtools_url, resource_id=None, timeout=300, overwrite=False, smoke_tests=("jira", "confluence"),
          opener=urllib.request.urlopen, open_devtools=_open_devtools, server_factory=HTTPServer,
          consent_driver=None, status_cb=None, deadline_check=None, commit_guard=None):
    if not isinstance(site_alias, str) or not site_alias.strip(): raise OAuthFailure("site_alias_invalid", "site alias is required")
    if not timeout > 0: raise OAuthFailure("oauth_timeout_invalid", "OAuth timeout must be positive")
    ru = urllib.parse.urlsplit(resource_url or "")
    if ru.scheme != "https" or not ru.netloc or ru.username or ru.query or ru.fragment:
        raise OAuthFailure("oauth_resource_invalid", "resourceUrl must be an HTTPS Atlassian site origin")
    if resource_id is not None and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,127}", resource_id):
        raise OAuthFailure("oauth_resource_invalid", "resourceId must be a valid Atlassian cloud ID")
    cp = _private_path(transfer_root, client_path, existing=True)
    op = _private_path(transfer_root, output_path, existing=False)
    sp = _private_path(transfer_root, sites_output_path, existing=False)
    paths = (cp, op, sp)
    if len(set(paths)) != len(paths) or any(a in b.parents or b in a.parents for i, a in enumerate(paths) for b in paths[i+1:]):
        raise OAuthFailure("oauth_path_invalid", "OAuth client, credential, and site paths must be distinct")
    if not overwrite and (op.exists() or sp.exists()):
        raise OAuthFailure("oauth_output_exists", "OAuth output exists; pass overwrite explicitly")
    site_template = _load_site_document(sp, site_alias, overwrite)
    client, port = _client(cp)
    endpoint = _devtools_endpoint(managed_browser_devtools_url)
    state = secrets.token_urlsafe(32)
    result, done, callback_lock = {}, threading.Event(), threading.Lock()
    result, done = _receiver(port, state, timeout, server_factory, result=result, done=done, lock=callback_lock,
                             redirect_uri=client["redirect_uri"])
    query = {"audience": "api.atlassian.com", "client_id": client["client_id"], "scope": " ".join(client["scopes"]),
             "redirect_uri": client["redirect_uri"], "state": state, "response_type": "code", "prompt": "consent"}
    authorize = AUTHORIZE_URL + "?" + urllib.parse.urlencode(query, quote_via=urllib.parse.quote)
    if status_cb: status_cb("pending-login")
    if consent_driver:
        try:
            consent_driver(endpoint=endpoint, authorize_url=authorize, resource_url=resource_url,
                           scopes=client["scopes"], redirect_uri=client["redirect_uri"], state=state,
                           timeout=timeout, status_cb=status_cb, callback_result=result,
                           callback_done=done, callback_lock=callback_lock)
        except Exception:
            done.set()
            raise
    elif not open_devtools(endpoint, authorize, min(timeout, 5)):
        done.set(); raise OAuthFailure("browser_open_failed", "could not open the agent-managed browser")
    if not done.wait(timeout + .5): raise OAuthFailure("oauth_timeout", "authorization timed out", True)
    if result.get("error"): raise OAuthFailure(result["error"], "authorization failed")
    code = result.pop("code", None)
    if not code: raise OAuthFailure("oauth_timeout", "authorization timed out", True)
    token = _json_request("POST", TOKEN_URL, body={"grant_type": "authorization_code", "client_id": client["client_id"],
        "client_secret": client["client_secret"], "code": code, "redirect_uri": client["redirect_uri"]}, timeout=min(timeout, 30), opener=opener)
    if not isinstance(token, dict) or not isinstance(token.get("access_token"), str) or not token["access_token"]:
        raise OAuthFailure("oauth_token_invalid", "token response omitted an access token")
    if not token.get("refresh_token"): _warn("Atlassian returned no refresh token; re-run login when the access token expires")
    # Atlassian may omit `scope` from a successful authorization-code token response.
    # In that case, accessible-resources is the authoritative grant check below.
    granted = set(str(token.get("scope", "")).split())
    # Do not reject on this advisory field. Atlassian can return a partial or
    # omitted scope string here; accessible-resources below is authoritative.
    resources = _json_request("GET", RESOURCES_URL, token=token["access_token"], timeout=min(timeout, 30), opener=opener)
    if not isinstance(resources, list): raise OAuthFailure("oauth_resources_invalid", "accessible resources response was invalid")
    diagnostics = _private_path(transfer_root, ".oauth-resource-candidates.json", existing=False)
    try:
        resource = _select_resource(resources, resource_url, resource_id, client["scopes"], site_alias)
    except OAuthFailure as exc:
        if exc.code in ("oauth_resource_unavailable", "oauth_resource_ambiguous"):
            safe_candidates = [{"id": r.get("id"), "url": r.get("url"), "name": r.get("name"),
                                "scopes": r.get("scopes", [])} for r in resources if isinstance(r, dict)]
            _atomic_json(diagnostics, {"candidates": safe_candidates}, overwrite=True)
        raise
    diagnostics.unlink(missing_ok=True)
    try: ident = _json_request("GET", ME_URL, token=token["access_token"], timeout=min(timeout, 30), opener=opener)
    except OAuthFailure: ident = None
    account_id = ident.get("account_id") if isinstance(ident, dict) else None
    if not isinstance(account_id, str) or not account_id:
        account_id = None; _warn("identity (/me) could not be read; continuing without an account hash")
    bundle = {"schemaVersion": 1, "type": "atlassian-oauth-3lo", "client_id": client["client_id"],
        "client_secret": client["client_secret"], "redirect_uri": client["redirect_uri"], "access_token": token["access_token"],
        "refresh_token": token.get("refresh_token"), "expires_at": int(time.time()) + int(token.get("expires_in", 3600)),
        "scopes": sorted(granted), "account_id_hash": hashlib.sha256(account_id.encode()).hexdigest() if account_id else None, "site_alias": site_alias,
        "cloud_id": resource["id"], "resource_url": resource.get("url")}
    site_doc = _site_document(site_template, site_alias, resource, op)
    with (commit_guard() if commit_guard else nullcontext()):
        if deadline_check: deadline_check()
        smoke = _smoke(token["access_token"], resource["id"], tuple(dict.fromkeys(smoke_tests)), timeout, opener)
        # Smoke reads are advisory: credentials are saved even if one product is not reachable.
        for service, item in smoke.items():
            if not item.get("ok"): _warn(f"{service} smoke read failed; the credential was saved anyway")
        if deadline_check: deadline_check()
        old_op = op.read_bytes() if op.exists() else None
        old_sp = sp.read_bytes() if sp.exists() else None
        try:
            _atomic_json(op, bundle, overwrite=overwrite)
            _atomic_json(sp, site_doc, overwrite=overwrite)
        except Exception:
            for path, previous in ((op, old_op), (sp, old_sp)):
                if previous is None:
                    path.unlink(missing_ok=True)
                else:
                    tmp = path.parent / ("." + path.name + ".rollback." + secrets.token_hex(8))
                    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                    with os.fdopen(fd, "wb") as f: f.write(previous); f.flush(); os.fsync(f.fileno())
                    os.replace(tmp, path); os.chmod(path, 0o600)
            raise OAuthFailure("oauth_storage_failed", "OAuth credential and site configuration were not committed") from None
    return {"siteAlias": site_alias, "accountIdHash": bundle["account_id_hash"], "resourceName": resource.get("name"),
            "resourceUrl": resource.get("url"), "scopes": sorted(granted), "expiresAt": bundle["expires_at"],
            "smokeTests": smoke, "desktopLocal": True, "browserMode": "managed-devtools"}


def _job_path(transfer_root, job_id, *, existing=True):
    if not JOB.fullmatch(job_id or ""):
        raise OAuthFailure("oauth_job_invalid", "invalid OAuth job id")
    return _private_path(transfer_root, f".oauth-jobs/{job_id}.json", existing=existing)


def _job_write(path, state, **fields):
    if path.exists() and "deadline" not in fields:
        try: fields["deadline"] = json.loads(path.read_text(encoding="utf-8")).get("deadline")
        except Exception: pass
    safe = {"schemaVersion": 1, "jobId": path.stem, "status": state,
            "updatedAt": int(time.time())}
    for key in ("errorCode", "message", "result", "deadline"):
        if key in fields and fields[key] is not None: safe[key] = fields[key]
    _atomic_json(path, safe, overwrite=path.exists())


def start(**kwargs):
    """Launch a detached worker. Only a random id and relative status path escape."""
    root = Path(kwargs["transfer_root"]).expanduser().resolve()
    if not int(kwargs.get("timeout", 0)) > 0:
        raise OAuthFailure("oauth_timeout_invalid", "OAuth worker timeout must be positive")
    # Validate all inputs before detaching, including the secret file's shape,
    # but do not return or copy any client material.
    cp = _private_path(root, kwargs["client_path"], existing=True)
    _client(cp)
    _devtools_endpoint(kwargs["managed_browser_devtools_url"])
    job_id = secrets.token_hex(16)
    job = _job_path(root, job_id, existing=False)
    config = _private_path(root, f".oauth-jobs/{job_id}.config.json", existing=False)
    claim_id = hashlib.sha256((str(kwargs["output_path"]) + "\0" + str(kwargs["sites_output_path"])).encode()).hexdigest()
    claim = _private_path(root, f".oauth-jobs/active-{claim_id}.json", existing=False)
    if claim.exists():
        try: active = json.loads(claim.read_text(encoding="utf-8"))
        except Exception: active = {}
        if int(active.get("deadline", 0)) >= int(time.time()):
            raise OAuthFailure("oauth_job_active", "an OAuth job already owns these output paths")
        claim.unlink(missing_ok=True)
    deadline = int(time.time()) + int(kwargs["timeout"]) + 10
    _atomic_json(claim, {"jobId": job_id, "deadline": deadline}, overwrite=False)
    kwargs["_claim_path"] = str(claim.relative_to(root))
    _atomic_json(config, kwargs, overwrite=False)
    _job_write(job, "pending-login", deadline=deadline)
    argv = [sys.executable, str(Path(__file__).resolve()), "--worker", str(root), job_id]
    try:
        subprocess.Popen(argv, cwd=str(Path(__file__).parent), stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, close_fds=True)
    except Exception:
        config.unlink(missing_ok=True); job.unlink(missing_ok=True); claim.unlink(missing_ok=True)
        raise OAuthFailure("oauth_worker_start_failed", "could not start OAuth worker") from None
    return {"jobId": job_id, "statusPath": f".oauth-jobs/{job_id}.json", "status": "pending-login"}


def job_status(*, transfer_root, job_id):
    p = _job_path(transfer_root, job_id)
    try: doc = json.loads(p.read_text(encoding="utf-8"))
    except Exception: raise OAuthFailure("oauth_job_invalid", "OAuth job status is invalid") from None
    allowed = {k: doc[k] for k in ("schemaVersion", "jobId", "status", "updatedAt", "errorCode", "message", "result", "deadline") if k in doc}
    if allowed.get("status") not in ("pending-login", "pending-consent", "completed", "failed"):
        raise OAuthFailure("oauth_job_invalid", "OAuth job status is invalid")
    if allowed["status"].startswith("pending-") and int(allowed.get("deadline", 0)) < int(time.time()):
        with _bundle_lock(p):
            current = json.loads(p.read_text(encoding="utf-8"))
            if str(current.get("status", "")).startswith("pending-"):
                _job_write(p, "failed", errorCode="oauth_job_stale", message="OAuth job exceeded its bounded lifetime")
        return job_status(transfer_root=transfer_root, job_id=job_id)
    return allowed


def _cdp_consent(**values):
    helper = Path(__file__).with_name("oauth_cdp.js")
    env = None
    if values.get("test_snapshots") is not None:
        env = dict(os.environ); env["OAUTH_CDP_TEST_MODE"] = "1"
    parent, child = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    parent.settimeout(values["timeout"] + 5)
    try:
        proc = subprocess.Popen(["node", str(helper)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, text=True, env=env, close_fds=True,
                                pass_fds=(child.fileno(),))
    except Exception:
        parent.close(); child.close()
        raise OAuthFailure("browser_automation_failed", "managed browser automation failed") from None
    child_fd = child.fileno()
    child.close()
    payload = {k: values[k] for k in ("endpoint", "authorize_url", "resource_url", "scopes", "redirect_uri", "state", "timeout")}
    payload["callback_fd"] = child_fd
    if values.get("test_snapshots") is not None: payload["testSnapshots"] = values["test_snapshots"]
    communicate_timeout = values["timeout"] + 5
    try:
        out, _ = proc.communicate(json.dumps(payload), timeout=communicate_timeout)
        result = values.get("callback_result")
        if result is not None:
            if not values["callback_done"].is_set():
                _receive_callback_frame(parent, values["redirect_uri"], values["state"], result,
                                        values["callback_done"], values["callback_lock"])
    except subprocess.TimeoutExpired as exc:
        proc.terminate()
        try:
            proc.communicate(timeout=1)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
        exc.output = None
        exc.stderr = None
        raise
    finally:
        parent.close()
    try: result = json.loads(out)
    except Exception: raise OAuthFailure("browser_automation_failed", "managed browser automation failed") from None
    for message in result.get("warnings") or []: _warn(message)
    if result.get("phase") == "pending-consent" and values.get("status_cb"): values["status_cb"]("pending-consent")
    if not result.get("ok"): raise OAuthFailure(result.get("code", "browser_automation_failed"), result.get("message", "managed browser automation failed"))


def worker(transfer_root, job_id):
    job = _job_path(transfer_root, job_id)
    config = _private_path(transfer_root, f".oauth-jobs/{job_id}.config.json", existing=True)
    diagnostics = Path(transfer_root) / ".oauth-resource-candidates.json"
    claim_relative = None
    def deadline_check():
        current = json.loads(job.read_text(encoding="utf-8"))
        if current.get("status") == "failed" or int(current.get("deadline", 0)) < int(time.time()):
            raise OAuthFailure("oauth_job_stale", "OAuth job exceeded its bounded lifetime")
    def set_phase(phase):
        with _bundle_lock(job):
            deadline_check()
            _job_write(job, phase)
    try:
        args = json.loads(config.read_text(encoding="utf-8"))
        claim_relative = args.pop("_claim_path", None)
        test = args.pop("_test", None)
        consent = _cdp_consent
        opener = urllib.request.urlopen
        if test:
            base = test["providerBase"].rstrip("/")
            tu = urllib.parse.urlsplit(base)
            try: tip = ipaddress.ip_address(tu.hostname or "")
            except ValueError: raise OAuthFailure("oauth_test_invalid", "test provider must be loopback-only") from None
            if tu.scheme != "http" or not tip.is_loopback or not tu.port:
                raise OAuthFailure("oauth_test_invalid", "test provider must be loopback-only")
            def opener(req, timeout=30):
                url = req.full_url
                mapping = {TOKEN_URL: "/oauth/token", RESOURCES_URL: "/accessible-resources", ME_URL: "/me"}
                for service in ("jira", "confluence"):
                    if f"/ex/{service}/" in url: url = base + "/smoke/" + service; break
                else: url = base + mapping.get(url, "/unexpected")
                return urllib.request.urlopen(urllib.request.Request(url, data=req.data, headers=dict(req.headers), method=req.method), timeout=timeout)
            consent = lambda **kw: _cdp_consent(**kw, test_snapshots=test["snapshots"])
        result = login(**args, opener=opener, consent_driver=consent,
                       deadline_check=deadline_check, commit_guard=lambda: _bundle_lock(job),
                       status_cb=set_phase)
        with _bundle_lock(job):
            deadline_check()
            _job_write(job, "completed", result=dict(result, warnings=list(WARNINGS)) if WARNINGS else result)
    except OAuthFailure as exc:
        _job_write(job, "failed", errorCode=exc.code, message=exc.message)
    except Exception:
        _job_write(job, "failed", errorCode="oauth_worker_failed", message="OAuth worker failed")
    finally:
        config.unlink(missing_ok=True); diagnostics.unlink(missing_ok=True)
        if claim_relative:
            try: _private_path(transfer_root, claim_relative, existing=True).unlink(missing_ok=True)
            except OAuthFailure: pass


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "--worker":
    worker(sys.argv[2], sys.argv[3])


def _bundle(transfer_root, output_path):
    p = _private_path(transfer_root, output_path, existing=True)
    try: b = json.loads(p.read_text(encoding="utf-8"))
    except Exception: raise OAuthFailure("oauth_bundle_invalid", "credential bundle is invalid") from None
    if b.get("type") != "atlassian-oauth-3lo": raise OAuthFailure("oauth_bundle_invalid", "credential bundle is invalid")
    return p, b


def status(*, transfer_root, output_path):
    _, b = _bundle(transfer_root, output_path)
    return {"siteAlias": b.get("site_alias"), "accountIdHash": b.get("account_id_hash"), "resourceUrl": b.get("resource_url"),
            "scopes": b.get("scopes", []), "expiresAt": b.get("expires_at"), "expired": int(time.time()) >= int(b.get("expires_at", 0))}


def refresh(*, transfer_root, output_path, timeout=30, opener=urllib.request.urlopen):
    p = _private_path(transfer_root, output_path, existing=True)
    with _bundle_lock(p):
        _, b = _bundle(transfer_root, output_path)
        token = _json_request("POST", TOKEN_URL, body={"grant_type": "refresh_token", "client_id": b.get("client_id"),
            "client_secret": b.get("client_secret"), "refresh_token": b.get("refresh_token")}, timeout=min(timeout, 30), opener=opener)
        if not isinstance(token, dict) or not isinstance(token.get("access_token"), str):
            raise OAuthFailure("oauth_refresh_invalid", "refresh response omitted an access token")
        b["access_token"] = token["access_token"]; b["refresh_token"] = token.get("refresh_token") or b.get("refresh_token")
        b["expires_at"] = int(time.time()) + int(token.get("expires_in", 3600))
        if token.get("scope"): b["scopes"] = sorted(set(str(token["scope"]).split()))
        _atomic_json(p, b, overwrite=True)
        return {"siteAlias": b.get("site_alias"), "scopes": b.get("scopes", []), "expiresAt": b["expires_at"], "rotated": True}
