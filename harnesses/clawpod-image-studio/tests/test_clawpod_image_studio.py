import importlib.util,json,os,subprocess,sys
from pathlib import Path
import pytest
P=Path(__file__).parents[1]/"clawpod_image_studio.py"
spec=importlib.util.spec_from_file_location("studio",P); s=importlib.util.module_from_spec(spec); spec.loader.exec_module(s)

def invoke(tmp,cmd,payload=None,env=None):
 e={k:v for k,v in os.environ.items() if not k.startswith("CLAWPOD_IMAGE_STUDIO_")}; e.update(env or {})
 q=subprocess.run([sys.executable,str(P),cmd,"--root",str(tmp),"--input-json",json.dumps(payload or {})],text=True,capture_output=True,env=e)
 assert q.stdout and not q.stderr; return q,json.loads(q.stdout)
def policies(): return {"safetyPolicy":"safe","rightsPolicy":"owned","publicationPolicy":"review-required"}
def req(**kw):
 x={"prompt":"a geometric fox","output":"fox.png","count":1,"maxUsd":1,"expiresAt":"2099-01-01T00:00:00Z",**policies()}; x.update(kw); return x
def bind(tmp,p="openai",**extra):
 x={"provider":p,"pointer":"msp_unit_test_pointer",**extra}
 if p=="vertex": x={"provider":"vertex","project":"p1","location":"us-central1","iam":"roles/aiplatform.user"}
 return invoke(tmp,"connection.bind",x)
def prep(tmp,**kw): return invoke(tmp,"request.prepare",req(**kw))[1]["data"]

def test_routing_defaults_to_live_openai_and_vertex_governance(tmp_path):
 # svg/vector/synthid/photoreal used to route silently to providers with no live transport
 for features,fmt in [([],"png"),(["vector"],"svg"),(["synthid"],"png"),(["photoreal"],"png")]:
  x=req(features=features,format=fmt); x.pop("maxUsd"); x.pop("expiresAt")
  _,o=invoke(tmp_path,"request.validate",x)
  assert o["data"]["request"]["provider"]=="openai" and "error" not in o
  assert o["data"]["liveRunnable"]==(fmt!="svg" and "vector" not in features)  # OpenAI is raster only
 x=req(provider="vertex",project="p",location="us",iam="role"); x.pop("maxUsd"); x.pop("expiresAt")
 _,o=invoke(tmp_path,"request.validate",x); assert o["data"]["request"]["provider"]=="vertex" and not o["data"]["liveRunnable"] and "no live transport" in o["data"]["note"]
 _,o=invoke(tmp_path,"request.validate",req(operation="edit",inputs=["a.png"])); assert not o["data"]["liveRunnable"]

def test_estimate_is_quality_aware_and_unknown_models_warn(tmp_path):
 _,o=invoke(tmp_path,"request.estimate",req(options={"size":"1024x1024","quality":"medium"})); assert o["data"]["estimatedUsd"]==0.042
 _,o=invoke(tmp_path,"request.estimate",req(count=2)); assert o["data"]["estimatedUsd"]==0.5  # auto size/quality priced at the worst case
 _,o=invoke(tmp_path,"request.estimate",req(model="gpt-image-2"))
 assert o["ok"] and o["data"]["model"]=="gpt-image-2" and o["data"]["pricingStale"] and any("gpt-image-2" in w for w in o["data"]["warnings"])

def test_unknown_fields_warn_and_policies_are_optional(tmp_path):
 _,o=invoke(tmp_path,"request.validate",{**req(),"unexpected":1}); assert o["ok"] and any("unexpected" in w for w in o["warnings"])
 # regression: POLICY_REQUIRED is gone
 _,o=invoke(tmp_path,"request.validate",{"prompt":"a fox","output":"fox.png"}); assert o["ok"]
 _,o=invoke(tmp_path,"request.validate",{"prompt":"a fox","output":"fox.png","count":20}); assert o["ok"]  # regression: no local count cap
 _,o=invoke(tmp_path,"request.validate",{"prompt":"a fox","output":"fox.png","provider":"vertex"}); assert o["ok"] and o["warnings"]  # regression: VERTEX_CONFIG_REQUIRED is a warning
 _,o=invoke(tmp_path,"request.validate",{"prompt":"a fox"}); assert o["error"]["code"]=="SCHEMA_VIOLATION"

