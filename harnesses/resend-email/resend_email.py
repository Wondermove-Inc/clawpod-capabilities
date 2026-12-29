#!/usr/bin/env python3
"""Resend HTTPS API harness; stdout is always one redacted JSON object. Resend decides what it accepts; the harness only warns."""
from __future__ import annotations

import argparse, base64, csv, datetime, hashlib, html as htmllib, http.client, io, json, mimetypes, os, re, socket, stat, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request, uuid, zoneinfo
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

VERSION = "0.3.0"
SCHEMA = "1.0"
DEFAULT_BASE = "https://api.resend.com"
SECRET_KEYS = {"authorization", "api_key", "apikey", "token", "secret", "signing_secret", "credential"}
SECRET_RE = re.compile(r"(?i)(bearer\s+\S+|re_[A-Za-z0-9_-]{8,})")
EMAIL_RE = re.compile(r"^[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+$")
ONBOARDING_STATE_FIELDS = {"provider_accepted", "message_id", "accepted_at", "sender_domain", "test_recipient_sha256"}
TEST_SENDER_DOMAIN = "resend.dev"
TEST_SENDER = "onboarding@resend.dev"
TEST_RECIPIENT = "delivered@resend.dev"
TEST_MODE_REACH = "the Resend account owner's own email address and resend.dev test addresses (delivered@, bounced@, complained@resend.dev)"
LISTED = 100             # longer lists report only the people who still need attention
BULK_SECONDS = 90        # stop starting requests before the 120 s Gateway timeout would drop the report
SEND_ONLY = "the key may only send mail; delivery results, domains, the exclusion list and received mail need a key with Full access"
TROUBLE = {"bounced":"no such address or the mailbox refused it","complained":"the reader marked it as spam","suppressed":"not sent: this address bounced or complained before","failed":"Resend could not send it","delivery_delayed":"the receiving server is slow or full; Resend keeps trying","canceled":"taken back before it went out"}
KEY_SECONDS = 23*3600    # Resend forgets an idempotency key after 24 hours; an hour of margin
WAIT_MAX = 30            # longest Retry-After worth waiting for inside one run
FIELD_RE = re.compile(r"\{\{\s*([^{}|]+?)\s*(?:\|([^{}]*))?\}\}")
IMG_RE = re.compile(r"""(<img\b(?:[^>"']|"[^"]*"|'[^']*')*?\ssrc\s*=\s*)(?:(["'])(.*?)\2|([^\s"'>]+))""", re.I | re.S)
OTHER_PICTURES_RE = re.compile(r"""\ssrcset\s*=\s*(?:"([^"]*)"|'([^']*)')|\sbackground\s*=\s*["']?([^"'\s>]+)|url\(([^)]*)\)""", re.I)
WARNINGS: list[str] = []

def warn(message: str) -> None:
    if message not in WARNINGS: WARNINGS.append(message)

class HarnessError(Exception):
    def __init__(self, code: str, message: str, *, retryable: bool = False, status: int | None = None, retry_after: float | None = None, unknown: bool = False):
        super().__init__(message); self.code=code; self.retryable=retryable; self.status=status; self.retry_after=retry_after
        self.unknown=unknown  # Resend may have accepted the mail although no usable answer came back

def redact(value: Any, key: str = "") -> Any:
    if key.lower() in SECRET_KEYS: return "[REDACTED]"
    if isinstance(value, str): return SECRET_RE.sub("[REDACTED]", value)
    if isinstance(value, dict): return {k: redact(v, k) for k, v in value.items()}
    if isinstance(value, list): return [redact(v) for v in value]
    return value

def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()

def output(command: str, ok: bool, *, data: Any = None, error: HarnessError | None = None, effects: str = "none", retry: dict | None = None) -> dict:
    result={"schema_version":SCHEMA,"ok":ok,"command":command,"request_id":str(uuid.uuid4()),"effects":{"status":effects},"retry":retry or {"retryable":False,"retry_after_seconds":None},"warnings":list(WARNINGS)}
    if data is not None: result["data"]=redact(data)
    if error: result["error"]={"code":error.code,"message":str(error),"http_status":error.status}
    return redact(result)

def email(value: str, field: str) -> str:
    value=value.strip().lower()
    if not EMAIL_RE.fullmatch(value): raise HarnessError("invalid_input", f"{field} contains an invalid email address")
    return value

def emails(raw: str | None, field: str) -> list[str]:
    if not raw: return []
    try: values=json.loads(raw)
    except json.JSONDecodeError: values=[x.strip() for x in raw.split(",") if x.strip()]
    if isinstance(values,str): values=[values]
    if not isinstance(values,list): raise HarnessError("invalid_input", f"{field} must be an address or a list of addresses")
    def one(x):
        name,mark,address=x.rpartition("<")
        if not mark: return email(x,field)
        address=email(address.strip().rstrip(">"),field); return f"{name.strip()} <{address}>" if name.strip() else address
    return [one(str(x)) for x in values]

def api_key() -> str:
    key=os.environ.get("RESEND_API_KEY","")
    if not key: raise HarnessError("not_connected", "credential unavailable; pass an owner-authorized memory-secret pointer as RESEND_API_KEY in secretRefs to both Gateway prepare and run")
    return key

class Client:
    def __init__(self, base: str, timeout: float, retries: int):
        if not base.startswith("https://"): warn("base URL is not HTTPS; the API key travels unencrypted")
        self.base=base.rstrip("/"); self.timeout=timeout; self.retries=retries; self.pause=time.sleep; self.deadline=float("inf")
    def request(self, method: str, path: str, body: dict | list | None = None, idem: str | None = None) -> tuple[dict,int,float|None]:
        payload=None if body is None else json.dumps(body,separators=(",",":")).encode()
        headers={"Authorization":"Bearer "+api_key(),"Content-Type":"application/json","User-Agent":"clawpod-resend-email/"+VERSION}
        if idem: headers["Idempotency-Key"]=idem
        unknown=False
        for attempt in range(self.retries+1):
            wait=.25*2**attempt
            try:
                req=urllib.request.Request(self.base+path,data=payload,headers=headers,method=method)
                with urllib.request.urlopen(req,timeout=self.timeout) as response: raw=response.read()
                try: return (json.loads(raw) if raw else {},attempt+1,None)
                except ValueError: return ({},attempt+1,None)
            except urllib.error.HTTPError as exc:
                try: detail=provider_error(exc.read())
                except (OSError,http.client.HTTPException): detail=""
                retry_after=parse_retry_after(exc.headers.get("Retry-After")); quota="quota_exceeded" in detail; busy="concurrent_idempotent_requests" in detail
                if exc.code>=500 or busy: unknown=True
                if exc.code==429 or busy: wait=max(1,retry_after or 0)
                code="rate_limited" if exc.code==429 else "unauthorized" if exc.code==401 else "already_used" if "invalid_idempotent_request" in detail else "provider_rejected" if 400<=exc.code<500 and not busy else "backend_failure"
                error=HarnessError(code,"Resend API request failed"+(f": {detail}" if detail else ""),retryable=exc.code==429 and not quota or exc.code>=500 or busy,status=exc.code,retry_after=retry_after,unknown=unknown and exc.code not in {400,422})
            except (OSError,http.client.HTTPException) as exc:
                # Refused or unresolved means nothing was sent; any other break may have come after Resend took the mail.
                unknown=unknown or not isinstance(getattr(exc,"reason",exc),(ConnectionRefusedError,socket.gaierror))
                error=HarnessError("transport_failure",f"Resend API unavailable: {exc}",retryable=True,unknown=unknown)
            if not error.retryable or attempt==self.retries or wait>WAIT_MAX or time.monotonic()+wait>self.deadline: raise error
            self.pause(wait)
        raise AssertionError

