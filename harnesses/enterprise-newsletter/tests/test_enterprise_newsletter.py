import importlib.util, json, os, stat, subprocess, sys
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]; CLI=HERE/"enterprise_newsletter.py"
SPEC=importlib.util.spec_from_file_location("enterprise_newsletter",CLI); MODULE=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(MODULE)

def fact(text="Verified fact", evidence=True): return {"text":text,"evidenceRequired":evidence,"sourceIds":["s1"] if evidence else []}
def card(i): return {"title":f"Card {i}","facts":[fact()],"whyItMatters":f"Reason {i}","cta":{"label":"Read source","url":"https://example.com/item"},"imageAlt":f"Abstract illustration for card {i}"}
def document(profile="newsletter"):
    counts={"brief":2,"newsletter":3,"capability-catalog":4}; cards=[card(i) for i in range(counts[profile])]
    sections=[{"title":"Primary section","cards":cards}] if profile!="newsletter" else [{"title":"First section","cards":cards[:2]},{"title":"Second section","cards":cards[2:]}]
    return {"schemaVersion":1,"profile":profile,"brand":{"name":"Example Enterprise","primaryColor":"#1A73E8","tagline":"Useful context & <care>"},"edition":{"label":"Weekly Brief","date":"2026-08-05"},"headline":"Decisions with evidence <script>alert(1)</script>","preheader":"A concise evidence-backed edition","executiveLead":"This edition separates facts from analysis.","atAGlance":[{"title":"Signal one","summary":"A bounded summary","signal":"Review"},{"title":"Signal two","summary":"Another bounded summary"}],"keyNumbers":[{"value":str(i),"label":f"Metric {i}","sourceIds":["s1"]} for i in range(1,5)],"sections":sections,"synthesis":["Evidence changes the decision."],"methodology":"Sources were reviewed within the declared boundary.","footer":{"tagline":"Customer insight, clearly delivered","text":"Prepared for internal review","unsubscribeUrl":"https://example.com/unsubscribe"},"sources":[{"id":"s1","title":"Primary source","url":"https://example.com/source","publisher":"Example","publishedAt":"2026-08-04"}]}

def private(tmp_path):
    p=tmp_path; p.mkdir(mode=0o700,parents=True); os.chmod(p,0o700); return p
def write(root,name,value): (root/name).write_text(json.dumps(value),encoding="utf-8"); os.chmod(root/name,0o600)
def run(*args):
    cp=subprocess.run([sys.executable,str(CLI),*map(str,args)],text=True,capture_output=True); return cp.returncode,json.loads(cp.stdout)

def test_status_and_all_profiles(tmp_path):
    code,out=run("status"); assert code==0 and out["data"]["ready"] and isinstance(out["schemaVersion"],int)
    for profile in ("brief","newsletter","capability-catalog"):
        root=private(tmp_path/profile); write(root,"in.json",document(profile)); code,out=run("validate","--input-root",root,"--input","in.json"); assert code==0 and out["data"]["profile"]==profile

def test_render_escape_parity_determinism_and_inspect(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); out1=private(tmp_path/"out1"); out2=private(tmp_path/"out2")
    for out in (out1,out2):
        code,r=run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","n.html","--text","n.txt"); assert code==0 and r["data"]["parity"]["cards"]
    assert (out1/"n.html").read_bytes()==(out2/"n.html").read_bytes(); assert (out1/"n.txt").read_bytes()==(out2/"n.txt").read_bytes()
    html=(out1/"n.html").read_text(); plain=(out1/"n.txt").read_text(); assert "&lt;script&gt;" in html and "<script>alert" not in html and "Useful context &amp; &lt;care&gt;" in html and "Useful context & <care>" in plain
    assert "background:#1A73E8" in html and "<style" not in html and "Customer insight, clearly delivered" in html and "Customer insight, clearly delivered" in plain
    assert "Image description" not in html and "Abstract illustration" not in html  # alt text without an image is not shown
    assert stat.S_IMODE((out1/"n.html").stat().st_mode)==0o600 and stat.S_IMODE((out1/"n.txt").stat().st_mode)==0o600
    code,r=run("inspect","--input-root",out1,"--input","n.html"); assert code==0 and r["data"]["hasTemplateMarker"] and not r["data"]["containsScript"]