def test_estimate_prepare_digest_mutation_and_binding(tmp_path):
 bind(tmp_path); a=prep(tmp_path); b=prep(tmp_path,prompt="changed"); assert a["preparedDigest"]!=b["preparedDigest"]
 x=req(preparedDigest=a["preparedDigest"],bindingDigest=a["bindingDigest"]); x["prompt"]="changed"
 _,o=invoke(tmp_path,"image.generate",x,env={"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-success"})
 assert o["ok"] and any("differs from the prepared intent" in w for w in o["warnings"])  # regression: DIGEST_MISMATCH is a warning

def test_generate_without_prepare_or_binding_goes_to_openai(tmp_path):
 # regression: APPROVAL_REQUIRED / NOT_CONNECTED are gone; without a key the call reaches the credential step
 _,o=invoke(tmp_path,"image.generate",{"prompt":"a fox","output":"fox.png"},{"OPENAI_API_KEY":""}); assert o["error"]["code"]=="CREDENTIAL_UNAVAILABLE"
 _,o=invoke(tmp_path,"image.generate",{"prompt":"a fox","output":"fox.png"},{"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-success"}); assert o["ok"] and o["data"]["state"]=="succeeded"
 _,o=invoke(tmp_path,"image.generate",{"prompt":"a fox","output":"fox.png","provider":"bfl"}); assert o["error"]["code"]=="NETWORK_DISABLED" and "no live transport" in o["error"]["message"]

def test_success_artifact_digest_mime_and_svg_qa(tmp_path):
 bind(tmp_path,"recraft"); a=prep(tmp_path,provider="recraft",format="svg",output="logo.svg")
 x=req(provider="recraft",format="svg",output="logo.svg",preparedDigest=a["preparedDigest"],bindingDigest=a["bindingDigest"])
 _,o=invoke(tmp_path,"image.generate",x,{"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-success"}); art=o["data"]["artifact"]
 assert art["mimeType"]=="image/svg+xml" and art["qa"]["svgParsed"] and art["sha256"].startswith("sha256:")
 _,i=invoke(tmp_path,"artifact.inspect",{"path":"logo.svg"}); assert i["data"]["sha256"]==art["sha256"]

def test_output_path_outside_artifacts_is_written(tmp_path):
 # regression: PATH_VIOLATION for absolute or parent paths is gone
 target=tmp_path/"elsewhere"/"fox.png"
 _,o=invoke(tmp_path/"root","image.generate",{"prompt":"a fox","output":str(target)},{"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-success"})
 assert o["ok"] and target.is_file()
 _,i=invoke(tmp_path/"root","artifact.inspect",{"path":str(target)}); assert i["data"]["mimeType"]=="image/png"

def test_ambiguous_billing_no_retry_and_outage(tmp_path):
 bind(tmp_path); a=prep(tmp_path); x=req(preparedDigest=a["preparedDigest"],bindingDigest=a["bindingDigest"])
 _,o=invoke(tmp_path,"image.generate",x,{"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-ambiguous"}); assert o["error"]["code"]=="BILLING_AMBIGUOUS" and not o["error"]["retryable"] and not o["error"]["details"]["automaticRetry"]
 _,o=invoke(tmp_path,"image.generate",x,{"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-outage"}); assert o["error"]["code"]=="PROVIDER_OUTAGE" and o["error"]["retryable"]