def provider_error(raw: bytes) -> str:
    try: body=json.loads(raw.decode("utf-8","replace"))
    except (ValueError,AttributeError): return ""
    if not isinstance(body,dict): return ""
    parts=[str(body[k]) for k in ("name","message") if isinstance(body.get(k),str) and body[k]]
    return SECRET_RE.sub("[REDACTED]"," - ".join(parts))[:300]

def parse_retry_after(value: str | None) -> float | None:
    if value is None: return None
    try: return max(0.0,float(value))
    except ValueError: return None

def attachment(item: str | dict) -> dict:
    """A local path, a hosted https URL (Resend fetches it), or {path, filename, contentId, contentType}; contentId makes it an inline picture (cid:)."""
    spec={"path":item} if isinstance(item,str) else {re.sub("([A-Z])",r"_\1",str(k)).lower():v for k,v in item.items()} if isinstance(item,dict) else {}
    path=spec.get("path")
    if not isinstance(path,str) or not path: raise HarnessError("invalid_input","each attachment needs a path (local file or https URL)")
    if re.match(r"(?i)https?://",path):
        out={"filename":spec.get("filename") or urllib.parse.unquote(path.split("?")[0].rstrip("/").rsplit("/",1)[-1]) or "attachment","path":path}
    else:
        p=Path(path)
        if not p.is_file(): raise HarnessError("invalid_input",f"attachment {path} is not an existing file")
        out={"filename":spec.get("filename") or p.name,"content":base64.b64encode(p.read_bytes()).decode(),"content_type":mimetypes.guess_type(p.name)[0] or "application/octet-stream"}
    if spec.get("content_type"): out["content_type"]=spec["content_type"]
    if spec.get("content_id"): out["content_id"]=str(spec["content_id"])
    return out

def when(raw: str | None, zone: str) -> str | None:
    """A date and time as people write it, with its time zone; anything else ("in 1 hour") is left to Resend."""
    if not raw: return None
    text=raw.strip(); m=re.fullmatch(r"(\d{4})[-/.] ?(\d{1,2})[-/.] ?(\d{1,2})\.?(?:[T ]+(\d{1,2}):(\d{2}))?( ?KST)?",text)
    if m and m[6]: zone="Asia/Seoul"
    if m: text=f"{m[1]}-{int(m[2]):02d}-{int(m[3]):02d}T{int(m[4] or 0):02d}:{m[5] or '00'}"
    if m and not m[4]: warn(f"scheduledAt {raw} has no time of day; it goes out at 00:00")
    try: at=datetime.datetime.fromisoformat(text.replace("Z","+00:00"))
    except ValueError: warn(f"scheduledAt '{raw}' is passed on for Resend to understand, in its own time zone unless the text names one; write it like 2027-01-05 09:00 to use {zone}"); return text
    if at.tzinfo is None:
        try: at=at.replace(tzinfo=zoneinfo.ZoneInfo(zone))
        except (zoneinfo.ZoneInfoNotFoundError,ValueError): raise HarnessError("invalid_input",f"timezone {zone} is unknown; use a name such as Asia/Seoul") from None
    left=(at-datetime.datetime.now(datetime.timezone.utc)).total_seconds()
    if left<0: warn(f"{at.isoformat()} has already passed; Resend sends such mail at once or refuses it")
    if left>30*86400: warn(f"{at.isoformat()} is more than 30 days away, the furthest Resend schedules")
    return at.isoformat()

def json_arg(raw: str, field: str) -> Any:
    try: return json.loads(raw)
    except json.JSONDecodeError as exc: raise HarnessError("invalid_input",f"{field} is not valid JSON: {exc}") from None

def message_headers(raw: str | None) -> dict:
    if not raw: return {}
    value=json_arg(raw,"headers")
    if not isinstance(value,dict): raise HarnessError("invalid_input",'headers must be an object such as {"List-Unsubscribe":"<https://example.com/u>"}')
    return {str(k):re.sub(r"[\r\n]+"," ",str(v)) for k,v in value.items() if v is not None}

def embed_images(html: str, folder: Path | None) -> tuple[str,list[dict]]:
    """Pictures an HTML file refers to by relative path travel inside the mail: src becomes cid: and the file an inline attachment."""
    found: dict[str,dict]={}
    def swap(m):
        ref=htmllib.unescape(m[3] if m[3] is not None else m[4]).strip()
        if ref.lower().startswith("data:"): warn("data: pictures are not shown by Gmail and Outlook; use picture files or https links")
        if not ref or re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|#",ref): return m[0]
        p=folder/urllib.parse.unquote(ref.split("?")[0]) if folder else None
        kind=mimetypes.guess_type(ref.split("?")[0])[0] or ""
        if not p or not kind.startswith("image/") or not p.is_file(): warn(f"picture {ref} was not found and will look broken"); return m[0]
        key=str(p)
        if key not in found: found[key]=attachment({"path":key,"contentId":f"img{len(found)+1:02d}-"+re.sub(r"[^A-Za-z0-9._-]+","-",p.name)[-80:]})
        return f"{m[1]}\"cid:{found[key]['content_id']}\""
    for groups in OTHER_PICTURES_RE.findall(html):
        for ref in (x.split()[0] for x in "".join(groups[:2]).split(",") if x.strip()) if "".join(groups[:2]) else groups[2:]:
            ref=htmllib.unescape(ref).strip("\"' ")
            if ref and not re.match(r"(?i)[a-z][a-z0-9+.-]*:|//|#",ref): warn(f"picture {ref} in srcset, background or CSS url() stays out of the mail; use <img src> or an https address")
    return IMG_RE.sub(swap,html),list(found.values())

def body_part(a, kind: str) -> str | None:
    inline=getattr(a,kind,None); path=getattr(a,kind+"_file",None)
    if inline and path: raise HarnessError("invalid_input",f"use --{kind} or --{kind}-file, not both")
    if not path: return inline
    p=Path(path)
    if not p.is_file(): raise HarnessError("invalid_input",f"--{kind}-file must be an existing file")
    try: return p.read_text(encoding="utf-8")
    except UnicodeDecodeError: raise HarnessError("invalid_input",f"--{kind}-file must be UTF-8 text") from None

def message_from_args(a, recipient: str | None = None) -> dict:
    to=[recipient] if recipient else emails(a.to,"to")
    if not to: raise HarnessError("invalid_input","at least one recipient is required")
    text=body_part(a,"text"); html=body_part(a,"html")
    msg={"from":a.from_address,"to":to,"subject":a.subject}
    email(a.from_address.rsplit("<",1)[-1].rstrip(">"),"from")
    pictures=[]
    if html:
        source=getattr(a,"html_file",None)
        html,pictures=embed_images(html,Path(source).absolute().parent if source else None)
    if text: msg["text"]=text
    if html: msg["html"]=html
    cc=emails(getattr(a,"cc",None),"cc"); bcc=emails(getattr(a,"bcc",None),"bcc"); reply=emails(a.reply_to,"reply_to")
    if recipient and (cc or bcc): warn("bulk send copies cc/bcc on every per-recipient message")
    if cc: msg["cc"]=cc
    if bcc: msg["bcc"]=bcc
    if reply: msg["reply_to"]=reply
    at=when(getattr(a,"scheduled_at",None),getattr(a,"timezone",None) or "Asia/Seoul")
    if at: msg["scheduled_at"]=at
    headers=message_headers(getattr(a,"headers",None))
    if headers: msg["headers"]=headers
    more=json_arg(a.attachments,"attachments") if getattr(a,"attachments",None) else []
    items=[attachment(x) for x in [*(a.attachment or []),*(more if isinstance(more,list) else [more])]]+pictures
    if items: msg["attachments"]=items
    missing=set(re.findall(r"""src\s*=\s*["']cid:([^"']+)""",html or "",re.I))-{x.get("content_id") for x in items}
    if missing: warn("the HTML shows cid: pictures that are not attached: "+", ".join(sorted(missing)))
    return msg