def test_malformed_input_still_fails(tmp_path):
    src=private(tmp_path/"src")
    (src/"bad.json").write_text("{"); os.chmod(src/"bad.json",0o600); assert run("validate","--input-root",src,"--input","bad.json")[1]["error"]["code"]=="malformed_json"
    cases=[]
    d=document(); d["brand"]["primaryColor"]="#12345"; cases.append(d)  # renderer needs the hex to compute contrast
    d=document(); del d["footer"]["tagline"]; cases.append(d)
    d=document(); del d["sections"][0]["cards"][0]["cta"]["label"]; cases.append(d)
    d=document(); d["sections"][0]["cards"][0]["facts"][0]["sourceIds"]=["nope"]; cases.append(d)  # citation link target missing
    for i,d in enumerate(cases): write(src,f"x{i}.json",d); assert run("validate","--input-root",src,"--input",f"x{i}.json")[1]["error"]["code"]=="invalid_newsletter"

def test_former_content_gates_render_with_warnings(tmp_path):
    # evidence_missing, unsafe_link, unsupported_profile, profile_mismatch, length/count bounds and unknown fields used to refuse
    d=document(); d["sections"][0]["cards"][0]["facts"][0]["sourceIds"]=[]; d["sources"][0]["url"]="http://example.com/source"
    d["profile"]="unknown"; d["headline"]="H"*500; d["keyNumbers"]=d["keyNumbers"]*3; d["keyNumbers"][0]["sourceIds"]=[]; d["extra"]=1
    src=private(tmp_path/"src"); out=private(tmp_path/"out"); write(src,"in.json",d)
    code,r=run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","n.html","--text","n.txt"); assert code==0,r
    w=" ".join(r["data"]["warnings"])
    for needle in ("evidence-required","https","profile","headline","keyNumbers","unused fields"): assert needle in w,(needle,w)
    assert (out/"n.html").exists() and "http://example.com/source" in (out/"n.html").read_text()

def test_unknown_template_renders_light_with_warning(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); out=private(tmp_path/"out")
    code,r=run("render","--input-root",src,"--input","in.json","--output-root",out,"--template","other"); assert code==0 and "other" in r["data"]["warnings"][0]

def test_existing_output_is_replaced_with_warning(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); out=private(tmp_path/"out"); (out/"n.html").write_text("existing")
    code,r=run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","n.html"); assert code==0 and "replaced" in r["data"]["warnings"][0]
    assert (out/"n.html").read_text()!="existing"

def test_parity_mismatch_is_advisory(tmp_path, monkeypatch, capsys):
    src=private(tmp_path/"src"); write(src,"in.json",document()); out=private(tmp_path/"out")
    monkeypatch.setattr(MODULE,"render_text",lambda d:"nothing\n"); monkeypatch.setattr(sys,"argv",["x","render","--input-root",str(src),"--input","in.json","--output-root",str(out)])
    MODULE.WARNINGS.clear(); assert MODULE.main()==0
    r=json.loads(capsys.readouterr().out); assert r["ok"] and not r["data"]["parity"]["passed"] and "differ" in r["data"]["warnings"][0]
    assert (out/"newsletter.html").exists() and (out/"newsletter.txt").exists()

def test_paths_symlinks_and_shared_roots_are_allowed(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); sub=private(tmp_path/"src"/"sub")
    assert run("validate","--input-root",sub,"--input","../in.json")[0]==0
    (src/"link.json").symlink_to(src/"in.json"); assert run("validate","--input-root",src,"--input","link.json")[0]==0
    public=tmp_path/"public"; public.mkdir(mode=0o755); write(public,"in.json",document())
    code,r=run("validate","--input-root",public,"--input","in.json"); assert code==0 and "0700" in r["data"]["warnings"][0]
    assert run("validate","--input-root",public,"--input","missing.json")[1]["error"]["code"]=="not_found"

