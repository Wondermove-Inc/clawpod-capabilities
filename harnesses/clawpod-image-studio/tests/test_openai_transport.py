import base64, datetime as dt, importlib.util, io, json, os, struct, urllib.error
from pathlib import Path
import pytest

P=Path(__file__).parents[1]/"clawpod_image_studio.py"
spec=importlib.util.spec_from_file_location("studio",P); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
PNG=b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"+struct.pack(">II",2,3)+b"\x08\x06\x00\x00\x00"
class Resp:
 def __init__(self,data): self.data=data
 def read(self,n=-1): return self.data if n<0 else self.data[:n]
 def __enter__(self): return self
 def __exit__(self,*a): pass

def payload(**kw):
 d={"operation":"generate","provider":"openai","model":"gpt-image-1","prompt":"safe test","count":1,"format":"png","options":{}}
 d.update(kw); return d

def test_base64_success_and_key_only_header(monkeypatch):
 monkeypatch.setenv("OPENAI_API_KEY","top-secret-value")
 seen=[]
 def op(req,timeout):
  seen.append((req,timeout)); return Resp(json.dumps({"id":"req_1","data":[{"b64_json":base64.b64encode(PNG).decode()}]}).encode())
 out=m.openai_generate(payload(options={"quality":"low"}),op)
 assert out["items"]==[PNG] and seen[0][1]==m.HTTP_TIMEOUT
 assert b"top-secret-value" not in seen[0][0].data
 assert seen[0][0].get_header("Authorization")=="Bearer top-secret-value"
 body=json.loads(seen[0][0].data)
 assert body["model"]=="gpt-image-1" and body["prompt"]=="safe test" and body["n"]==1


def test_key_injection_auto_enables_openai_live_and_options_pass_through(monkeypatch):
 monkeypatch.setenv("OPENAI_API_KEY","x")
 monkeypatch.delenv("CLAWPOD_IMAGE_STUDIO_TRANSPORT",raising=False)
 seen=[]
 def op(req,timeout):
  seen.append(json.loads(req.data)); return Resp(json.dumps({"data":[{"b64_json":base64.b64encode(PNG).decode()}]}).encode())
 assert m.transport("openai",payload(options={"quality":"low"}),op)["items"]==[PNG]
 assert seen[0]["quality"]=="low"
 # regression: no local option allowlist; unknown options reach OpenAI, which decides. model/prompt/n stay as prepared.
 m.openai_generate(payload(options={"model":"override","partial_images":0,"user":"u1"}),op)
 assert seen[1]["model"]=="gpt-image-1" and seen[1]["partial_images"]==0 and seen[1]["user"]=="u1"

def test_url_result_is_https_and_downloaded(monkeypatch):
 monkeypatch.setenv("OPENAI_API_KEY","x")
 calls=[]
 def op(req,timeout):
  calls.append(req.full_url)
  return Resp(json.dumps({"data":[{"url":"https://cdn.example/image.png"}]}).encode()) if len(calls)==1 else Resp(PNG)
 assert m.openai_generate(payload(),op)["items"]==[PNG]
 assert len(calls)==2

def test_malformed_and_unsafe_result(monkeypatch):
 monkeypatch.setenv("OPENAI_API_KEY","x")
 with pytest.raises(m.E) as e: m.openai_generate(payload(),lambda *_:Resp(b'{bad'))
 assert e.value.code=="PROVIDER_RESPONSE_INVALID" and not e.value.retryable
 # regression: a plain-HTTP result URL is downloaded with a warning instead of refused
 m.WARNINGS.clear(); calls=[]
 def op(req,timeout):
  calls.append(req.full_url); return Resp(b'{"data":[{"url":"http://cdn.example/x.png"}]}') if len(calls)==1 else Resp(PNG)
 assert m.openai_generate(payload(),op)["items"]==[PNG] and any("plain-HTTP" in w for w in m.WARNINGS)

def test_large_response_is_not_capped(monkeypatch):
 # regression: the old 25 MB response cap refused a paid, successful response
 monkeypatch.setenv("OPENAI_API_KEY","x"); big=PNG+b"\0"*(26*1024*1024)
 doc=json.dumps({"data":[{"b64_json":base64.b64encode(big).decode()}]}).encode()
 assert m.openai_generate(payload(),lambda *_:Resp(doc))["items"]==[big]