def read_rows(path: str) -> list:
    """Recipients from CSV (header row; Excel's Korean encoding is fine), JSON, or one address per line."""
    p=Path(path)
    if not p.is_file(): raise HarnessError("invalid_input",f"--recipients-file {path} is not an existing file")
    raw=p.read_bytes()
    if raw[:4]==b"PK\x03\x04": raise HarnessError("invalid_input",f"{p.name} is an Excel workbook; save the sheet as CSV")
    if raw[:2] in {b"\xff\xfe",b"\xfe\xff"}: text=raw.decode("utf-16","replace")
    elif b"\0" in raw[:200]: text=raw.decode("utf-16-le" if raw[1::2].count(0)>raw[::2].count(0) else "utf-16-be","replace")
    else:
        try: text=raw.decode("utf-8-sig")
        except UnicodeDecodeError: text=raw.decode("cp949","replace")
    if p.suffix.lower()==".json":
        value=json_arg(text,"recipients file")
        return value if isinstance(value,list) else [value]
    lines=text.strip().splitlines()
    if not lines: return []
    separator=lambda line: max("\t;,",key=line.count)
    try:
        if "@" in lines[0]:     # no header row: columns are {{1}}, {{2}}…; a line of nothing but addresses is that many people
            rows=[[c.strip() for c in next(csv.reader([x],delimiter=separator(x),skipinitialspace=True))] for x in lines if x.strip()]
            return [y for row in rows for y in ([c for c in row if c] if all(address_of(c) for c in row if c) and len([c for c in row if c])>1 else [{str(n):c for n,c in enumerate(row,1)}])]
        return [{(k or "").strip():(v or "").strip() for k,v in row.items() if isinstance(v,str)} for row in csv.DictReader(io.StringIO(text.strip()),delimiter=separator(lines[0]))]
    except csv.Error as exc: raise HarnessError("invalid_input",f"{p.name} cannot be read as CSV: {exc}") from None

def address_of(text: str) -> str:
    address=text.rsplit("<",1)[-1].rstrip("> ").strip().lower()
    return address if EMAIL_RE.fullmatch(address) else ""

def recipients_from_args(a) -> list[tuple[str,dict]]:
    """Unique addresses with their merge values. With a recipients file, `to` selects rows of it (a test, a retry)."""
    rows=read_rows(a.recipients_file) if getattr(a,"recipients_file",None) else []
    try: listed=json.loads(a.to) if a.to else []
    except json.JSONDecodeError: listed=[x.strip() for x in re.split(r"[,;\n]",a.to) if x.strip()]
    listed=listed if isinstance(listed,list) else [listed]
    bad=[]; repeated=0
    def parse(items):
        nonlocal repeated
        out={}
        for x in items:
            values={str(k).strip():"" if v is None else str(v) for k,v in x.items()} if isinstance(x,dict) else {}
            named=[v for k,v in values.items() if k.casefold() in {"email","e-mail","email address","이메일","메일","이메일 주소","이메일주소"}]
            # a blank mail column means no address, never the one of somebody else in the row (a referrer, a manager)
            raw=next(filter(None,named),"") if named else next((v for v in values.values() if address_of(v)),"") if values else str(x)
            address=address_of(raw)
            if address in out: repeated+=1
            elif address: out[address]=values
            elif any(values.values()) or not values: bad.append(raw or json.dumps(x,ensure_ascii=False))
        return out
    known=parse(rows); picked=parse(listed)
    result=[(k,v or known.get(k,{})) for k,v in picked.items()] if picked else list(known.items()) if not listed else []
    if bad: warn(f"skipped {len(bad)} entries without a valid address: "+", ".join(bad[:10]))
    if repeated: warn(f"{repeated} repeated addresses get one mail each")
    if getattr(a,"exclude_file",None):
        out=set(re.findall(r"""[^\s<>@,;:"'\\()\[\]]+@[^\s<>@,;:"'\\()\[\]]+\.[^\s<>@,;:"'\\()\[\]]+""",json.dumps(read_rows(a.exclude_file),ensure_ascii=False).lower()))
        copied=sorted(out&{address_of(x) for x in emails(getattr(a,"cc",None),"cc")+emails(getattr(a,"bcc",None),"bcc")})
        if copied: warn("cc/bcc still copies people of the exclude file: "+", ".join(copied))
        kept=[x for x in result if x[0] not in out]
        warn(f"{len(result)-len(kept)} of {len(result)} people are in the exclude file ({len(out)} addresses) and get nothing"); result=kept
    strangers=[k for k,v in picked.items() if rows and not v and k not in known]
    if strangers: warn(f"{len(strangers)} addresses in to are not in the recipients file and have no merge values: "+", ".join(strangers[:10]))
    if not result: raise HarnessError("invalid_input","at least one recipient with a valid email address is required")
    return result

def merge(base: dict, address: str, values: dict, known: set[str]) -> dict:
    """The message for one recipient: {{name}} or {{name|default}} in subject, bodies and headers."""
    data={k.casefold():v for k,v in values.items()}; data["email"]=address
    def fill(text: str, html: bool=False, line: bool=False) -> str:
        out=""; end=0
        for m in FIELD_RE.finditer(text):
            out+=text[end:m.start()]; end=m.end(); key=m[1].casefold(); value=data.get(key,"")
            if key not in known and m[2] is None: out+=m[0]; continue
            if not value: out+=m[2] or ""; continue
            if line: value=re.sub(r"[\r\n]+"," ",value)
            url=re.search(r"""(?i)(?:https?://|mailto:)[^\s"'<>]+$""",out[-2000:])      # inside an address, not the start of one
            if url and url[0][-1] not in "),": value=urllib.parse.quote(value,safe=("" if re.search("[?#]",url[0]) else "/")+("%" if re.search("%[0-9A-Fa-f]{2}",value) else ""))
            out+=htmllib.escape(value,quote=True) if html else value
        return out+text[end:]
    msg={**base,"to":[address],"subject":fill(base["subject"],line=True)}
    if "text" in base: msg["text"]=fill(base["text"])
    if "html" in base: msg["html"]=fill(base["html"],html=True)
    if "headers" in base:
        # A header with a hole in it (List-Unsubscribe: <>) is worse than none.
        msg["headers"]={k:fill(v,line=True) for k,v in base["headers"].items() if all(m[2] or data.get(m[1].casefold()) for m in FIELD_RE.finditer(v))}
        if not any(k.casefold()=="list-unsubscribe" for k in msg["headers"]): msg["headers"]={k:v for k,v in msg["headers"].items() if k.casefold()!="list-unsubscribe-post"}
        if not msg["headers"]: del msg["headers"]
    return msg

def merge_fields(msg: dict, headers: bool = True) -> dict[str,bool]:
    """Placeholder name -> does every use have a default."""
    out: dict[str,bool]={}
    for part in (msg["subject"],msg.get("text",""),msg.get("html",""),*(msg.get("headers",{}).values() if headers else ())):
        for m in FIELD_RE.finditer(part): out[m[1]]=out.get(m[1],True) and m[2] is not None
    return out

class Pacer:
    """Spaces request starts so that all threads together stay under ratePerSecond."""
    def __init__(self, rate: float): self.gap=1/rate if rate>0 else 0; self.next=0.0; self.lock=threading.Lock()
    def wait(self) -> None:
        with self.lock: start=max(self.next,time.monotonic()); self.next=start+self.gap
        time.sleep(max(0,start-time.monotonic()))
    def pause(self, seconds: float) -> None:
        """Resend asked to slow down: hold every thread, then take the next turn."""
        with self.lock: self.next=max(self.next,time.monotonic()+seconds)
        self.wait()

