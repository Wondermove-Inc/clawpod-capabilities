"""A small Resend with memory, written from its public OpenAPI file (1.5.1): python3 fake_resend.py 8787. bounced@, complained@, suppressed@ and delayed@ behave as named."""
import datetime, json, re, sys, threading, urllib.parse, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

EVENTS={"bounced":"bounced","complained":"complained","suppressed":"suppressed","delayed":"delivery_delayed","slow":"sent"}

class Fake:
    def __init__(self, key_kind="full"):
        self.mails=[]; self.keys={}; self.domains=[]; self.suppressed={}; self.received=[]; self.calls=[]; self.kind=key_kind; self.lock=threading.Lock(); self.contacts=[]
    def error(self, status, name, message): return status,{"statusCode":status,"name":name,"message":message}
    def page(self, items, q):
        n=int(q.get("limit",20))
        if not 1<=n<=100: return self.error(422,"validation_error","limit must be between 1 and 100")
        ids=[x["id"] for x in items]; start=ids.index(q["after"])+1 if q.get("after") in ids else 0
        return 200,{"object":"list","has_more":len(items)>start+n,"data":items[start:start+n]}
    def handle(self, method, path, q, body, idem):
        with self.lock:
            self.calls.append((method,path,body)); parts=path.strip("/").split("/"); find=lambda items,i: next((x for x in items if x["id"]==i),None)
            missing=self.error(404,"not_found","Not found")
            if self.kind=="sending" and (method,path)!=("POST","/emails"): return self.error(401,"restricted_api_key","This API key is restricted to only send emails")
            if path=="/emails" and method=="POST":
                known=[x["name"] for x in self.domains if x["status"]=="verified"]+["resend.dev"]; sender=body["from"].rsplit("@",1)[-1].rstrip(">")
                if sender not in known: return self.error(403,"validation_error",f"The {sender} domain is not verified. Please, add and verify your domain on https://resend.com/domains")
                if not (body.get("html") or body.get("text")): return self.error(422,"validation_error","Missing html or text field")
                if idem in self.keys:
                    old,sent=self.keys[idem]
                    return (200,{"id":sent}) if old==body else self.error(409,"invalid_idempotent_request","Same idempotency key used with a different request payload.")
                x={"object":"email","id":str(uuid.uuid4()),"message_id":f"<{uuid.uuid4()}@resend.dev>","cc":None,"bcc":None,"reply_to":None,"created_at":f"{datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M:%S.%f}+00",**{k:body.get(k) for k in ("to","from","subject","html","text","scheduled_at")}}
                who=re.split("[@+]",body["to"][0].rsplit("<",1)[-1])[0]; x["last_event"]="scheduled" if body.get("scheduled_at") else "suppressed" if body["to"][0] in self.suppressed else EVENTS.get(who,"delivered")
                self.mails.insert(0,x); self.keys[idem]=(body,x["id"]); return 200,{"id":x["id"]}
            if path=="/emails": return self.page([{k:v for k,v in x.items() if k not in {"html","text","object"}} for x in self.mails],q)
            if path=="/emails/receiving": return self.page(self.received,q)
            if parts[:2]==["emails","receiving"]:
                x=find(self.received,parts[2])
                return missing if not x else self.page(x["attachments"],q) if len(parts)>3 else (200,{"object":"email",**x})
            if parts[0]=="emails" and len(parts)>1:
                x=find(self.mails,parts[1])
                if not x: return missing
                if method=="GET": return 200,x
                if x["last_event"]!="scheduled": return self.error(422,"validation_error","Email is not scheduled")
                if parts[-1]=="cancel": x["last_event"]="canceled"
                else: x["scheduled_at"]=body["scheduled_at"]
                return 200,{"object":"email","id":x["id"]}
            if path=="/domains" and method=="POST":
                name=body["name"]; sub=".".join(name.split(".")[:-2]); tail="."+sub if sub else ""
                x={"object":"domain","id":str(uuid.uuid4()),"name":name,"status":"not_started","region":body.get("region","us-east-1"),"created_at":"2026-12-29 05:00:00+00","records":[
                    {"record":"DKIM","name":"resend._domainkey"+tail,"type":"TXT","ttl":"Auto","status":"not_started","value":"p=MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQ"},
                    {"record":"SPF","name":"send"+tail,"type":"MX","ttl":"Auto","status":"not_started","value":f"feedback-smtp.{body.get('region','us-east-1')}.amazonses.com","priority":10},
                    {"record":"SPF","name":"send"+tail,"type":"TXT","ttl":"Auto","status":"not_started","value":"v=spf1 include:amazonses.com ~all"}]}
                if (body.get("capabilities") or {}).get("receiving")=="enabled": x["records"].append({"record":"Receiving","name":sub,"type":"MX","ttl":"Auto","status":"not_started","value":"inbound-smtp.ap-northeast-1.amazonaws.com","priority":10})
                self.domains.append(x); return 201,x
            if path=="/domains": return 200,{"object":"list","has_more":False,"data":[{k:v for k,v in x.items() if k!="records"} for x in self.domains]}
            if parts[0]=="domains":
                x=find(self.domains,parts[1])
                if not x: return missing
                if parts[-1]=="connect-link": return 200,{"object":"connect_link","supported":True,"dns_provider":"Cloudflare","links":[{"url":"https://dash.cloudflare.com/domainconnect"}]} if x["name"].startswith("cf") else {"object":"connect_link","supported":False}
                if parts[-1]=="verify":                       # the first check finds DKIM only, the second everything
                    ready=x["status"]=="pending"; x["status"]="verified" if ready else "pending"
                    for r in x["records"]: r["status"]="verified" if ready or r["record"]=="DKIM" else "pending"
                return 200,x
            if path=="/suppressions": return self.page([x for x in self.suppressed.values() if q.get("origin") in (None,x["origin"])],q)
            if parts[0]=="suppressions":
                done=[]
                for e in body["emails"]:
                    if parts[-1]=="add": self.suppressed[e]={"id":str(uuid.uuid4()),"email":e,"origin":"manual","source_id":None,"created_at":"2026-12-29"}; done.append(self.suppressed[e])
                    elif e in self.suppressed: done.append(self.suppressed.pop(e))
                return 200,{"data":[{"object":"suppression","id":x["id"]} for x in done]}
            if path=="/contacts" and method=="POST": self.contacts.append({"id":str(uuid.uuid4()),**body}); return 201,{"object":"contact","id":self.contacts[-1]["id"]}
            if path=="/contacts": return self.page(self.contacts,q)
            if path=="/webhooks": return 201,{"object":"webhook","id":"w1","signing_secret":"whsec_FIXTURE"}
            return missing

def serve(fake, port=0):
    class Handler(BaseHTTPRequestHandler):
        def answer(self):
            url=urllib.parse.urlsplit(self.path); raw=self.rfile.read(int(self.headers.get("Content-Length") or 0))
            if url.path.startswith("/file/"): status,out=200,b"%PDF-1.4 fixture"
            else: status,out=fake.handle(self.command,url.path,dict(urllib.parse.parse_qsl(url.query)),json.loads(raw) if raw else None,self.headers.get("Idempotency-Key")); out=json.dumps(out,ensure_ascii=False).encode()
            self.send_response(status); self.send_header("Content-Length",str(len(out))); self.end_headers(); self.wfile.write(out)
        do_GET=do_POST=do_PATCH=do_DELETE=answer
        def log_message(self,*a): pass
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler); threading.Thread(target=server.serve_forever,daemon=True).start(); return server

if __name__=="__main__": serve(Fake(),int(sys.argv[1])); threading.Event().wait()