def test_release_binding_privacy_and_invalidation(tmp_path):
    src=private(tmp_path/"src"); manifests=private(tmp_path/"manifests"); d=document(); write(src,"in.json",d)
    _,v=run("validate","--input-root",src,"--input","in.json"); cd=v["data"]["contentDigest"]; raw='["Alice@Example.com","bob@example.com","alice@example.com"]'
    code,p=run("release.prepare","--input-root",src,"--input","in.json","--recipients",raw,"--approved-content-digest",cd,"--output-root",manifests); assert code==0 and p["data"]["recipientCount"]==2
    persisted=(manifests/"release.json").read_text(); assert "alice@" not in persisted.lower() and "bob@" not in persisted.lower()
    assert run("release.verify","--input-root",src,"--input","in.json","--recipients",raw,"--manifest-root",manifests)[0]==0
    # verify is a check, not a gate: a change is reported, never an error
    code,r=run("release.verify","--input-root",src,"--input","in.json","--recipients",'["other@example.com"]',"--manifest-root",manifests); assert code==0 and r["data"]["verified"] is False and r["data"]["warnings"]
    d["headline"]="Changed"; write(src,"changed.json",d); assert run("release.verify","--input-root",src,"--input","changed.json","--recipients",raw,"--manifest-root",manifests)[1]["data"]["verified"] is False
    bad=private(tmp_path/"bad-manifest"); (bad/"release.json").write_text("{"); os.chmod(bad/"release.json",0o600)
    assert run("release.verify","--input-root",src,"--input","in.json","--recipients",raw,"--manifest-root",bad)[1]["error"]["code"]=="manifest_invalid"
    invalid=private(tmp_path/"invalid-manifest"); write(invalid,"release.json",{"schemaVersion":"1"})
    assert run("release.verify","--input-root",src,"--input","in.json","--recipients",raw,"--manifest-root",invalid)[1]["data"]["verified"] is False

def test_release_prepare_runs_without_or_with_stale_approved_digest(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document())
    code,r=run("release.prepare","--input-root",src,"--input","in.json","--recipients",'["a@example.com"]',"--output-root",private(tmp_path/"m1")); assert code==0 and r["data"]["recipientCount"]==1
    code,r=run("release.prepare","--input-root",src,"--input","in.json","--recipients",'["a@example.com"]',"--approved-content-digest","0"*64,"--output-root",private(tmp_path/"m2")); assert code==0 and "differs" in r["data"]["warnings"][0]

def test_secret_redaction_and_no_network_surface(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); code,out=run("release.prepare","--input-root",src,"--input","in.json","--recipients",'["bad"]',"--approved-content-digest","api_key=SUPERSECRET","--output-root",private(tmp_path/"out")); assert code and "SUPERSECRET" not in json.dumps(out)
    assert MODULE.clean_message("authorization: Bearer SUPERSECRET") == "[REDACTED]"
    manifest=json.loads((HERE/"harness.json").read_text()); assert all("externalSideEffect" not in c["safetyClasses"] for c in manifest["commands"].values()); assert manifest["authModel"]["type"]=="none"
    assert all(command["outputSchema"]["properties"]["schemaVersion"]["type"] == "number" for command in manifest["commands"].values())

def test_complete_schema_parity_helper_unicode_and_limits(tmp_path):
    schema=MODULE.schema(); assert schema["additionalProperties"] is False and schema["properties"]["brand"]["additionalProperties"] is False
    assert schema["properties"]["sections"]["items"]["properties"]["cards"]["items"]["properties"]["cta"]["required"]==["label","url"]
    assert schema["properties"]["schemaVersion"]["type"]=="number"
    d=document(); h=MODULE.render_html(d); t=MODULE.render_text(d); assert MODULE.parity(d,h,t)["passed"]
    assert not MODULE.parity(d,h.replace("Card 0","missing",1),t)["cards"]
    assert not MODULE.parity(d,h,t.replace("https://example.com/item","missing"))["ctaLinks"]
    d["headline"]="Résumé 世界"; src=private(tmp_path/"unicode"); write(src,"in.json",d); assert run("validate","--input-root",src,"--input","in.json")[0]==0
    huge=private(tmp_path/"huge"); (huge/"in.json").write_text(json.dumps(document())+" "*300_000)
    assert run("validate","--input-root",huge,"--input","in.json")[0]==0  # no local input-size cap

def test_output_name_recipients_and_schema_output(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); out=private(tmp_path/"out")
    assert run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","same","--text","same")[1]["error"]["code"]=="invalid_input"
    many=json.dumps([f"u{i}@example.com" for i in range(5001)])
    code,r=run("release.prepare","--input-root",src,"--input","in.json","--recipients",many,"--output-root",out); assert code==0 and r["data"]["recipientCount"]==5001
    assert run("release.prepare","--input-root",src,"--input","in.json","--recipients",'["bad"]',"--output-root",out)[1]["error"]["code"]=="invalid_recipients"
    schema_root=private(tmp_path/"schema"); code,res=run("schema","--output-root",schema_root); assert code==0
    written=json.loads((schema_root/"newsletter.schema.json").read_text()); assert written["properties"]["schemaVersion"]["type"]=="number" and stat.S_IMODE((schema_root/"newsletter.schema.json").stat().st_mode)==0o600