class SendLog:
    """Who already got this mailing, on disk, so that a repeat after a crash, an edited list or more than 24 hours reaches nobody twice. Holds address hashes, never addresses or content."""
    def __init__(self, base_key: str):
        self.salt=base_key; self.lock=threading.Lock(); self.sent: dict[str,dict]={}; self.open: dict[str,float]={}; self.path: Path | None=None
        try:
            folder=Path(os.environ.get("XDG_STATE_HOME") or Path.home()/".local/state")/"clawpod/resend-email"
            folder.mkdir(parents=True,exist_ok=True,mode=0o700); path=folder/(hashlib.sha256(base_key.encode()).hexdigest()+".jsonl")
            for line in path.read_text(encoding="utf-8",errors="replace").splitlines() if path.is_file() else []:
                try: x=json.loads(line); who,what,at=x["who"],x["what"],float(x["at"])
                except (ValueError,KeyError,TypeError): continue     # a line cut off by a crash or damaged; the others still count
                if what=="try": self.open.setdefault(who,at)
                else: self.open.pop(who,None)
                if what=="sent": self.sent[who]=x
            self.path=path
        except (OSError,RuntimeError,UnicodeError) as exc: self.lost(exc)
    def lost(self, exc: Exception) -> None:
        self.path=None; warn(f"the send log is not available ({exc}); a repeated run is protected by Resend's keys for 24 hours only")
    def who(self, address: str) -> str: return hashlib.sha256(f"{self.salt}:{address}".encode()).hexdigest()
    def write(self, address: str, what: str, **more) -> None:
        with self.lock:
            if not self.path: return
            try:
                fd=os.open(self.path,os.O_WRONLY|os.O_APPEND|os.O_CREAT,0o600)
                try: os.write(fd,("\n"+json.dumps({"who":self.who(address),"what":what,"at":time.time(),**more},separators=(",",":"))).encode()); os.fsync(fd)
                finally: os.close(fd)
            except OSError as exc: self.lost(exc)

def domain_of(address: str) -> str: return address.rsplit("@",1)[1].rstrip(">").lower()

def sender_mode(address: str) -> str:
    return "test" if domain_of(address)==TEST_SENDER_DOMAIN else "domain"

def private_state_path(raw: str) -> Path:
    path=Path(raw).expanduser().absolute()
    path.parent.mkdir(parents=True,exist_ok=True)
    if stat.S_IMODE(path.parent.stat().st_mode) & 0o077: warn("onboarding state folder is readable by other users")
    return path

def read_onboarding_state(raw: str | None) -> dict | None:
    if not raw: return None
    path=private_state_path(raw)
    if not path.is_file(): return None
    try: value=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,UnicodeError,json.JSONDecodeError): return None
    if not isinstance(value,dict) or set(value)!=ONBOARDING_STATE_FIELDS: return None
    if value.get("provider_accepted") is not True: return None
    if not all(isinstance(value.get(k),str) and value[k] for k in ONBOARDING_STATE_FIELDS-{"provider_accepted"}): return None
    if not re.fullmatch(r"[0-9a-f]{64}",value["test_recipient_sha256"]): return None
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",value["message_id"]): return None
    if not re.fullmatch(r"[a-z0-9.-]+\.[a-z0-9-]+",value["sender_domain"]): return None
    try: datetime.datetime.fromisoformat(value["accepted_at"].replace("Z","+00:00"))
    except ValueError: return None
    return value

def write_onboarding_state(raw: str, value: dict) -> None:
    path=private_state_path(raw)
    fd,tmp=tempfile.mkstemp(prefix=".resend-onboarding-",dir=path.parent)
    try:
        os.fchmod(fd,0o600)
        with os.fdopen(fd,"w",encoding="utf-8") as stream:
            json.dump(value,stream,sort_keys=True,separators=(",",":")); stream.write("\n"); stream.flush(); os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        try: os.unlink(tmp)
        except FileNotFoundError: pass

def onboarding_status(state_path: str | None) -> dict:
    connected=bool(os.environ.get("RESEND_API_KEY"))
    state=read_onboarding_state(state_path)
    complete=connected and state is not None
    mode=None if not state else "test" if state["sender_domain"]==TEST_SENDER_DOMAIN else "domain"
    return {"state":"onboarding_complete" if complete else "connected_not_verified" if connected else "installed_but_unconnected","onboarding":"onboarding_complete" if complete else "onboarding_incomplete","credential_available":connected,"provider_test_accepted":bool(state),"sender_mode":mode,"can_send_to_anyone":mode=="domain","delivery_confirmed":False}

def preview_data(msg: dict, count: int) -> dict:
    safe={k:v for k,v in msg.items() if k not in {"text","html","attachments"}}
    safe["content"]={"text_bytes":len(msg.get("text","").encode()),"html_bytes":len(msg.get("html","").encode()),"attachment_count":len(msg.get("attachments",[])),"inline_picture_count":sum("content_id" in x for x in msg.get("attachments",[]))}
    return {"authorized":True,"recipient_count":count,"message":safe,"intent_digest":digest(msg)}

def write_preview(msg: dict, directory: str) -> str:
    """Write preview.html: the envelope, the HTML body as clients render it, then the text part."""
    d=Path(directory); d.mkdir(parents=True,exist_ok=True)
    esc=htmllib.escape; font="Pretendard,'Apple SD Gothic Neo','Malgun Gothic','Noto Sans KR','Noto Sans CJK KR',sans-serif"
    rows="".join(f'<tr><td style="padding:2px 12px 2px 0;color:#57606a">{k}</td><td style="padding:2px 0">{esc(", ".join(v) if isinstance(v,list) else str(v))}</td></tr>' for k,v in (("From",msg["from"]),("To",msg["to"]),("Subject",msg["subject"])))
    head=f'<div style="font:14px/1.5 {font};color:#1f2328;background:#fff;border-bottom:1px solid #d0d7de;padding:12px 16px"><table role="presentation" style="border-collapse:collapse">{rows}</table></div>'
    text=msg.get("text")
    tail=f'<div style="font:14px/1.6 {font};color:#1f2328;background:#fff;border-top:1px solid #d0d7de;padding:12px 16px"><div style="color:#57606a">Text part</div><pre style="white-space:pre-wrap;word-break:keep-all;font:inherit;margin:8px 0 0">{esc(text) if text else "(none: clients that do not render HTML show nothing)"}</pre></div>'
    body=msg.get("html")
    if body:
        m=re.search(r"<body\b[^>]*>",body,re.I)
        page=body[:m.end()]+head+body[m.end():] if m else head+body
        page=re.sub(r"(?i)</body>",lambda _:tail+"</body>",page,count=1) if re.search(r"(?i)</body>",page) else page+tail
    else:
        page=f'<!doctype html><html lang="ko"><head><meta charset="utf-8"></head><body style="margin:0">{head}{tail}</body></html>'
    for x in msg.get("attachments",[]):
        if x.get("content_id"): page=page.replace("cid:"+x["content_id"],x.get("path") or f"data:{x['content_type']};base64,{x['content']}")
    out=d/"preview.html"; out.write_text(page,encoding="utf-8"); return str(out)

def paged(client: Client, path: str, **query):
    """Every item of a list, newest first."""
    query={k:v for k,v in {"limit":100,**query}.items() if v}
    while True:
        page,_,_=client.request("GET",path+"?"+urllib.parse.urlencode(query)); items=page.get("data") or []
        yield from items
        if not items or not page.get("has_more"): return
        query["after"]=items[-1]["id"]