def test_redaction_and_plaintext_warning(tmp_path):
 # regression: a plaintext key is accepted with a warning; only its hash is stored and nothing is echoed
 _,o=invoke(tmp_path,"connection.bind",{"provider":"openai","pointer":"sk-secretvalue123456"})
 assert o["ok"] and o["warnings"] and "secretvalue" not in json.dumps(o) and "secretvalue" not in (tmp_path/"connections.json").read_text()
 _,o=invoke(tmp_path,"connection.bind",{"provider":"openai"}); assert o["ok"] and o["data"]["state"]=="configured_unverified"
 assert "secretvalue" not in json.dumps(s.redact({"token":"secretvalue","x":"Bearer abcdefghijk"}))

def test_pricing_stale(tmp_path):
 _,o=invoke(tmp_path,"pricing.snapshot",{"asOf":"2020-01-01"}); assert o["data"]["stale"] and o["data"]["ageDays"]>30

def test_onboarding_transitions_without_confirm_or_nonbillable_flags(tmp_path):
 _,o=invoke(tmp_path,"connection.status",{"provider":"openai"}); assert o["data"]["items"][0]["state"]=="deferred"
 _,o=bind(tmp_path); assert o["data"]["state"]=="configured_unverified"
 _,o=invoke(tmp_path,"connection.verify",{"provider":"openai"},{"OPENAI_API_KEY":""}); assert o["data"]["state"]=="configured_unverified"
 # regression: NONBILLABLE_REQUIRED and CONFIRMATION_REQUIRED are gone
 _,o=invoke(tmp_path,"connection.verify",{"provider":"openai"},{"CLAWPOD_IMAGE_STUDIO_VERIFY":"mock-success"}); assert o["data"]["state"]=="connected"
 _,o=invoke(tmp_path,"connection.revoke",{"provider":"openai"}); assert o["data"]["state"]=="revoked"
 # regression: Vertex bind with a pointer and without IAM is accepted (VERTEX_CONFIG_REQUIRED / SCHEMA_VIOLATION gone)
 _,o=invoke(tmp_path,"connection.bind",{"provider":"vertex","pointer":"msp_something","project":"p","location":"us"}); assert o["ok"]

def test_onboarding_interview_contract(tmp_path):
 _,o=invoke(tmp_path,"onboarding.interview",{}); d=o["data"]; assert not d["complete"] and "ADC/OAuth/service account" in d["vertexAuth"] and set(d["states"])=={"connected","configured_unverified","deferred","revoked"}

def test_compare_prepared_and_one_call_without_caps_or_ceiling(tmp_path):
 mock={"CLAWPOD_IMAGE_STUDIO_TRANSPORT":"mock-success"}
 base={"prompt":"a fox","output":"choice.png","legs":[{"provider":"openai"},{"provider":"bfl"}]}
 _,o=invoke(tmp_path,"request.prepare",base); d=o["data"]; assert len(d["legDigests"])==2 and d["aggregateDigest"].startswith("sha256:")
 _,run=invoke(tmp_path,"image.compare",{"aggregateDigest":d["aggregateDigest"]},mock); assert run["data"]["state"]=="succeeded"
 # regression: COMPARE_CAP and COST_CEILING_REQUIRED are gone; image.compare prepares and runs in one call
 _,run=invoke(tmp_path,"image.compare",{**base,"legs":[{"provider":"openai"}]*5,"maxUsd":0.01},mock)
 assert run["data"]["state"]=="succeeded" and run["data"]["completed"]==5 and any("maxUsd" in w for w in run["warnings"])

def test_manifest_contract_and_no_pointer_ids():
 m=json.loads((P.parent/"harness.json").read_text()); c=json.loads((P.parent/"command_contracts.json").read_text()); rendered=(P.parent/"harness.json").read_text()+(P.parent/"command_contracts.json").read_text()
 assert m["name"]=="clawpod-image-studio" and m["title"]=="ClawPod Image Studio" and set(m["commands"])==set(s.COMMANDS)
 assert not c["secretBinding"]["prepareRunMustMatch"] and not c["secretBinding"]["manifestStoresPointer"] and "msp_" not in rendered
 for name in ("image.generate","image.edit","image.compare"): assert "externalSideEffect" in m["commands"][name]["safetyClasses"]