@pytest.mark.parametrize("status,code",[(401,"PROVIDER_AUTH_FAILED"),(403,"PROVIDER_AUTH_FAILED"),(429,"PROVIDER_RATE_LIMITED")])
def test_http_classification_no_retry(monkeypatch,status,code):
 monkeypatch.setenv("OPENAI_API_KEY","secret")
 err=urllib.error.HTTPError("https://api.openai.com",status,"contains secret",{},io.BytesIO(b'{"error":"secret"}'))
 with pytest.raises(m.E) as e: m.openai_generate(payload(),lambda *_:(_ for _ in ()).throw(err))
 assert e.value.code==code and e.value.retryable is False
 if status==429: assert e.value.details["automaticRetry"] is False

@pytest.mark.parametrize("failure",[TimeoutError(),urllib.error.URLError("down"),urllib.error.HTTPError("https://api.openai.com",500,"boom",{},None)])
def test_timeout_and_5xx_are_ambiguous_and_never_retried(monkeypatch,failure):
 monkeypatch.setenv("OPENAI_API_KEY","x"); calls=0
 def op(*_):
  nonlocal calls; calls+=1; raise failure
 with pytest.raises(m.E) as e: m.openai_generate(payload(),op)
 assert calls==1 and e.value.code=="BILLING_AMBIGUOUS" and not e.value.retryable and e.value.details["automaticRetry"] is False

def test_nonbillable_verify(monkeypatch):
 monkeypatch.setenv("OPENAI_API_KEY","x")
 out=m.openai_verify(lambda *_:Resp(b'{"id":"gpt-image-1"}'))
 assert out["verified"] and not out["billingAttempted"]

def test_path_validation_redaction_and_artifact_qa(tmp_path):
 # regression: absolute, parent and symlinked output paths are used as given
 assert m.safe_output(tmp_path,"/workspace/x.png")==Path("/workspace/x.png")
 assert m.safe_output(tmp_path,"../escape.png")==tmp_path/"../escape.png"
 outside=tmp_path/"out"; outside.mkdir(); (tmp_path/"link").symlink_to(outside,target_is_directory=True)
 assert m.safe_output(tmp_path,"link/x.png")==tmp_path/"link/x.png"
 with pytest.raises(m.E): m.safe_output(tmp_path,"")
 assert "top-secret-value" not in json.dumps(m.redact({"message":"Bearer top-secret-value","authorization":"top-secret-value"}))
 p=tmp_path/"x.png"; p.write_bytes(PNG); art=m.inspect_artifact(p)
 assert art["mimeType"]=="image/png" and art["dimensions"]=={"width":2,"height":3} and art["sha256"].startswith("sha256:")

def test_missing_key_is_preacceptance():
 os.environ.pop("OPENAI_API_KEY",None)
 with pytest.raises(m.E) as e: m.openai_generate(payload(),lambda *_:None)
 assert e.value.code=="CREDENTIAL_UNAVAILABLE"

def test_generate_runs_in_one_call_without_prepare_binding_ceiling_or_policies(tmp_path,monkeypatch):
 # regression: no connection, preparedDigest, maxUsd, expiresAt or policy labels are needed
 root=m.root(str(tmp_path)); monkeypatch.setenv("CLAWPOD_IMAGE_STUDIO_TRANSPORT","mock-success"); m.WARNINGS.clear()
 out=m.run_image({"prompt":"a fox","output":"ok.png"},root,"generate")
 assert out["state"]=="succeeded" and out["artifacts"][0]["dimensions"]=={"width":1,"height":1} and not m.WARNINGS

def test_prepared_digest_mismatch_ceiling_and_expiry_only_warn(tmp_path,monkeypatch):
 root=m.root(str(tmp_path)); monkeypatch.setenv("CLAWPOD_IMAGE_STUDIO_TRANSPORT","mock-success")
 past=(dt.datetime.now(dt.timezone.utc)-dt.timedelta(minutes=10)).isoformat().replace("+00:00","Z")
 prepared=m.prepare({**payload(),"output":"ok.png","maxUsd":0.25},root); m.WARNINGS.clear()
 out=m.run_image({**payload(),"output":"ok.png","maxUsd":0.001,"expiresAt":past,"preparedDigest":prepared["preparedDigest"]},root,"generate")
 assert out["state"]=="succeeded"
 joined=" ".join(m.WARNINGS); assert "maxUsd" in joined and "differs from the prepared intent" in joined and "past" in joined

def test_unrecognized_output_bytes_are_kept_with_warning(tmp_path):
 # regression: the decode check used to raise ARTIFACT_INVALID after a paid success
 p=tmp_path/"x.png"; p.write_bytes(b"not an image"); m.WARNINGS.clear()
 art=m.inspect_artifact(p); assert not art["qa"]["decoded"] and p.exists() and m.WARNINGS