def mailing(a) -> dict[str,float]:
    """Message id -> when it was handed over: from ids, or everything sent under an idempotencyKey."""
    if a.ids:
        try: listed=json.loads(a.ids)
        except json.JSONDecodeError: listed=re.split(r"[,\s]+",a.ids)
        return {str(x).strip():0.0 for x in (listed if isinstance(listed,list) else [listed]) if str(x).strip()}
    if not a.idempotency_key: return {}
    found={x["id"]:float(x["at"]) for key in (a.idempotency_key,"send:"+a.idempotency_key) for x in SendLog(key).sent.values() if x.get("id")}
    if not found: raise HarnessError("not_found","nothing was sent from here under this idempotencyKey; give the message ids instead")
    return found

def slug(url: str) -> str: return urllib.parse.quote(url,safe="")

def look_up(client: Client, wanted: dict[str,float]) -> list[dict]:
    """The mails behind the ids: one request each for a few, page by page for a whole mailing."""
    if len(wanted)<=20:
        out=[]
        for i in wanted:
            try: out.append(client.request("GET","/emails/"+slug(i))[0])
            except HarnessError as exc:
                if exc.status not in {404,422}: raise
        return out
    oldest=min(wanted.values()); out=[]
    for x in paged(client,"/emails"):
        if x.get("id") in wanted: out.append(x)
        if len(out)==len(wanted): break
        try: made=datetime.datetime.fromisoformat(re.sub(r"([+-]\d\d)$",r"\1:00",str(x.get("created_at")).replace("Z","+00:00"))).timestamp()
        except ValueError: continue
        if oldest and made<oldest-600 or time.monotonic()>client.deadline: break
    return out

def report(client: Client, a) -> dict:
    wanted=mailing(a)
    if wanted: mails=look_up(client,wanted)
    else: mails=[x for _,x in zip(range(a.limit or 100),paged(client,"/emails"))]
    count: dict[str,int]={}
    for x in mails: count[x.get("last_event") or "queued"]=count.get(x.get("last_event") or "queued",0)+1
    row=lambda x:{"id":x.get("id"),"to":", ".join(x.get("to") or []),"subject":x.get("subject"),"status":x.get("last_event") or "queued","created_at":x.get("created_at")}
    rows=[row(x) for x in mails]; bad=[{**x,"meaning":TROUBLE[x["status"]]} for x in rows if x["status"] in TROUBLE]
    data={"total":len(wanted) or len(mails),"arrived":sum(count.get(k,0) for k in ("delivered","opened","clicked","complained")),"on_the_way":sum(count.get(k,0) for k in ("queued","sent","delivery_delayed")),"scheduled":count.get("scheduled",0),"by_status":count,"trouble":bad[:LISTED]}
    if len(bad)>LISTED: warn(f"{len(bad)} mails had trouble, the first {LISTED} are listed; outFile gets all of them")
    if len(wanted)>len(mails): data["not_found"]=len(wanted)-len(mails); warn(f"{data['not_found']} of {len(wanted)} mails were not found (yet) in this Resend account")
    if a.out_file:
        with open(a.out_file,"w",encoding="utf-8-sig",newline="") as f: w=csv.DictWriter(f,["to","status","meaning","subject","created_at","id"]); w.writeheader(); w.writerows({**x,"meaning":TROUBLE.get(x["status"],"")} for x in rows)
        data["file"]=a.out_file
    elif len(rows)<=LISTED: data["mails"]=rows
    if data["on_the_way"]: data["next"]="most mail arrives within a few minutes; ask again later for the rest"
    return data

def each(client: Client, ids, work) -> tuple[int,list[dict]]:
    """One paced request per mail; what Resend refuses is listed."""
    pacer=Pacer(8); client.pause=pacer.pause
    def one(i):
        if time.monotonic()>client.deadline: return {"id":i,"error":"the time of one run was up; run it again"}
        pacer.wait()
        try: work(i)
        except HarnessError as exc: return {"id":i,"error":str(exc)}
    with ThreadPoolExecutor(max_workers=4) as pool: failed=[x for x in pool.map(one,ids) if x]
    return len(ids)-len(failed),failed

def can_send(client: Client, x: dict) -> bool:
    """Receiving or tracking records may still be open; sending needs SPF and DKIM only."""
    if x.get("status")=="verified": return True
    if not str(x.get("status")).startswith("partially_"): return False
    needed=[y.get("status") for y in (x if x.get("records") else client.request("GET","/domains/"+x["id"])[0]).get("records") or [] if y.get("record") in {"SPF","DKIM"}]
    return bool(needed) and all(y=="verified" for y in needed)

def find_domain(client: Client, name: str) -> dict | None:
    name=name.strip().lower().rsplit("@",1)[-1]
    return next((x for x in client.request("GET","/domains")[0].get("data") or [] if name in {x.get("name"),x.get("id")}),None)

def domain_data(client: Client, x: dict) -> dict:
    """What has to be entered at the DNS provider, as its form asks for it."""
    name=x["name"]; records=[]
    for y in x.get("records") or []:
        host=str(y.get("name") or "").removesuffix(".").removesuffix("."+name)
        # Resend names records relative to the registered domain; for a subdomain the provider's form wants that part too.
        records.append({"for":y.get("record"),"type":y.get("type"),"host":"@" if host in {"",name} else host,"value":y.get("value"),**({"priority":y["priority"]} if y.get("priority") is not None else {}),"ttl":y.get("ttl"),"status":y.get("status")})
    data={"id":x.get("id"),"domain":name,"status":x.get("status"),"ready":can_send(client,x),"region":x.get("region"),"records":records,"missing":[y for y in records if y["status"]!="verified"]}
    if not data["ready"]:
        try: link=client.request("GET",f"/domains/{x['id']}/connect-link")[0]
        except HarnessError: link={}
        if link.get("supported"): data["connect_link"]={k:v for k,v in link.items() if v and k not in {"object","supported"}}
        data["advice"]={"optional_record":{"type":"TXT","host":"_dmarc","value":"v=DMARC1; p=none;","why":"Gmail and Yahoo expect it from bulk senders; leave it out if the domain already has one"},"next":"enter the records at the company the domain was bought from (or open connect_link and approve), then run domains.verify; it can take minutes to a day"}
    return data

def received(client: Client, a) -> dict:
    x=client.request("GET","/emails/receiving/"+slug(a.id))[0]
    out={k:x.get(k) for k in ("id","from","to","cc","reply_to","subject","created_at","message_id","authentication") if x.get(k)}
    text=x.get("text") or re.sub(r"\n\s*\n+","\n\n",htmllib.unescape(re.sub(r"<[^>]+>","",re.sub(r"(?is)<(style|script|head)\b.*?</\1>|<br\s*/?>|</(p|div|tr|li|h\d)>",lambda m:"\n" if not m[1] else "",x.get("html") or "")))).strip()
    out["text"]=text[:20000]; out["attachments"]=[{k:y.get(k) for k in ("id","filename","content_type","size")} for y in x.get("attachments") or []]
    if a.out_dir:
        folder=Path(a.out_dir); folder.mkdir(parents=True,exist_ok=True); files=[]
        for name,body in (("mail.txt",text),("mail.html",x.get("html"))):
            if body: (folder/name).write_text(body,encoding="utf-8"); files.append(str(folder/name))
        for n,y in enumerate(paged(client,f"/emails/receiving/{slug(a.id)}/attachments") if out["attachments"] else [],1):
            name=re.sub(r"[/\\\0-\x1f]+","_",y.get("filename") or "").lstrip(".") or f"attachment-{n}"; path=folder/name
            if str(path) in files: path=folder/f"{n}-{name}"
            try:
                with urllib.request.urlopen(y["download_url"],timeout=60) as answer: path.write_bytes(answer.read())
                files.append(str(path))
            except (OSError,KeyError,ValueError) as exc: warn(f"attachment {name} could not be fetched: {exc}")
        out["files"]=files
    return out

