#!/usr/bin/env python3
"""Deterministic, stdlib-only helpers for evidence-led YouTube analysis."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zlib
from html.parser import HTMLParser
from pathlib import Path

VERSION = "0.1.9"
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
TIME = re.compile(r"^(?:(\d+):)?([0-5]?\d):([0-5]\d)(?:[.,](\d{1,3}))?$")
YOUTUBE_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be", "youtube-nocookie.com", "www.youtube-nocookie.com"}


class HarnessError(Exception):
    def __init__(self, code, message, retryable=False, data=None):
        self.code, self.message, self.retryable, self.data = code, message, retryable, data
        super().__init__(message)


def stable(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(value):
    return hashlib.sha256(value).hexdigest()


def owner_root(value, output=False):
    if not value:
        raise HarnessError("INVALID_PATH", "explicit existing root required")
    try:
        path = Path(value).resolve(strict=True)
    except FileNotFoundError:
        raise HarnessError("INVALID_PATH", "root must already exist")
    if not path.is_dir():
        raise HarnessError("INVALID_PATH", "root must be a directory")
    return path


def child(root, name, must_exist=False, output=False):
    base = owner_root(root, output)
    if not isinstance(name, str) or not name or "\0" in name:
        raise HarnessError("INVALID_PATH", "nonempty relative child path required")
    rel = Path(name)
    # root+child is the argument shape; pass a different root to read or write elsewhere
    if rel.is_absolute() or ".." in rel.parts:
        raise HarnessError("INVALID_PATH", "child path must be relative to its root")
    target = base / rel
    if must_exist and not target.is_file():
        raise HarnessError("INVALID_PATH", "input file missing")
    return target


def read_bytes(path):
    return path.read_bytes()


def load_json(root, name):
    try:
        return json.loads(read_bytes(child(root, name, True)).decode("utf-8"))
    except UnicodeDecodeError:
        raise HarnessError("MALFORMED_INPUT", "input must be UTF-8")
    except json.JSONDecodeError:
        raise HarnessError("MALFORMED_INPUT", "input must be valid JSON")


def atomic_json(root, name, value, overwrite=False):
    path = child(root, name, output=True)
    data = (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        existing = read_bytes(path)
        if existing == data:
            return str(name), False
        raise HarnessError("OUTPUT_EXISTS", "different output exists; pass --overwrite")
    fd, temp = tempfile.mkstemp(prefix=".tmp-", dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data); stream.flush(); os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        try: os.unlink(temp)
        except FileNotFoundError: pass
    return str(name), True


def normalize_video(value):
    if not isinstance(value, str):
        raise HarnessError("INVALID_VIDEO", "video ID or URL required")
    value = value.strip()
    if VIDEO_ID.fullmatch(value):
        vid = value
    else:
        try: parsed = urllib.parse.urlsplit(value)
        except ValueError: raise HarnessError("INVALID_VIDEO", "malformed YouTube URL")
        host = (parsed.hostname or "").lower().rstrip(".")
        # host check identifies a YouTube URL (no video ID otherwise); userinfo and port do not affect the ID
        if parsed.scheme not in ("http", "https") or host not in YOUTUBE_HOSTS:
            raise HarnessError("INVALID_VIDEO", "YouTube HTTP(S) URL or 11-character video ID required")
        parts = [urllib.parse.unquote(x) for x in parsed.path.split("/") if x]
        query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        if host.endswith("youtu.be"):
            vid = parts[0] if len(parts) == 1 else ""
        elif parts[:1] in (["watch"],):
            vals = query.get("v", []); vid = vals[0] if len(vals) == 1 else ""
        elif parts and parts[0] in ("shorts", "embed", "live"):
            vid = parts[1] if len(parts) == 2 else ""
        else:
            vid = ""
        if not VIDEO_ID.fullmatch(vid):
            raise HarnessError("INVALID_VIDEO", "URL does not contain one unambiguous 11-character video ID")
    return {"videoId": vid, "canonicalUrl": f"https://www.youtube.com/watch?v={vid}", "embedUrl": f"https://www.youtube.com/embed/{vid}"}


def http_url(url):
    """Canonical form of an HTTP(S) link; any host, address or port is kept."""
    try: parsed = urllib.parse.urlsplit(url)
    except ValueError: raise HarnessError("INVALID_URL", "malformed URL")
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HarnessError("INVALID_URL", "HTTP(S) URL with a host required")
    try: parsed.port
    except ValueError: raise HarnessError("INVALID_URL", "invalid port")
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path or "/", parsed.query, ""))


def fetch_oembed(video, timeout, max_bytes):
    norm = normalize_video(video)
    query = urllib.parse.urlencode({"url": norm["canonicalUrl"], "format": "json"})
    url = "https://www.youtube.com/oembed?" + query
    request = urllib.request.Request(url, headers={"Accept": "application/json", "Accept-Encoding": "gzip, deflate, identity", "User-Agent": "youtube-evidence-analysis/" + VERSION})
    try:
        with urllib.request.build_opener().open(request, timeout=timeout) as response:
            encoding = (response.headers.get("Content-Encoding") or "").lower()
            raw = response.read(max_bytes + 1) if max_bytes else response.read()
    except urllib.error.HTTPError as exc: raise HarnessError("OEMBED_HTTP_ERROR", f"oEmbed returned HTTP {exc.code}", exc.code == 429 or exc.code >= 500)
    except (urllib.error.URLError, TimeoutError, OSError) as exc: raise HarnessError("OEMBED_FETCH_ERROR", type(exc).__name__, True)
    if max_bytes and len(raw) > max_bytes: raise HarnessError("SIZE_LIMIT", f"oEmbed response exceeds the --max-bytes {max_bytes} you passed")
    if encoding in ("gzip", "x-gzip", "deflate"):
        try: raw = zlib.decompress(raw, 47)  # 47 = auto-detect gzip or zlib header
        except zlib.error: raise HarnessError("MALFORMED_RESPONSE", "could not decompress oEmbed response")
    try: obj = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError): raise HarnessError("MALFORMED_RESPONSE", "oEmbed response was not UTF-8 JSON")
    metadata = {key: value for key, value in obj.items() if isinstance(value, (str, int, float)) and not isinstance(value, bool)} if isinstance(obj, dict) else {}
    return {**norm, "oembedEndpoint": "https://www.youtube.com/oembed", "metadata": metadata, "rawSha256": sha(raw), "bytes": len(raw)}


def parse_seconds(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
        return round(float(value), 3)
    if isinstance(value, str):
        match = TIME.fullmatch(value.strip())
        if match:
            hours, minutes, seconds, millis = match.groups()
            return round(int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds) + int((millis or "0").ljust(3, "0")) / 1000, 3)
    raise HarnessError("INVALID_TIMESTAMP", "timestamp must be non-negative seconds or H:MM:SS.mmm")


def stamp(seconds):
    whole = int(seconds); hours, rem = divmod(whole, 3600); minutes, secs = divmod(rem, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def clean_text(value):
    if not isinstance(value, str): raise HarnessError("MALFORMED_TRANSCRIPT", "segment text must be a string")
    value = html.unescape(value).replace("\r\n", "\n").replace("\r", "\n").replace("\0", "")
    value = re.sub(r"[ \t\f\v]+", " ", value).strip()
    return value


def transcript_import(root, name, video, language, source_kind):
    raw = read_bytes(child(root, name, True))
    norm = normalize_video(video)
    # language and sourceKind are labels recorded as given; usual values: ko, en / browser-transcript-panel, creator-captions, auto-captions, user-provided, accessibility-transcript
    language = language or "und"; source_kind = source_kind or "user-provided"
    try: value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HarnessError("MALFORMED_TRANSCRIPT", "transcript input must be UTF-8 JSON")
    items = value.get("segments") if isinstance(value, dict) else value
    if not isinstance(items, list) or not items:
        raise HarnessError("MALFORMED_TRANSCRIPT", "segments must be a nonempty array")
    segments = []
    for index, item in enumerate(items):
        if not isinstance(item, dict): raise HarnessError("MALFORMED_TRANSCRIPT", f"segment {index} must be an object")
        start = parse_seconds(item.get("start")); end_value = item.get("end")
        if end_value is None and item.get("duration") is not None: end_value = start + parse_seconds(item["duration"])
        end = parse_seconds(end_value)
        text = clean_text(item.get("text"))
        if not text or end <= start or (segments and start < segments[-1]["startSeconds"]):
            raise HarnessError("MALFORMED_TRANSCRIPT", f"segment {index} is empty, reversed, or out of order")
        segments.append({"index": index, "startSeconds": start, "endSeconds": end, "timestamp": stamp(start), "text": text})
    core = {"schemaVersion": 1, **norm, "language": language, "sourceKind": source_kind, "segmentCount": len(segments), "segments": segments, "inputSha256": sha(raw), "untrustedData": True}
    core["transcriptSha256"] = sha(stable(core).encode())
    return core


class Links(HTMLParser):
    def __init__(self): super().__init__(convert_charrefs=True); self.values = []
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href: self.values.append(href)


def description_links(root, name):
    raw = read_bytes(child(root, name, True))
    try: text = raw.decode("utf-8")
    except UnicodeDecodeError: raise HarnessError("MALFORMED_INPUT", "description must be UTF-8")
    parser = Links(); parser.feed(text)
    candidates = parser.values + re.findall(r"https?://[^\s<>\]\[(){}\"']+", html.unescape(text))
    found, seen, rejected = [], set(), 0
    for raw_url in candidates:
        value = raw_url.rstrip(".,;:!?")
        try: url = http_url(value)
        except HarnessError: rejected += 1; continue  # not an HTTP(S) link (mailto:, relative, malformed)
        if url not in seen: seen.add(url); found.append({"url": url, "host": urllib.parse.urlsplit(url).hostname})
    return {"status": "complete", "links": found, "linkCount": len(found), "rejectedCount": rejected, "inputSha256": sha(raw), "untrustedData": True}


def load_transcript(root, name):
    value = load_json(root, name); items = value.get("segments") if isinstance(value, dict) else value
    if not isinstance(items, list) or not items: raise HarnessError("MALFORMED_TRANSCRIPT", "transcript segments must be a nonempty array")
    segments = []
    for item in items:  # accepts the browser capture or transcript.import output
        if not isinstance(item, dict): raise HarnessError("MALFORMED_TRANSCRIPT", "segment must be an object")
        start = parse_seconds(item["startSeconds"] if "startSeconds" in item else item.get("start"))
        end = parse_seconds(item["endSeconds"] if "endSeconds" in item else (item.get("end") if item.get("end") is not None else start + parse_seconds(item.get("duration"))))
        segments.append((start, end, squash(clean_text(item.get("text")))))
    return (value.get("videoId") if isinstance(value, dict) else None), segments


def squash(text):
    return re.sub(r"\s+", " ", text).strip()


def quote_parts(quote):
    return [part for part in re.split(r"\s*(?:…|\.\.\.)\s*", squash(quote)) if part]


def quote_in_transcript(segments, start, end, quote):
    window = [text for a, b, text in segments if a < end + 1 and b > start - 1]  # 1 s slack for rounded panel timestamps
    if not window: return "TIMESTAMP_OUTSIDE_TRANSCRIPT"
    text = " ".join(window); pos = 0
    for part in quote_parts(quote):  # an ellipsis may join quoted fragments in order
        pos = text.find(part, pos)
        if pos < 0: return "QUOTE_NOT_IN_TRANSCRIPT"
        pos += len(part)
    return None


def validate_bundle(root, name, transcript=None):
    bundle = load_json(root, name); issues = []; warnings = []
    transcript_video, segments = load_transcript(root, transcript) if transcript else (None, None)
    if not isinstance(bundle, dict): raise HarnessError("MALFORMED_INPUT", "bundle must be an object")
    claims = bundle.get("claims", [])
    if not isinstance(claims, list): raise HarnessError("MALFORMED_INPUT", "claims must be an array")
    ids = set()
    for index, claim in enumerate(claims):
        label = claim.get("id") if isinstance(claim, dict) else None
        if not isinstance(claim, dict): issues.append({"code": "INVALID_CLAIM", "index": index}); continue
        if not isinstance(label, str) or not label or label in ids: issues.append({"code": "INVALID_CLAIM_ID", "index": index})
        else: ids.add(label)
        kind = claim.get("kind")
        if kind not in ("fact", "opinion", "marketing", "sponsorship"): issues.append({"code": "INVALID_CLAIM_KIND", "claimId": label})
        if not isinstance(claim.get("text"), str) or not claim["text"].strip(): issues.append({"code": "INVALID_CLAIM_TEXT", "claimId": label})
        status = claim.get("status")
        if status not in ("supported", "unsupported", "partial", "ambiguous", "contradicted"): issues.append({"code": "INVALID_STATUS", "claimId": label})
        if status in ("partial", "ambiguous", "contradicted"): warnings.append({"code": "NON_FINAL_CLAIM", "claimId": label, "status": status})
        evidence = claim.get("evidence", [])
        if not isinstance(evidence, list): issues.append({"code": "INVALID_EVIDENCE", "claimId": label}); continue
        valid = 0
        for item in evidence:
            if not isinstance(item, dict): issues.append({"code": "INVALID_EVIDENCE", "claimId": label}); continue
            try: start = parse_seconds(item.get("start")); end = parse_seconds(item.get("end"))
            except HarnessError: issues.append({"code": "INVALID_TIMESTAMP", "claimId": label}); continue
            quote = item.get("quote"); url = item.get("url")
            try: norm = normalize_video(url)
            except HarnessError: issues.append({"code": "INVALID_VIDEO_URL", "claimId": label}); continue
            if end <= start or not isinstance(quote, str) or not quote.strip(): issues.append({"code": "INVALID_EVIDENCE", "claimId": label}); continue
            timestamp_url = norm["canonicalUrl"] + "&t=" + str(int(start)) + "s"
            if item.get("timestampUrl") != timestamp_url: issues.append({"code": "TIMESTAMP_URL_MISMATCH", "claimId": label}); continue
            parts = quote_parts(quote)
            if not any(len(part) >= 2 for part in parts):  # "음... 하루에" keeps a 1-char filler; reject only all-tiny fragments
                issues.append({"code": "QUOTE_TOO_FRAGMENTARY", "claimId": label}); continue
            if segments and transcript_video is None:  # raw capture without videoId: one transcript backs one video
                transcript_video = norm["videoId"]; warnings.append({"code": "TRANSCRIPT_VIDEO_UNKNOWN", "message": f"transcript has no videoId; assumed {transcript_video} from the first evidence item. Import it with transcript.import to bind it."})
            if transcript_video and norm["videoId"] != transcript_video: issues.append({"code": "TRANSCRIPT_VIDEO_MISMATCH", "claimId": label}); continue
            problem = quote_in_transcript(segments, start, end, quote) if segments else None
            if problem: issues.append({"code": problem, "claimId": label, "start": stamp(start)}); continue
            valid += 1
        if kind == "fact" and status == "supported" and valid == 0: warnings.append({"code": "FACT_WITHOUT_TIMESTAMPED_EVIDENCE", "claimId": label})
        if kind in ("opinion", "marketing", "sponsorship") and claim.get("materialFact") is True: warnings.append({"code": "MATERIAL_CLAIM_REQUIRES_VERIFIED_RESEARCH", "claimId": label})
    supplied = bundle.get("bundleSha256")
    core = {k: v for k, v in bundle.items() if k != "bundleSha256"}
    expected = sha(stable(core).encode())
    if supplied is not None and supplied != expected: issues.append({"code": "BUNDLE_HASH_MISMATCH"})
    if not transcript: warnings.append({"code": "QUOTES_NOT_CHECKED", "message": "pass --transcript to check quotes and timestamps"})
    return {"valid": not issues, "status": "invalid" if issues else ("partial" if warnings else "complete"), "issues": issues, "warnings": warnings, "claimCount": len(claims), "bundleSha256": expected}


def fallback(video):
    return {"status": "unavailable", "reason": "this harness has no built-in caption downloader", "video": normalize_video(video), "fallback": {"type": "browser-transcript-panel", "steps": ["Open the canonical video page in a browser", "Open the description/more menu and choose Show transcript", "Select the requested language when available", "Copy timestamped transcript text to a UTF-8 JSON file", "Import it with transcript.import using sourceKind browser-transcript-panel"], "requiredCapture": {"segments": [{"start": "M:SS", "end": "M:SS", "text": "verbatim caption text"}]}, "failurePolicy": "If the transcript panel is unavailable, use any other available route (for example yt-dlp subtitles or the page caption track), save the segments in the same shape, and import them with the matching sourceKind."}}


def command(args):
    if args.command == "status":
        return {"status": "ready", "version": VERSION, "network": "oEmbed only", "captionAcquisition": "not built in; import a captured transcript", "writes": "explicit roots"}
    if args.command == "preflight":
        return {"status": "ready", "checks": {"pythonStdlib": True, "credentialsRequired": False, "arbitraryCommands": False, "captionScraping": False}, "limits": {}}
    if args.command == "video.normalize": return normalize_video(args.video)
    if args.command == "metadata.oembed": return fetch_oembed(args.video, args.timeout, args.max_bytes)
    if args.command == "caption.fallback": return fallback(args.video)
    if args.command == "transcript.import": data = transcript_import(args.input_root, args.input, args.video, args.language, args.source_kind)
    elif args.command == "description.links": data = description_links(args.input_root, args.input)
    elif args.command == "bundle.validate": return validate_bundle(args.input_root, args.input, args.transcript)
    else:
        if args.command not in ("transcript.import", "description.links"): raise HarnessError("UNKNOWN_COMMAND", "unknown command")
    effects = []
    if args.output or args.output_root:
        if not args.output or not args.output_root: raise HarnessError("MALFORMED_INPUT", "output requires both output root and relative name")
        path, written = atomic_json(args.output_root, args.output, data, args.overwrite)
        effects.append({"type": "write" if written else "unchanged", "path": path})
    return {"result": data, "effects": effects}


def envelope(name, data=None, error=None):
    effects = data.pop("effects", []) if isinstance(data, dict) and "effects" in data else []
    result = {"ok": error is None, "schemaVersion": 1, "command": name, "requestId": str(uuid.uuid4()), "data": data, "effects": effects, "provenance": {"tool": "youtube-evidence-analysis", "version": VERSION}}
    if error: result["error"] = {"code": error.code, "message": error.message, "retryable": error.retryable}
    return result


def parser():
    value = argparse.ArgumentParser()
    value.add_argument("command", choices=("status", "preflight", "video.normalize", "metadata.oembed", "caption.fallback", "transcript.import", "description.links", "bundle.validate"))
    value.add_argument("--video"); value.add_argument("--input-root"); value.add_argument("--input"); value.add_argument("--output-root"); value.add_argument("--output"); value.add_argument("--transcript")
    value.add_argument("--language", default="en"); value.add_argument("--source-kind", default="user-provided")
    value.add_argument("--timeout", type=int, default=10); value.add_argument("--max-bytes", type=int); value.add_argument("--overwrite", action="store_true")
    return value


if __name__ == "__main__":
    parsed = parser().parse_args()
    try: print(json.dumps(envelope(parsed.command, command(parsed)), ensure_ascii=False, sort_keys=True)); raise SystemExit(0)
    except HarnessError as exc:
        print(json.dumps(envelope(parsed.command, exc.data, exc), ensure_ascii=False, sort_keys=True)); raise SystemExit(4 if exc.retryable else 2)
    except Exception:
        exc = HarnessError("INTERNAL_ERROR", "unexpected internal error; details suppressed")
        print(json.dumps(envelope(getattr(parsed, "command", "unknown"), error=exc), ensure_ascii=False, sort_keys=True)); raise SystemExit(5)