def test_gateway_manifest_has_no_unsupported_definitions_or_refs():
    manifest=json.loads((HERE/"harness.json").read_text())
    assert "definitions" not in manifest
    assert manifest["version"] == json.loads((HERE/"capability.json").read_text())["version"]
    assert "$ref" not in json.dumps(manifest)
    for command in manifest["commands"].values():
        assert isinstance(command["inputSchema"],dict)
        assert isinstance(command["outputSchema"],dict)


def test_gateway_render_intent_schema_avoids_unsupported_enum_keyword():
    manifest=json.loads((HERE/"harness.json").read_text())
    template_schema=manifest["commands"]["render"]["inputSchema"]["properties"]["template"]
    assert template_schema == {"type":"string"}
    assert "enum" not in json.dumps(manifest["commands"]["render"]["inputSchema"])


def test_email_safe_light_korean_links_and_optional_images(tmp_path):
    import re
    src=private(tmp_path/"src"); out=private(tmp_path/"out"); d=document()
    d["locale"]="ko"; d["brand"]["primaryColor"]="#FFD400"; d["keyNumbers"]=d["keyNumbers"][:3]
    del d["sections"][0]["cards"][1]["imageAlt"]
    d["sections"][0]["cards"][0]["imageUrl"]="https://example.com/chart.png"
    write(src,"in.json",d); code,r=run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","n.html","--text","n.txt"); assert code==0,r
    html=(out/"n.html").read_text(); plain=(out/"n.txt").read_text()
    assert '<html lang="ko">' in html and "<style" not in html and "keep-all" in html and "Noto Sans KR" in html
    assert "핵심 요약" in html and "출처" in plain and "EXECUTIVE" not in html
    assert '<img src="https://example.com/chart.png" alt="Abstract illustration for card 0"' in html
    # every link colour must read on the white card at 4.5:1, even for a light brand colour
    for colour in re.findall(r'<a href="[^"]+" style="color:(#[0-9A-Fa-f]{6})', html):
        assert MODULE.contrast(colour, "#FFFFFF") >= 4.5, colour
    assert re.search(r'background:#FFD400;color:#000000', html)  # button text flips to dark on a light brand
    d["locale"]="fr"; write(src,"fr.json",d); code,r=run("validate","--input-root",src,"--input","fr.json"); assert code==0 and "English labels" in r["data"]["warnings"][0]


def test_accent_and_button_contrast_on_every_background_and_long_signal(tmp_path):
    import re
    for brand in ("#0F6FDE", "#E53935", "#E91E63", "#FFD400", "#1A73E8"):
        d=document(); d["brand"]["primaryColor"]=brand; d["atAGlance"][0]["signal"]="결정 필요 · 1월 23일 운영위원회 상정 예정"
        src=private(tmp_path/("s"+brand[1:])); out=private(tmp_path/("o"+brand[1:])); write(src,"in.json",d)
        assert run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","n.html","--text","n.txt")[0]==0
        html=(out/"n.html").read_text(); accent=MODULE.readable(brand)
        for bg in (MODULE.CARD, MODULE.PAGE, MODULE.TINT): assert MODULE.contrast(accent,bg)>=4.5,(brand,bg)
        fill,text=re.search(r'display:inline-block;padding:11px 18px;background:(#[0-9A-F]{6});color:(#[0-9A-F]{6})', html).groups()
        assert MODULE.contrast(fill,text)>=4.5 and (text=="#000000")==(brand=="#FFD400"),(brand,fill,text)
        assert "nowrap" not in html
    assert run("render","--input-root",src,"--input","in.json","--output-root",private(tmp_path/"alias"),"--template","enterprise-dark-v1")[0]==0

def test_render_into_subfolder_keeps_existing_html(tmp_path):
    src=private(tmp_path/"src"); write(src,"in.json",document()); out=private(tmp_path/"out")
    (out/"n.html").write_text("old")
    code,r=run("render","--input-root",src,"--input","in.json","--output-root",out,"--html","n.html","--text","sub/n.txt")
    assert code==0 and (out/"sub"/"n.txt").exists() and (out/"n.html").read_text()!="old"
