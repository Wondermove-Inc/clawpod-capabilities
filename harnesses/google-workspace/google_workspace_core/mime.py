from __future__ import annotations
import base64, hashlib, html as htmllib, json, mimetypes, re
from email.message import EmailMessage
from email.policy import SMTP
from pathlib import Path
from .security import safe_path

def _set_deterministic_boundaries(msg:EmailMessage, seed:bytes)->None:
    """Assign stable, distinct multipart boundaries without exposing message data."""
    for index,part in enumerate(p for p in msg.walk() if p.is_multipart()):
        counter=0
        while True:
            material=seed+b"\0"+str(index).encode()+b"\0"+str(counter).encode()
            boundary="=_clawpod_"+hashlib.sha256(material).hexdigest()[:48]  # RFC 2046: at most 70 characters
            # Avoid the already encoded leaf content even though a SHA-256 collision
            # with user data is vanishingly unlikely.
            if all(boundary not in str(leaf.get_payload()) for leaf in part.walk() if not leaf.is_multipart()):
                part.set_boundary(boundary);break
            counter+=1

def _anchor(m:re.Match)->str:
    url=htmllib.unescape((m.group(1) or m.group(2) or m.group(3) or "").strip()); label=re.sub(r"<[^>]+>","",m.group(4)).strip()
    if url.lower().startswith("mailto:"): url=url[7:]
    # In-page anchors mean nothing in a plain-text part; keep only the label.
    if not url or url.startswith("#") or not label or htmllib.unescape(label)==url: return label
    return f"{label} ({url})"

def html_to_text(html:str)->str:
    """Plain-text alternative for clients that do not render HTML: block breaks kept, tags dropped."""
    s=re.sub(r"(?s)<!--.*?-->","",html)  # comments (incl. <!--[if mso]> blocks) may contain ">" and text
    s=re.sub(r"(?is)<(script|style|head)\b.*?</\1>","",s)
    s=re.sub(r"""(?is)<a\b[^>]*?\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))[^>]*>(.*?)</a>""",_anchor,s)
    s=re.sub(r"(?i)<br\s*/?>","\n",s)
    s=re.sub(r"(?i)<li\b[^>]*>","\n- ",s)
    s=re.sub(r"(?i)</(p|div|h[1-6]|tr|table|ul|ol|blockquote)>","\n",s)
    s=re.sub(r"(?i)</t[dh]>"," ",s)
    s=htmllib.unescape(re.sub(r"<[^>]+>","",s))
    lines=[" ".join(line.split()) for line in s.splitlines()]
    return re.sub(r"\n{3,}","\n\n","\n".join(lines)).strip()+"\n"

def compose_message(compose:dict, transfer_root:str|None=None)->tuple[str,list]:
    msg=EmailMessage(policy=SMTP)
    for field in ("from","subject"):
        val=compose.get(field)
        if val is not None:
            if "\r" in val or "\n" in val: raise ValueError("header injection")
            msg[field.title()]=val
    for field in ("to","cc","bcc","replyTo"):
        vals=compose.get(field,[])
        if any("\r" in x or "\n" in x for x in vals): raise ValueError("header injection")
        if vals: msg["Reply-To" if field=="replyTo" else field.title()]=", ".join(vals)
    headers=compose.get("headers",{})
    for k,v in headers.items():
        if not k or any(c in k for c in "\r\n:") or any(c in str(v) for c in "\r\n"): raise ValueError("invalid header")
        msg[k]=str(v)
    html=compose.get("html"); text=compose.get("text") or (html_to_text(html) if html else "")
    msg.set_content(text)
    if html is not None: msg.add_alternative(html,subtype="html")
    attachments=[]
    attachment_digests=[]
    for att in compose.get("attachments",[]):
        if not transfer_root: raise ValueError("transferRoot is required for attachments")
        p=safe_path(transfer_root,att["path"]); data=p.read_bytes(); mime=att.get("mimeType") or mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        if "/" not in mime or any(c in mime for c in "\r\n"): raise ValueError("invalid attachment MIME type")
        main,sub=mime.split("/",1); filename=att.get("filename",p.name)
        if any(c in filename for c in "\r\n"): raise ValueError("invalid attachment filename")
        msg.add_attachment(data,maintype=main,subtype=sub,filename=filename)
        content_digest=hashlib.sha256(data).hexdigest();attachment_digests.append(content_digest)
        attachments.append({"filename":filename,"size":len(data),"sha256":content_digest,"mimeType":mime})
    seed=hashlib.sha256(json.dumps({"compose":compose,"attachmentSha256":attachment_digests},sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).digest()
    _set_deterministic_boundaries(msg,seed)
    raw=base64.urlsafe_b64encode(msg.as_bytes()).rstrip(b"=").decode("ascii")
    return raw,attachments