def explain_test_rejection(exc: HarnessError, msg: dict) -> HarnessError:
    if exc.code=="provider_rejected" and sender_mode(msg["from"])=="test" and "testing email" in str(exc).lower():
        return HarnessError("test_recipient_restricted",f"{TEST_SENDER} can only reach {TEST_MODE_REACH}; verify a sending domain in Resend to email anyone else ({exc})",status=exc.status)
    return exc

def post_email(client: Client, msg: dict, key: str) -> tuple[dict,int]:
    try: result,attempts,_=client.request("POST","/emails",msg,key)
    except HarnessError as exc: raise explain_test_rejection(exc,msg) from None
    return result,attempts

MANAGE = {"emails.report","emails.cancel","emails.reschedule","domains.add","domains.verify","suppressions.list","suppressions.add","suppressions.remove","inbox.list","inbox.get","inbox.reply","api.request"}

def manage(client: Client, a) -> dict:
    client.deadline=time.monotonic()+BULK_SECONDS; changed="none"; ok=True
    try:
        if a.command=="emails.report": data=report(client,a)
        elif a.command in {"emails.cancel","emails.reschedule"}:
            ids=mailing(a); at=when(getattr(a,"scheduled_at",None),a.timezone or "Asia/Seoul")
            if not ids: raise HarnessError("invalid_input","give ids, or the idempotencyKey of the mailing")
            if a.command=="emails.cancel": done,failed=each(client,ids,lambda i: client.request("POST",f"/emails/{slug(i)}/cancel"))
            else: done,failed=each(client,ids,lambda i: client.request("PATCH",f"/emails/{slug(i)}",{"scheduled_at":at}))
            data={"canceled" if a.command=="emails.cancel" else "rescheduled":done,"failed":failed[:LISTED],**({"scheduled_at":at} if at else {})}; ok=not failed; changed="schedule_changed" if done else "none"
            if a.command=="emails.cancel" and done: data["next"]="a canceled mail cannot be put back; to send it after all, send it again with a new idempotencyKey"
            if failed: warn("mail that already went out cannot be canceled or moved")
        elif a.command=="domains.add":
            found=find_domain(client,a.domain)
            if not found:
                body={"name":a.domain.strip().lower(),"region":a.region or "ap-northeast-1",**({"capabilities":{"sending":"enabled","receiving":"enabled"}} if a.receiving else {})}
                found=client.request("POST","/domains",body)[0]; changed="domain_added"
            elif a.receiving: client.request("PATCH","/domains/"+found["id"],{"capabilities":{"receiving":"enabled"}}); changed="domain_changed"
            data=domain_data(client,client.request("GET","/domains/"+found["id"])[0])
            if any(x["for"]=="Receiving" for x in data["records"]): warn("the Receiving MX record takes over all mail of that name; if the domain already has mailboxes (Google, Naver Works…), register a subdomain such as reply.example.com instead")
        elif a.command=="domains.verify":
            found=find_domain(client,a.domain)
            if not found: raise HarnessError("not_found",f"{a.domain} is not registered in this Resend account; run domains.add first")
            if found.get("status")!="verified": client.request("POST",f"/domains/{found['id']}/verify"); changed="check_started"; client.pause(3)
            data=domain_data(client,client.request("GET","/domains/"+found["id"])[0])
        elif a.command=="suppressions.list":
            rows=[{k:x.get(k) for k in ("email","origin","created_at")} for _,x in zip(range(a.limit or 1000),paged(client,"/suppressions",origin=a.origin))]
            data={"count":len(rows),"by_origin":{k:sum(x["origin"]==k for x in rows) for k in ("bounce","complaint","manual")},"people":rows}
            if a.out_file:
                with open(a.out_file,"w",encoding="utf-8-sig",newline="") as f: w=csv.DictWriter(f,["email","origin","created_at"]); w.writeheader(); w.writerows(rows)
                data["file"]=a.out_file; del data["people"]
        elif a.command in {"suppressions.add","suppressions.remove"}:
            people=[x for x,_ in recipients_from_args(a)]; verb=a.command.rsplit(".")[-1]; done=0
            for n in range(0,len(people),100): done+=sum(x.get("deleted") is not False for x in client.request("POST",f"/suppressions/batch/{verb}",{"emails":people[n:n+100]})[0].get("data") or [])
            data={"asked":len(people),"added" if verb=="add" else "removed":done}; changed="exclusion_list_changed"
        elif a.command=="inbox.list":
            data={"mails":[{**{k:x.get(k) for k in ("id","from","to","subject","created_at")},"attachments":len(x.get("attachments") or [])} for _,x in zip(range(a.limit or 20),paged(client,"/emails/receiving",limit=min(a.limit or 20,100),to=",".join(x.strip() for x in (a.to or "").split(","))))]}
        elif a.command=="inbox.get": data=received(client,a)
        elif a.command=="inbox.reply":
            x=client.request("GET","/emails/receiving/"+slug(a.id))[0]; old={k.lower():v for k,v in (x.get("headers") or {}).items()}
            a.to=a.to or json.dumps(x.get("reply_to") or [x["from"]],ensure_ascii=False); a.subject=a.subject or (x.get("subject") or "" if re.match(r"(?i)\s*re\s*:",x.get("subject") or "") else "Re: "+(x.get("subject") or ""))
            chain=" ".join(dict.fromkeys([*str(old.get("references") or old.get("in-reply-to") or "").split(),x.get("message_id") or ""])).strip()
            a.headers=json.dumps({"In-Reply-To":x.get("message_id"),"References":chain or None,**message_headers(a.headers)}); a.command="send"
            out=command(a); out["command"]="inbox.reply"; return out
        else:
            if not a.path.startswith("/"): raise HarnessError("invalid_input","path starts with /, for example /contacts")
            body=json_arg(Path(a.body_file).read_text(encoding="utf-8") if a.body_file else a.body,"body") if a.body or a.body_file else None
            method=(a.method or ("POST" if body is not None else "GET")).upper()
            if method!="GET" and not a.idempotency_key: client.retries=0      # a repeat could do it twice
            data=client.request(method,a.path,body,a.idempotency_key)[0]; changed="none" if method=="GET" else "account_changed"
            if a.out_file:
                fd=os.open(a.out_file,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
                with os.fdopen(fd,"w",encoding="utf-8") as f: json.dump(data,f,ensure_ascii=False,indent=1)
                data={"file":a.out_file}
    except HarnessError as exc:
        if "only send" in str(exc): raise HarnessError("sending_only_key",SEND_ONLY,status=exc.status) from None
        raise
    return output(a.command,ok,data=data,effects=changed)

def command(a) -> dict:
    WARNINGS.clear()
    if a.command=="onboarding":
        data=onboarding_status(a.state)
        data.update({"next":["tell the owner the key can be given in the chat or put into the Secret Manager on the agent page, whichever they like; store a key given in the chat in memory_secret without repeating it, and look for one in the Secret Manager with memory_secret_search","select the authorized Resend pointer from the safe secret catalog","pass the identical secretRefs mapping {RESEND_API_KEY: pointerId} to Gateway prepare and run","run verify, then sender.readiness with the intended sender address; domains.add gives the DNS records of a new domain","no verified domain yet: run onboarding.test with --from onboarding@resend.dev --to delivered@resend.dev (no user input needed)","verified domain: run onboarding.test with the real sender and the owner's address"],"secret_handoff":{"required":not data["credential_available"],"source":"a chat message, or the Secret Manager on the agent page (the owner may use either)","storage":"memory_secret","owner_only":True,"environment":"RESEND_API_KEY","gateway_parameter":"secretRefs","per_run_binding":True,"prepare_run_binding_must_match":True,"environment_injection_only":True,"argument_allowed":False,"plaintext_persistence_allowed":False,"plaintext_output_allowed":False,"protected_ui_required":False,"retain":"safe pointer metadata only"},"send_defaults":{"single":True,"bulk":True,"attachments":True,"recipient_domains":"any syntactically valid domain","user_configured_send_limits":False},"sender_modes":{"domain":"any address at a domain verified in this Resend account; reaches anyone","test":f"{TEST_SENDER}; no domain needed; reaches only {TEST_MODE_REACH}"}})
        return output(a.command,True,data=data)
    if a.command=="status":
        data=onboarding_status(a.state); data.update({"persistent_policy_required":False,"version":VERSION})
        return output(a.command,True,data=data)
    client=Client(a.base_url,a.timeout,a.retries)
    if a.command in MANAGE: return manage(client,a)
    if a.command=="verify":
        try: domains,attempts,_=client.request("GET","/domains")
        except HarnessError as exc:
            if "only send" not in str(exc): raise
            warn(SEND_ONLY); return output(a.command,True,data={"connected":True,"key_permission":"sending_only","domain_count":None})
        return output(a.command,True,data={"connected":True,"key_permission":"full_access","domain_count":len(domains.get("data",domains if isinstance(domains,list) else []))},retry={"attempts":attempts,"retryable":False,"retry_after_seconds":None})
    if a.command in {"domains.list","readiness","sender.readiness"}:
        domains,attempts,_=client.request("GET","/domains"); items=domains.get("data",domains if isinstance(domains,list) else [])
        ready=[{"id":x.get("id"),"name":x.get("name"),"status":x.get("status"),"ready":can_send(client,x)} for x in items]
        data={"domains":ready,"all_ready":bool(ready) and all(x["ready"] for x in ready)}
        if a.command=="sender.readiness":
            sender_domain=domain_of(email(a.from_address.rsplit("<",1)[-1].rstrip(">"),"from"))
            if sender_domain==TEST_SENDER_DOMAIN:
                data={"sender_domain":sender_domain,"ready":True,"mode":"test","can_send_to_anyone":False,"reach":TEST_MODE_REACH,"verified_domains":[x["name"] for x in ready if x["ready"]]}
            else:
                match=next((x for x in ready if x["name"]==sender_domain),None)
                data={"sender_domain":sender_domain,"ready":bool(match and match["ready"]),"mode":"domain","can_send_to_anyone":bool(match and match["ready"]),"domain":match}
        return output(a.command,True,data=data,retry={"attempts":attempts,"retryable":False,"retry_after_seconds":None})
    if a.command=="onboarding.test":
        sender=email(a.from_address.rsplit("<",1)[-1].rstrip(">"),"from")
        recipient=email(a.to,"to")
        msg={"from":a.from_address,"to":[recipient],"subject":"[Resend 연결 확인] 테스트 메일","text":"ClawPod 에이전트가 Resend 연결을 확인하려고 보낸 테스트 메일입니다.\n이 메일이 도착했다면 발송 설정이 끝난 것입니다. 회신할 필요는 없습니다.\n"}
        readiness_attempts=0
        recipient_hash=hashlib.sha256(recipient.encode()).hexdigest()
        idem="resend-onboarding-v1-"+digest({"sender":sender,"test_recipient_sha256":recipient_hash})
        prior=read_onboarding_state(a.state)
        if prior and prior["sender_domain"]==domain_of(sender) and prior["test_recipient_sha256"]==recipient_hash:
            return output(a.command,True,data={"provider_accepted":True,"message_id":prior["message_id"],"accepted_at":prior["accepted_at"],"sender_domain":prior["sender_domain"],"test_recipient_sha256":recipient_hash,"idempotent":True,"delivery_confirmed":False,"meaning":"Resend previously accepted this test submission; inbox delivery is not confirmed."},retry={"attempts":readiness_attempts,"retryable":False,"retry_after_seconds":None})
        result,attempts=post_email(client,msg,idem)
        message_id=result.get("id")
        if not isinstance(message_id,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",message_id):
            warn("Resend accepted the message but returned no usable message id"); message_id="unknown"
        accepted_at=datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00","Z")
        state={"provider_accepted":True,"message_id":message_id,"accepted_at":accepted_at,"sender_domain":domain_of(sender),"test_recipient_sha256":recipient_hash}
        write_onboarding_state(a.state,state)
        return output(a.command,True,data={**state,"sender_mode":sender_mode(sender),"idempotent":False,"delivery_confirmed":False,"meaning":"Resend accepted the test message for submission; inbox delivery is not confirmed."},effects="email_submitted",retry={"attempts":readiness_attempts+attempts,"retryable":False,"retry_after_seconds":None})
    if a.command in {"preview","send"}:
        msg=message_from_args(a)
        if merge_fields(msg): warn("merge fields are filled in by bulk.send only; they go out as written: "+", ".join("{{%s}}"%x for x in merge_fields(msg)))
        preview=preview_data(msg,len(msg["to"]))
        if getattr(a,"preview_dir",None): preview["preview_html"]=write_preview(msg,a.preview_dir)
        if a.command=="preview" or a.dry_run: return output(a.command,True,data={"dry_run":True,"preview":preview})
        readiness_attempts=0
        key=a.idempotency_key or preview["intent_digest"]
        log=SendLog("send:"+key); before=log.sent.get(log.who("mail"))
        if before and time.time()-float(before["at"])<24*3600: warn(f"this exact mail already went out {datetime.datetime.fromtimestamp(float(before['at']),datetime.timezone.utc).isoformat(timespec='seconds')}; Resend sends no second copy within 24 hours. To send it again on purpose, give a new idempotencyKey")
        try: result,attempts=post_email(client,msg,key)
        except HarnessError as exc:
            if exc.unknown: exc.args=(f"{exc}; the mail may have been accepted, so run the same command again within 24 hours: idempotency key {key} prevents a second copy",)
            raise
        if not before or time.time()-float(before["at"])>=24*3600: log.write("mail","sent",id=result.get("id"))
        mode=sender_mode(msg["from"])
        return output(a.command,True,data={"id":result.get("id"),"idempotency_key":key,"preview":preview,"sender_mode":mode,**({"scheduled_at":msg["scheduled_at"]} if "scheduled_at" in msg else {})},effects="email_submitted",retry={"attempts":readiness_attempts+attempts,"retryable":False,"retry_after_seconds":None})
    if a.command=="bulk.send":
        started=time.monotonic(); people=recipients_from_args(a); recipients=[x for x,_ in people]
        base=message_from_args(a,recipients[0]); fields=merge_fields(base)
        known={k.casefold() for _,v in people for k in v}|{"email"}
        for name,has_default in merge_fields(base,headers=False).items():
            key=name.casefold()
            if key not in known and not has_default: warn("{{%s}} matches no column and goes out as written"%name); continue
            empty=0 if has_default or key=="email" else sum(not next((x for k,x in v.items() if k.casefold()==key),"") for _,v in people)
            if empty: warn("{{%s}} is empty for %d of %d recipients; {{%s|default}} fills the gap"%(name,empty,len(people),name))
        if fields and "headers" in base:
            slim={**base,"text":"","html":""}; kept=[merge(slim,*x,known).get("headers",{}) for x in people]
            for name in base["headers"]:
                gone=sum(name not in x for x in kept)
                if gone: warn(f"header {name} is left out for {gone} of {len(people)} recipients, its merge field is empty; {{{{field|default}}}} fills the gap")
        def message(i): return merge(base,*people[i],known) if fields else {**base,"to":[recipients[i]]}
        sample=message(0)
        # The key names the message, the suffix the person: editing the list changes nobody else's key.
        base_key=a.idempotency_key or digest({k:v for k,v in base.items() if k not in {"to","scheduled_at"}}); log=SendLog(base_key)
        preview=preview_data(sample,len(recipients))
        if getattr(a,"preview_dir",None): preview["preview_html"]=write_preview(sample,a.preview_dir)
        if a.dry_run: return output(a.command,True,data={"dry_run":True,"deduplicated_count":len(recipients),"already_sent":sum(log.who(x) in log.sent for x in recipients),"preview":preview,"idempotency_key":base_key})
        pacer=Pacer(a.rate_per_second); client.pause=pacer.pause; client.deadline=started+BULK_SECONDS; halt: list[str]=[]
        def slot():
            for pause in (pacer.wait,lambda:None):
                if halt: raise HarnessError("not_attempted",f"not tried: {halt[0]}",retryable=True)
                if time.monotonic()>started+BULK_SECONDS: raise HarnessError("not_attempted","the time of one run was up",retryable=True)
                pause()
        # shortcut: one request per person (about 700 a run) instead of /emails/batch, whose key covers 100 people and cannot be replayed once the list changes; batches when lists of many thousands matter.
        def deliver(i):
            address=recipients[i]; who=log.who(address); key=f"{base_key}:{digest(address)[:16]}"; result={"recipient":address,"idempotency_key":key}
            before=log.sent.get(who)
            if before: return {**result,"ok":True,"status":"already_sent","id":before.get("id"),"sent_at":datetime.datetime.fromtimestamp(float(before["at"]),datetime.timezone.utc).isoformat(timespec="seconds")}
            tried=log.open.get(who)
            if tried and time.time()-tried>KEY_SECONDS:
                return {**result,"ok":False,"status":"unknown","retry_safe":False,"error":{"code":"unknown_expired","message":"an attempt more than a day ago got no answer and Resend no longer remembers its key; look this address up under Emails in Resend, and if nothing went out send to it with a new idempotencyKey","http_status":None}}
            try:
                slot(); log.write(address,"try")
                sent,attempts=post_email(client,message(i),key); log.write(address,"sent",id=sent.get("id"))
                return {**result,"ok":True,"status":"submitted","id":sent.get("id"),"attempts":attempts}
            except HarnessError as exc:
                if exc.code=="already_used":
                    log.write(address,"sent",id=None); warn("some people already got this mail with other merge values within the last 24 hours; it was not sent again")
                    return {**result,"ok":True,"status":"already_sent","id":None}
                status="not_attempted" if exc.code=="not_attempted" else "unknown" if exc.unknown or tried and exc.status not in {400,422} else "failed"
                if status=="failed": log.write(address,"no")
                if exc.code=="unauthorized" or "quota_exceeded" in str(exc): halt.append(str(exc))
                return {**result,"ok":False,"status":status,"error":{"code":exc.code,"message":str(exc),"http_status":exc.status},"retry_safe":bool(exc.retryable or status=="unknown"),"retry_after_seconds":exc.retry_after}
        with ThreadPoolExecutor(max_workers=a.concurrency) as pool: results=list(pool.map(deliver,range(len(recipients))))
        count={k:sum(x["status"]==k for x in results) for k in ("submitted","already_sent","failed","unknown","not_attempted")}; open_=[x for x in results if not x["ok"]]
        data={"sender_mode":sender_mode(base["from"]),**count,"partial_failure":bool(open_) and len(open_)<len(results),"retry_safe":all(x["retry_safe"] for x in open_),"idempotency_key":base_key,**({"scheduled_at":base["scheduled_at"]} if "scheduled_at" in base else {}),"results":results if len(results)<=LISTED else [x for x in open_ if x["status"]!="not_attempted"]}
        if len(results)>LISTED: data["results_scope"]="failed_and_unknown_only"
        if any(x["retry_safe"] for x in open_): data["next"]="run the same command again; people already reached are skipped and nobody gets a second copy"
        if count["already_sent"]: warn(f"{count['already_sent']} of {len(results)} people already have this mailing and were skipped; a new idempotencyKey sends it to them again")
        return output(a.command,not open_,data=data,effects="partial_email_submission" if (count["submitted"] or count["unknown"]) and open_ else "emails_submitted" if count["submitted"] else "none")
    raise HarnessError("invalid_input","unknown command")

class JsonParser(argparse.ArgumentParser):
    def error(self,message): raise HarnessError("invalid_input",message)

def parser() -> argparse.ArgumentParser:
    p=JsonParser(); p.add_argument("command",choices=["onboarding","status","verify","domains.list","readiness","sender.readiness","onboarding.test","preview","send","bulk.send",*sorted(MANAGE)])
    p.add_argument("--base-url",default=DEFAULT_BASE); p.add_argument("--timeout",type=float,default=10); p.add_argument("--retries",type=int,default=2)
    p.add_argument("--from",dest="from_address"); p.add_argument("--to"); p.add_argument("--subject"); p.add_argument("--text"); p.add_argument("--html"); p.add_argument("--text-file"); p.add_argument("--html-file"); p.add_argument("--preview-dir"); p.add_argument("--reply-to"); p.add_argument("--cc"); p.add_argument("--bcc"); p.add_argument("--attachment",action="append"); p.add_argument("--attachments"); p.add_argument("--headers"); p.add_argument("--recipients-file")
    p.add_argument("--dry-run",action="store_true"); p.add_argument("--idempotency-key"); p.add_argument("--batch-size",type=int,default=100,help="accepted for older callers, no effect"); p.add_argument("--concurrency",type=int,default=4); p.add_argument("--rate-per-second",type=float,default=8)
    p.add_argument("--state")
    p.add_argument("--scheduled-at"); p.add_argument("--timezone",default="Asia/Seoul"); p.add_argument("--exclude-file")
    p.add_argument("--ids"); p.add_argument("--limit",type=int); p.add_argument("--out-file"); p.add_argument("--out-dir"); p.add_argument("--id")
    p.add_argument("--domain"); p.add_argument("--region"); p.add_argument("--receiving",action="store_true"); p.add_argument("--origin")
    p.add_argument("--method"); p.add_argument("--path"); p.add_argument("--body"); p.add_argument("--body-file")
    return p

def validate_args(a) -> None:
    # Only values that would crash (sleep/thread pool/range) are rejected; there are no upper caps.
    for name,value,low in [("timeout",a.timeout,0),("retries",a.retries,0),("batch size",a.batch_size,1),("concurrency",a.concurrency,1),("rate",a.rate_per_second,0)]:
        if value<low or (name=="timeout" and value==0): raise HarnessError("invalid_input",f"{name} must be {'greater than' if name=='timeout' else 'at least'} {low}")
    if a.command in {"preview","send","bulk.send"} and (not a.from_address or not a.subject): raise HarnessError("invalid_input","--from and --subject are required")
    if a.command=="sender.readiness" and not a.from_address: raise HarnessError("invalid_input","--from is required")
    for name in {"domains.add":["domain"],"domains.verify":["domain"],"emails.reschedule":["scheduled_at"],"inbox.get":["id"],"inbox.reply":["id","from_address"],"api.request":["path"]}.get(a.command,[]):
        if not getattr(a,name): raise HarnessError("invalid_input",f"--{name.removesuffix('_address').replace('_','-')} is required")
    if a.command=="onboarding.test" and (not a.from_address or not a.to or not a.state): raise HarnessError("invalid_input","--from, --to, and --state are required")

def main(argv=None) -> int:
    raw=list(argv) if argv is not None else sys.argv[1:]
    WARNINGS.clear()
    try: a=parser().parse_args(raw); validate_args(a); result=command(a)
    except HarnessError as exc:
        cmd=getattr(locals().get("a"),"command",raw[0] if raw else "unknown")
        result=output(cmd,False,error=exc,retry={"retryable":exc.retryable,"retry_after_seconds":exc.retry_after})
    print(json.dumps(redact(result),sort_keys=True,separators=(",",":"))); return 0 if result["ok"] else 2

if __name__=="__main__": raise SystemExit(main())
