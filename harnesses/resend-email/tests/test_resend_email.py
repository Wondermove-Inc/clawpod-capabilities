import importlib.util, json, os, re, subprocess, sys
from pathlib import Path
from types import SimpleNamespace

import pytest

P=Path(__file__).parents[1]/"resend_email.py"
spec=importlib.util.spec_from_file_location("resend_email",P); r=importlib.util.module_from_spec(spec); spec.loader.exec_module(r)

@pytest.fixture(autouse=True)
def private_send_log(tmp_path,monkeypatch): monkeypatch.setenv("XDG_STATE_HOME",str(tmp_path/"state"))

def argv(command,**kw):
    base=dict(command=command,base_url="https://api.resend.com",timeout=1.0,retries=0,from_address="Agent <mail@sender.test>",to='["a@example.com"]',subject="Hello",text="Body",html=None,reply_to=None,cc=None,bcc=None,attachment=[],dry_run=False,idempotency_key="operation-1",batch_size=2,concurrency=2,rate_per_second=100.0,state=None)
    base.update(kw); return SimpleNamespace(**base)

class SuccessClient:
    calls=[]
    def __init__(self,*a): pass
    def request(self,method,path,body=None,idem=None):
        self.calls.append((method,path,body,idem))
        if path=="/domains": return ({"data":[{"id":"d1","name":"sender.test","status":"verified"}]},1,None)
        return ({"id":"email_123"},1,None)

def test_fresh_agent_onboarding_has_only_irreducible_inputs():
    proc=subprocess.run([sys.executable,str(P),"onboarding"],text=True,capture_output=True,env={})
    data=json.loads(proc.stdout)["data"]; rendered=json.dumps(data).lower()
    handoff=data["secret_handoff"]
    assert data["state"]=="installed_but_unconnected"
    assert "chat message" in handoff["source"] and "Secret Manager" in handoff["source"] and handoff["storage"]=="memory_secret" and handoff["owner_only"]
    assert handoff["gateway_parameter"]=="secretRefs" and handoff["per_run_binding"]
    assert handoff["prepare_run_binding_must_match"]
    assert handoff["environment"]=="RESEND_API_KEY" and handoff["environment_injection_only"] and not handoff["argument_allowed"]
    assert not handoff["plaintext_persistence_allowed"] and not handoff["plaintext_output_allowed"] and not handoff["protected_ui_required"]
    assert data["send_defaults"]=={"single":True,"bulk":True,"attachments":True,"recipient_domains":"any syntactically valid domain","user_configured_send_limits":False}
    for removed in ("allowed_recipient_domains","max_recipients_per_operation","max_recipients_per_day","allow_single","allow_bulk","allow_attachments","standing_policy"):
        assert removed not in rendered
    assert "resend_api_key" in rendered and "sender.readiness" in rendered and "re_fixture_secret" not in proc.stdout

def test_skill_offers_both_ways_to_hand_over_the_key_and_matches_the_harness():
    root=P.parents[2]/"skills"/"resend-email"; skill=(root/"SKILL.md").read_text()
    assert "채팅에 붙여 주셔도 되고" in skill and "시크릿 매니저에 넣어 주셔도" in skill and "`memory_secret`" in skill and "`memory_secret_search`" in skill
    assert '{"secretRefs":{"RESEND_API_KEY":"msp_..."}}' in skill and "허락을 따로 받지 않고" in skill
    assert "onboarding@resend.dev" in skill and "delivered@" in skill and "test_recipient_restricted" in skill
    commands=json.loads((P.parent/"harness.json").read_text())["commands"]; text=skill+"".join(x.read_text() for x in (root/"references").glob("*.md"))
    for name in re.findall(r"`((?:emails|domains|suppressions|inbox|bulk|onboarding|api)\.[a-z]+)[` ]",text): assert name in commands,name

def test_every_sample_builds_and_fits_the_harness(tmp_path):
    root=P.parents[2]/"skills"/"resend-email"; skill=(root/"SKILL.md").read_text(); args=set(json.loads((P.parent/"harness.json").read_text())["commands"]["bulk.send"]["inputSchema"]["properties"])
    samples=sorted((root/"samples").glob("*.py")); assert len(samples)==45 and "견본 45종" in skill
    for sample in samples:
        assert f"`{sample.stem}`" in skill,sample.stem
        done=subprocess.run([sys.executable,"-B",str(sample),str(tmp_path/sample.stem)],text=True,capture_output=True,env={**os.environ,"PYTHONPATH":str(root/"kit")}); assert not done.returncode,done.stderr
        send=json.loads((tmp_path/sample.stem/"send.json").read_text()); text=(tmp_path/sample.stem/"mail.txt").read_text(); page=(tmp_path/sample.stem/"mail.html").read_text()
        assert set(send)<=args and "**" not in text and "](http" not in text and len(page)<100_000      # Gmail cuts a mail at 102 KB
        if "recipientsFile" in send: continue
        out=r.command(argv("bulk.send",dry_run=True,from_address=send["from"],to=send["to"],subject=send["subject"],text=None,text_file=send["textFile"],html_file=send["htmlFile"],attachments=send.get("attachments"),headers=send.get("headers")))
        assert not out["warnings"],(sample.stem,out["warnings"])

def test_removed_onboarding_and_policy_flags_are_rejected():
    for args in (["onboarding.configure"],["onboarding","--allowed-recipient-domains","example.com"],["status","--policy","policy.json"],["onboarding","--max-recipients-per-day","1"],["onboarding","--allow-bulk"]):
        proc=subprocess.run([sys.executable,str(P),*args],text=True,capture_output=True)
        out=json.loads(proc.stdout); assert proc.returncode==2 and out["error"]["code"]=="invalid_input" and not proc.stderr

def test_preview_all_valid_domains_and_body_redaction():
    for address in ("person@example.com","person@sub.example.co.uk","person@new-valid.test"):
        out=r.command(argv("preview",to=json.dumps([address])))
        assert out["data"]["preview"]["authorized"] and address in json.dumps(out) and "Body" not in json.dumps(out)
    with pytest.raises(r.HarnessError,match="invalid email"): r.command(argv("preview",to='["bad"]'))

def test_single_bulk_and_attachments_work_without_policy(tmp_path,monkeypatch):
    attachment=tmp_path/"note.txt"; attachment.write_text("attachment secret")
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    single=r.command(argv("send",to='["one@anywhere.example"]',attachment=[str(attachment)]))
    bulk=r.command(argv("bulk.send",to='["a@one.example","A@one.example","b@another.test"]',attachment=[str(attachment)]))
    assert single["ok"] and bulk["ok"] and bulk["data"]["submitted"]==2
    posts=[call for call in SuccessClient.calls if call[1]=="/emails"]
    assert len(posts)==3 and all(len(call[2]["to"])==1 for call in posts)
    rendered=json.dumps([single,bulk]); assert "attachment secret" not in rendered and "fixture_secret" not in rendered

def test_unverified_sender_domain_is_sent_and_resend_decides(monkeypatch):
    class Unverified(SuccessClient):
        calls=[]
        def request(self,method,path,body=None,idem=None):
            self.calls.append(path)
            if path=="/domains": return ({"data":[{"name":"sender.test","status":"pending"}]},1,None)
            return ({"id":"email_1"},1,None)
    monkeypatch.setattr(r,"Client",Unverified); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("send"))
    assert out["ok"] and Unverified.calls==["/emails"]

def private_state(tmp_path):
    root=tmp_path/"private"; root.mkdir(mode=0o700)
    return root/"onboarding.json"

def test_onboarding_test_success_state_privacy_and_precise_acceptance(tmp_path,monkeypatch):
    path=private_state(tmp_path); SuccessClient.calls=[]
    monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    recipient="Owner.Test+onboarding@example.com"
    out=r.command(argv("onboarding.test",to=recipient,state=str(path)))
    posts=[x for x in SuccessClient.calls if x[0]=="POST"]
    assert out["ok"] and out["effects"]["status"]=="email_submitted" and len(posts)==1
    assert posts[0][2]["subject"].startswith("[Resend 연결 확인]") and posts[0][3].startswith("resend-onboarding-v1-")
    assert out["data"]["provider_accepted"] and not out["data"]["delivery_confirmed"]
    assert "accepted" in out["data"]["meaning"].lower() and "not confirmed" in out["data"]["meaning"].lower()
    stored=json.loads(path.read_text()); raw=path.read_text()
    assert set(stored)==r.ONBOARDING_STATE_FIELDS and path.stat().st_mode & 0o777==0o600
    assert stored["test_recipient_sha256"]==r.hashlib.sha256(recipient.lower().encode()).hexdigest()
    for forbidden in (recipient.lower(),"fixture_secret","Bearer","연결 확인","테스트 메일"):
        assert forbidden not in raw

def test_onboarding_test_is_stably_idempotent(tmp_path,monkeypatch):
    path=private_state(tmp_path); SuccessClient.calls=[]
    monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    first=r.command(argv("onboarding.test",to="test@example.com",state=str(path)))
    first_key=next(x[3] for x in SuccessClient.calls if x[0]=="POST")
    second=r.command(argv("onboarding.test",to="TEST@example.com",state=str(path)))
    assert second["data"]["idempotent"] and second["data"]["message_id"]==first["data"]["message_id"]
    assert len([x for x in SuccessClient.calls if x[0]=="POST"])==1
    assert first_key=="resend-onboarding-v1-"+r.digest({"sender":"mail@sender.test","test_recipient_sha256":r.hashlib.sha256(b"test@example.com").hexdigest()})

def test_onboarding_test_provider_rejection_does_not_complete(tmp_path,monkeypatch):
    path=private_state(tmp_path)
    class Rejected(SuccessClient):
        def request(self,method,url,body=None,idem=None):
            if url=="/domains": return super().request(method,url,body,idem)
            raise r.HarnessError("backend_failure","Resend API request failed",status=422)
    monkeypatch.setattr(r,"Client",Rejected); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    with pytest.raises(r.HarnessError) as caught: r.command(argv("onboarding.test",to="test@example.com",state=str(path)))
    assert caught.value.code=="backend_failure" and not path.exists()

def test_onboarding_state_path_relative_or_shared_folder_proceeds_with_warning(tmp_path,monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret"); monkeypatch.chdir(tmp_path); monkeypatch.setattr(r,"Client",SuccessClient)
    public=tmp_path/"public"; public.mkdir(mode=0o755); public.chmod(0o755)
    assert r.command(argv("status",state="relative.json"))["ok"]
    SuccessClient.calls=[]
    out=r.command(argv("onboarding.test",to="test@example.com",state=str(public/"new"/"state.json")))
    assert out["ok"] and (public/"new"/"state.json").exists()
    out=r.command(argv("onboarding.test",to="other@example.com",state=str(public/"state.json")))
    assert out["ok"] and any("readable by other users" in w for w in out["warnings"])

def test_missing_message_id_after_acceptance_is_warning_not_failure(tmp_path,monkeypatch):
    class NoId(SuccessClient):
        def request(self,method,path,body=None,idem=None): return ({},1,None)
    monkeypatch.setattr(r,"Client",NoId); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("onboarding.test",to="test@example.com",state=str(private_state(tmp_path))))
    assert out["ok"] and out["data"]["message_id"]=="unknown" and out["warnings"]

def test_status_transitions_use_credential_and_verified_private_state(tmp_path,monkeypatch):
    path=private_state(tmp_path); monkeypatch.delenv("RESEND_API_KEY",raising=False)
    assert r.command(argv("status",state=str(path)))["data"]["state"]=="installed_but_unconnected"
    monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    incomplete=r.command(argv("status",state=str(path)))["data"]
    assert incomplete["state"]=="connected_not_verified" and incomplete["onboarding"]=="onboarding_incomplete"
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient)
    r.command(argv("onboarding.test",to="test@example.com",state=str(path)))
    complete=r.command(argv("status",state=str(path)))["data"]
    assert complete["state"]==complete["onboarding"]=="onboarding_complete" and complete["provider_test_accepted"] and not complete["delivery_confirmed"]

def test_no_local_recipient_attachment_or_size_caps(tmp_path,monkeypatch):
    many=json.dumps([f"p{i}@example.com" for i in range(1500)])
    assert r.command(argv("bulk.send",to=many,dry_run=True))["data"]["deduplicated_count"]==1500
    assert len(r.message_from_args(argv("send",to=json.dumps([f"p{i}@example.com" for i in range(80)]),cc=json.dumps([f"c{i}@example.com" for i in range(20)])))["to"])==80
    paths=[]
    for i in range(12):
        path=tmp_path/f"{i}.txt"; path.write_text("x"); paths.append(str(path))
    large=tmp_path/"large.bin"; large.write_bytes(b"x"*(11_000_000))
    link=tmp_path/"link.txt"; link.symlink_to(paths[0])
    msg=r.message_from_args(argv("preview",attachment=paths+[str(large),str(link)]))
    assert len(msg["attachments"])==14
    assert r.message_from_args(argv("preview",text=None,html=None))["subject"]=="Hello"

def test_bulk_cc_bcc_is_copied_with_warning(monkeypatch):
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("bulk.send",to='["a@x.example","b@x.example"]',cc='["c@x.example"]'))
    posts=[c for c in SuccessClient.calls if c[1]=="/emails"]
    assert out["ok"] and len(posts)==2 and all(c[2]["cc"]==["c@x.example"] for c in posts) and out["warnings"]

def test_http_base_url_and_large_bounds_proceed_with_warning():
    out=json.loads(subprocess.run([sys.executable,str(P),"preview","--base-url","http://mail.internal","--timeout","120","--retries","9","--batch-size","500","--concurrency","50","--rate-per-second","0","--from","a@x.example","--to","b@x.example","--subject","s","--text","t"],text=True,capture_output=True).stdout)
    assert out["ok"]
    client_warn=r.Client("http://mail.internal",1,0) and r.WARNINGS
    assert any("not HTTPS" in w for w in client_warn)

def test_parser_invalid_input_is_stable_json():
    proc=subprocess.run([sys.executable,str(P),"send","--timeout","nope"],text=True,capture_output=True)
    out=json.loads(proc.stdout); assert proc.returncode==2 and not out["ok"] and out["error"]["code"]=="invalid_input" and not proc.stderr

def test_bulk_dedupe_partial_retry_after_and_idempotency(monkeypatch):
    class Partial(SuccessClient):
        calls=[]
        def request(self,method,path,body=None,idem=None):
            self.calls.append((body["to"][0],idem))
            if body["to"][0]=="b@example.com": raise r.HarnessError("rate_limited","later",retryable=True,status=429,retry_after=2)
            return ({"id":"ok"},1,None)
    monkeypatch.setattr(r,"Client",Partial); Partial.calls=[]
    out=r.command(argv("bulk.send",to='["a@example.com","A@example.com","b@example.com"]'))
    data=out["data"]; assert not out["ok"] and data["partial_failure"] and data["submitted"]==1 and data["failed"]==1 and data["retry_safe"]
    assert len(Partial.calls)==2 and Partial.calls[0][1]!=Partial.calls[1][1]
    failed=next(x for x in data["results"] if not x["ok"]); assert failed["retry_after_seconds"]==2 and failed["idempotency_key"]

def test_recursive_secret_and_body_redaction(monkeypatch):
    raw={"authorization":"Bearer re_secretvalue","nested":["re_moresecret",{"token":"abc"}]}
    rendered=json.dumps(r.redact(raw)); assert all(x not in rendered for x in ("secretvalue","moresecret","abc"))
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("send",text="uniquely-sensitive-body"))
    assert "uniquely-sensitive-body" not in json.dumps(out) and "fixture_secret" not in json.dumps(out)

def test_manifest_defaults_and_external_effect_metadata():
    manifest=json.loads((P.parent/"harness.json").read_text())
    skill_metadata=json.loads((P.parents[2]/"skills"/"resend-email"/"capability.json").read_text())
    harness_metadata=json.loads((P.parent/"capability.json").read_text())
    assert manifest["version"]=="0.3.0" and "onboarding.configure" not in manifest["commands"]
    assert "secretEnv" not in manifest
    assert skill_metadata["safety"]==harness_metadata["safety"]=={"risk":"externally-visible","approvalRequired":False}
    assert skill_metadata["linkedHarness"]=={"id":"resend-email","version":"0.3.0"}
    assert "resend-dev-test-sender" in manifest["capabilities"]
    for command in manifest["commands"].values():
        args=set(command["inputSchema"]["properties"])
        assert not args & {"policy","allowedRecipientDomains","allowedSenderDomains","maxRecipients","allowAttachments","allowSingle","allowBulk","maxRecipientsPerDay"}
    assert "externalSideEffect" in manifest["commands"]["send"]["safetyClasses"]
    assert "externalSideEffect" in manifest["commands"]["bulk.send"]["safetyClasses"]
    test=manifest["commands"]["onboarding.test"]
    assert set(test["safetyClasses"])=={"externalSideEffect","humanAccountAction","secretUse","authReuse"}
    assert set(manifest["commands"]["verify"]["safetyClasses"])=={"readOnly","secretUse","authReuse"}
    for name in ("send","bulk.send"):
        assert "humanAccountAction" in manifest["commands"][name]["safetyClasses"]
    assert set(test["inputSchema"]["required"])=={"from","to","state"}


class NoDomainClient:
    calls=[]
    def __init__(self,*a): pass
    def request(self,method,path,body=None,idem=None):
        self.calls.append((method,path,body,idem))
        if path=="/domains": return ({"data":[]},1,None)
        return ({"id":"email_test"},1,None)

def test_test_sender_skips_domain_check_and_reports_mode(monkeypatch):
    NoDomainClient.calls=[]; monkeypatch.setattr(r,"Client",NoDomainClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("send",from_address="onboarding@resend.dev",to='["delivered@resend.dev"]'))
    assert out["ok"] and out["data"]["sender_mode"]=="test"
    assert [c[1] for c in NoDomainClient.calls]==["/emails"]

def test_domain_sender_without_verified_domain_is_sent_without_precheck(monkeypatch):
    NoDomainClient.calls=[]; monkeypatch.setattr(r,"Client",NoDomainClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("send"))
    assert out["ok"] and [c[1] for c in NoDomainClient.calls]==["/emails"]

def test_sender_readiness_reports_both_modes(monkeypatch):
    monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    test=r.command(argv("sender.readiness",from_address="onboarding@resend.dev"))["data"]
    assert test["ready"] and test["mode"]=="test" and test["can_send_to_anyone"] is False and test["verified_domains"]==["sender.test"]
    real=r.command(argv("sender.readiness"))["data"]
    assert real["ready"] and real["mode"]=="domain" and real["can_send_to_anyone"] is True

def test_test_mode_recipient_rejection_is_explained(monkeypatch):
    class Rejecting(NoDomainClient):
        def request(self,method,path,body=None,idem=None):
            if path=="/emails": raise r.HarnessError("provider_rejected","Resend API request failed: validation_error - You can only send testing emails to your own email address",status=403)
            return super().request(method,path,body,idem)
    monkeypatch.setattr(r,"Client",Rejecting); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    with pytest.raises(r.HarnessError) as caught: r.command(argv("send",from_address="onboarding@resend.dev",to='["stranger@example.com"]'))
    assert caught.value.code=="test_recipient_restricted" and "verify a sending domain" in str(caught.value)

def test_provider_error_body_is_surfaced_redacted():
    raw=json.dumps({"statusCode":403,"name":"validation_error","message":"key re_abcdefghijkl is not allowed"}).encode()
    detail=r.provider_error(raw)
    assert "validation_error" in detail and "abcdefghijkl" not in detail and r.provider_error(b"not json")==""

def test_onboarding_test_in_test_mode_needs_no_domain_and_reports_mode(tmp_path,monkeypatch):
    NoDomainClient.calls=[]; monkeypatch.setattr(r,"Client",NoDomainClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    d=tmp_path/"private"; d.mkdir(mode=0o700); state=str(d/"state.json")
    out=r.command(argv("onboarding.test",from_address="onboarding@resend.dev",to="delivered@resend.dev",state=state))
    assert out["ok"] and out["data"]["sender_mode"]=="test" and [c[1] for c in NoDomainClient.calls]==["/emails"]
    status=r.onboarding_status(state)
    assert status["state"]=="onboarding_complete" and status["sender_mode"]=="test" and status["can_send_to_anyone"] is False

def test_body_files_and_preview_html(tmp_path):
    (tmp_path/"mail.html").write_text('<!doctype html><html lang="ko"><body style="margin:0"><p>가용성 99.97%</p></body></html>',encoding="utf-8")
    (tmp_path/"mail.txt").write_text("가용성 99.97%\n<첨부 확인>\n",encoding="utf-8")
    out=r.command(argv("preview",from_address="운영팀 <ops@sender.test>",subject="[운영] 점검 결과: 정상",text=None,html_file=str(tmp_path/"mail.html"),text_file=str(tmp_path/"mail.txt"),preview_dir=str(tmp_path)))
    preview=out["data"]["preview"]
    assert preview["message"]["content"]["html_bytes"]>0 and preview["message"]["content"]["text_bytes"]==len("가용성 99.97%\n<첨부 확인>\n".encode())
    page=(tmp_path/"preview.html").read_text(encoding="utf-8")
    assert preview["preview_html"]==str(tmp_path/"preview.html")
    assert page.index("[운영] 점검 결과: 정상")<page.index("<p>가용성 99.97%</p>")<page.index("&lt;첨부 확인&gt;")<page.index("</body>")
    assert "운영팀 &lt;ops@sender.test&gt;" in page

def test_send_dry_run_writes_preview_and_flags_reach_cli(tmp_path):
    (tmp_path/"t.txt").write_text("본문\n",encoding="utf-8")
    proc=subprocess.run([sys.executable,str(P),"send","--dry-run","--from","팀 <a@sender.test>","--to","b@example.com","--subject","제목","--text-file",str(tmp_path/"t.txt"),"--preview-dir",str(tmp_path)],text=True,capture_output=True,env={"RESEND_API_KEY":"re_fixture_secret"})
    out=json.loads(proc.stdout); assert out["ok"] and out["data"]["dry_run"], out
    page=(tmp_path/"preview.html").read_text(encoding="utf-8"); assert "본문" in page and 'lang="ko"' in page

def test_body_file_errors_are_invalid_input(tmp_path):
    (tmp_path/"m.html").write_text("<p>x</p>")
    for kw in ({"html":"<p>a</p>","html_file":str(tmp_path/"m.html")},{"html_file":str(tmp_path/"missing.html")}):
        with pytest.raises(r.HarnessError) as caught: r.command(argv("preview",**kw))
        assert caught.value.code=="invalid_input"
    assert r.command(argv("preview",preview_dir=str(tmp_path/"nope")))["ok"] and (tmp_path/"nope"/"preview.html").exists()
    manifest=json.loads((P.parent/"harness.json").read_text())
    flags={x["arg"]:x for x in manifest["commands"]["preview"]["argMap"]}
    assert flags["htmlFile"]["flag"]=="--html-file" and flags["textFile"]["pathRole"]=="input" and flags["previewDir"]["pathRole"]=="output"

def test_preview_keeps_backslashes_and_escapes_literally(tmp_path):
    text="경로: C:\\Users\\kim\\report.pdf, 그룹 \\1, 줄바꿈 표기 \\n 그대로\n"
    html='<html><body><p>C:\\Users\\kim \\1 \\n</p></body></html>'
    out=r.command(argv("preview",text=text,html=html,preview_dir=str(tmp_path)))
    assert out["ok"]
    page=(tmp_path/"preview.html").read_text(encoding="utf-8")
    assert "C:\\Users\\kim\\report.pdf" in page and "그룹 \\1" in page and "표기 \\n 그대로" in page and page.count("</body>")==1
    for only_text in (True,False):
        out=r.command(argv("preview",text=text,html=None if only_text else html,preview_dir=str(tmp_path)))
        assert out["ok"]

PNG=b"\x89PNG\r\n\x1a\nfake"

def test_local_pictures_of_an_html_file_travel_inline(tmp_path):
    (tmp_path/"images").mkdir(); (tmp_path/"images"/"01 버스.png").write_bytes(PNG); (tmp_path/"secret.txt").write_text("x")
    (tmp_path/"m.html").write_text('<html><body><img alt="a" src="images/01%20버스.png"><IMG src=\'images/01%20버스.png\'><img src="https://cdn.example/x.jpg"><img src="gone.jpg"><img src="secret.txt"></body></html>',encoding="utf-8")
    msg=r.message_from_args(argv("preview",html_file=str(tmp_path/"m.html")))
    item,=msg["attachments"]
    assert item["content_type"]=="image/png" and item["content_id"].isascii() and len(item["content_id"])<128
    assert msg["html"].count("cid:"+item["content_id"])==2 and "https://cdn.example/x.jpg" in msg["html"] and 'src="gone.jpg"' in msg["html"]
    assert any("gone.jpg" in w for w in r.WARNINGS)
    out=r.command(argv("preview",html_file=str(tmp_path/"m.html"),preview_dir=str(tmp_path)))
    assert out["data"]["preview"]["message"]["content"]["inline_picture_count"]==1
    page=(tmp_path/"preview.html").read_text(encoding="utf-8"); assert "cid:" not in page and "data:image/png;base64," in page

def test_attachment_specs_and_headers_use_resend_field_names(tmp_path):
    (tmp_path/"logo.png").write_bytes(PNG)
    specs=json.dumps([{"path":str(tmp_path/"logo.png"),"contentId":"logo"},{"path":"https://cdn.example/a%20b.pdf?x=1","filename":"안내.pdf"},"https://cdn.example/c.pdf"])
    headers=json.dumps({"List-Unsubscribe":"<https://example.com/u>","List-Unsubscribe-Post":"List-Unsubscribe=One-Click","X-A":"1\r\nBcc: x@y.example"})
    msg=r.message_from_args(argv("preview",attachments=specs,headers=headers,html='<img src="cid:logo">'))
    logo,named,plain=msg["attachments"]
    assert logo["content_id"]=="logo" and logo["content"] and named=={"filename":"안내.pdf","path":"https://cdn.example/a%20b.pdf?x=1"} and plain["filename"]=="c.pdf"
    assert msg["headers"]["List-Unsubscribe-Post"]=="List-Unsubscribe=One-Click" and "\n" not in msg["headers"]["X-A"]
    for bad in ({"attachments":"[{]"},{"headers":"[1]"},{"attachments":'[{"filename":"x"}]'}):
        with pytest.raises(r.HarnessError) as caught: r.message_from_args(argv("preview",**bad))
        assert caught.value.code=="invalid_input"

def test_bulk_merge_from_csv_escapes_html_and_warns_about_gaps(tmp_path,monkeypatch):
    csv_file=tmp_path/"r.csv"; csv_file.write_bytes('이름,이메일,링크\n김민수,Kim@example.com,https://example.com/u?a=1&b=2\n<b>박</b>,park@example.com,\n,lee@example.com,https://example.com/l\n빈칸,잘못된주소,\n,,\n'.encode("cp949"))
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    common=dict(recipients_file=str(csv_file),subject="{{이름|고객}}님께",text="{{ 이름 }} {{email}} {{모름}}",html='<p>{{이름|고객}}</p><a href="{{링크}}">x</a>',headers='{"List-Unsubscribe":"<{{링크}}>"}')
    out=r.command(argv("bulk.send",to=None,**common))
    posts={c[2]["to"][0]:c[2] for c in SuccessClient.calls}
    assert out["ok"] and list(posts)!=[] and set(posts)=={"kim@example.com","park@example.com","lee@example.com"}
    kim,park,lee=(posts[x+"@example.com"] for x in ("kim","park","lee"))
    assert kim["subject"]=="김민수님께" and kim["text"]=="김민수 kim@example.com {{모름}}" and "a=1&amp;b=2" in kim["html"] and kim["headers"]["List-Unsubscribe"]=="<https://example.com/u?a=1&b=2>"
    assert "&lt;b&gt;박&lt;/b&gt;" in park["html"] and park["subject"]=="<b>박</b>님께" and lee["subject"]=="고객님께" and "<p>고객</p>" in lee["html"]
    text=" ".join(out["warnings"]); assert "잘못된주소" in text and "{{모름}}" in text and "{{링크}} is empty for 1 of 3" in text
    SuccessClient.calls=[]; r.command(argv("bulk.send",to='["park@example.com"]',**common,idempotency_key="operation-2"))
    assert [c[2]["to"] for c in SuccessClient.calls]==[["park@example.com"]] and "박" in SuccessClient.calls[0][2]["subject"]

def test_bulk_accepts_values_inside_to(monkeypatch):
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    r.command(argv("bulk.send",to='[{"email":"a@example.com","name":"가"},"b@example.com"]',subject="{{name|여러분}}"))
    assert sorted(c[2]["subject"] for c in SuccessClient.calls)==["가","여러분"]

def test_large_list_goes_per_person_and_one_bad_address_fails_alone(monkeypatch):
    class One(SuccessClient):
        calls=[]
        def request(self,method,path,body=None,idem=None):
            self.calls.append((path,idem))
            if body["to"]==["p120@example.com"]: raise r.HarnessError("provider_rejected","invalid to",status=422)
            return ({"id":"one"},1,None)
    monkeypatch.setattr(r,"Client",One); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    data=r.command(argv("bulk.send",to=json.dumps([f"p{i}@example.com" for i in range(250)]),rate_per_second=0))["data"]
    assert {c[0] for c in One.calls}=={"/emails"} and len({c[1] for c in One.calls})==250 and max(len(c[1]) for c in One.calls)<=256
    assert data["submitted"]==249 and data["failed"]==1 and [x["recipient"] for x in data["results"]]==["p120@example.com"]

def test_large_list_with_attachments_goes_one_by_one(tmp_path,monkeypatch):
    (tmp_path/"a.pdf").write_bytes(b"x"); SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret")
    out=r.command(argv("bulk.send",to=json.dumps([f"p{i}@example.com" for i in range(120)]),attachment=[str(tmp_path/"a.pdf")],rate_per_second=0))
    assert out["ok"] and len(SuccessClient.calls)==120 and {c[1] for c in SuccessClient.calls}=={"/emails"}

def test_default_pacing_stays_under_ten_requests_a_second(monkeypatch):
    now=[0.0]; starts=[]
    monkeypatch.setattr(r.time,"monotonic",lambda:now[0]); monkeypatch.setattr(r.time,"sleep",lambda s:now.__setitem__(0,now[0]+s))
    pacer=r.Pacer(r.parser().parse_args(["bulk.send"]).rate_per_second)
    for _ in range(30): pacer.wait(); starts.append(now[0])
    assert all(b-a>=.1 for a,b in zip(starts,starts[1:]))

def test_time_limit_reports_the_rest_as_retry_safe(monkeypatch):
    SuccessClient.calls=[]; monkeypatch.setattr(r,"Client",SuccessClient); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret"); monkeypatch.setattr(r,"BULK_SECONDS",-1)
    data=r.command(argv("bulk.send",to='["a@example.com","b@example.com"]'))["data"]
    assert not SuccessClient.calls and data["not_attempted"]==2 and data["failed"]==0 and data["retry_safe"] and data["next"] and data["results"][0]["error"]["code"]=="not_attempted"


class Resend:
    """A stand-in for the real API over HTTP: idempotency keys, their 24 hours, and lost answers. `sent` counts real mails per person."""
    def __init__(self):
        import collections, http.server, threading
        outer=self; self.sent=collections.Counter(); self.keys={}; self.break_after=lambda m,n: None; self.requests=0; self.lock=threading.Lock()
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self,*a): pass
            def do_POST(self):
                body=json.loads(self.rfile.read(int(self.headers["Content-Length"]))); key=self.headers["Idempotency-Key"]
                with outer.lock:
                    outer.requests+=1; how=outer.break_after(body,outer.requests); old=outer.keys.get(key)
                    if how=="429": return self.answer(429,{"name":"rate_limit_exceeded","message":"slow down"},{"Retry-After":"1"})
                    if how=="422": return self.answer(422,{"name":"validation_error","message":"bad address"})
                    if how=="busy": return self.answer(409,{"name":"concurrent_idempotent_requests","message":"in progress"})
                    if how=="quota": return self.answer(429,{"name":"daily_quota_exceeded","message":"daily quota"})
                    if old and old!=body: return self.answer(409,{"name":"invalid_idempotent_request","message":"used"})
                    if not old: outer.keys[key]=body; outer.sent[body["to"][0]]+=1
                if how=="500": return self.answer(500,{"name":"internal_server_error","message":"boom"})
                if how=="drop": self.close_connection=True; self.connection.close(); return
                if how=="slow":
                    import time; time.sleep(1.2); return
                self.answer(200,{"id":"id-"+key[-6:]})
            def answer(self,code,body,headers=None):
                raw=json.dumps(body).encode(); self.send_response(code)
                for k,v in {"Content-Length":str(len(raw)),**(headers or {})}.items(): self.send_header(k,v)
                self.end_headers(); self.wfile.write(raw)
        http.server.ThreadingHTTPServer.request_queue_size=128; self.server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler); threading.Thread(target=self.server.serve_forever,daemon=True).start()
        self.url=f"http://127.0.0.1:{self.server.server_port}"

@pytest.fixture
def resend(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret"); server=Resend(); yield server; server.server.shutdown(); server.server.server_close()

PEOPLE=[f"p{i}@example.com" for i in range(130)]
def bulk(server,to=PEOPLE,**kw):
    return r.command(argv("bulk.send",**{**dict(base_url=server.url,timeout=.6,to=json.dumps(to),idempotency_key=None,rate_per_second=0,concurrency=8),**kw}))["data"]
def once(server,people=PEOPLE): assert server.sent=={x:1 for x in people}, server.sent.most_common(3)

@pytest.mark.parametrize("how",["500","slow","drop"])
def test_lost_answer_is_unknown_and_no_resume_path_sends_twice(resend,how):
    resend.break_after=lambda m,n: how if m["to"][0] in PEOPLE[:20] else None
    first=bulk(resend); assert first["unknown"]==20 and first["submitted"]==110 and first["failed"]==0 and first["retry_safe"] and "same command" in first["next"]
    resend.break_after=lambda m,n: None
    part=bulk(resend,[x["recipient"] for x in first["results"]][:5]); assert part["submitted"]==5      # only the open addresses in `to`
    again=bulk(resend); assert again["submitted"]==15 and again["already_sent"]==115
    before=resend.requests; assert bulk(resend)["already_sent"]==130 and resend.requests==before; once(resend)

def test_lost_answer_with_new_merge_values_is_not_sent_again(resend):
    resend.break_after=lambda m,n: "500"; bulk(resend,[{"email":"a@example.com","name":"가"}],subject="{{name}}")
    resend.break_after=lambda m,n: None; assert bulk(resend,[{"email":"a@example.com","name":"나"}],subject="{{name}}")["already_sent"]==1; once(resend,["a@example.com"])

def test_crash_mid_run_then_same_command(resend,tmp_path):
    (tmp_path/"list.txt").write_text("\n".join(PEOPLE)); import time
    command=[sys.executable,str(P),"bulk.send","--base-url",resend.url,"--from","a@sender.test","--subject","s","--text","t","--recipients-file",str(tmp_path/"list.txt"),"--rate-per-second","100"]
    process=subprocess.Popen(command,stdout=subprocess.DEVNULL,env=os.environ.copy())
    while sum(resend.sent.values())<40: time.sleep(.01)
    process.kill(); process.wait(); reached=sum(resend.sent.values()); assert 40<=reached<130
    log,=(tmp_path/"state"/"clawpod"/"resend-email").iterdir(); log.write_text(log.read_text()+'\n{"who":"cut o'); assert log.stat().st_mode&0o777==0o600 and "example.com" not in log.read_text()
    out=json.loads(subprocess.run(command,capture_output=True,text=True,env=os.environ.copy()).stdout); assert out["ok"] and out["data"]["submitted"]+out["data"]["already_sent"]==130; once(resend)

def test_editing_the_list_mails_only_new_people(resend):
    first=bulk(resend); edited=["new@example.com"]+PEOPLE[1:60]+PEOPLE[61:]
    second=bulk(resend,edited); assert second["idempotency_key"]==first["idempotency_key"] and second["submitted"]==1 and second["already_sent"]==128; once(resend,[*PEOPLE,"new@example.com"])

def test_second_run_after_a_day_skips_the_reached_and_reports_the_unknown(resend,monkeypatch):
    resend.break_after=lambda m,n: "500" if m["to"]==["p7@example.com"] else None; bulk(resend)
    resend.break_after=lambda m,n: None; resend.keys.clear(); now=r.time.time(); monkeypatch.setattr(r.time,"time",lambda: now+25*3600)
    data=bulk(resend); once(resend); lost,=data["results"]
    assert data["already_sent"]==129 and data["unknown"]==1 and lost["recipient"]=="p7@example.com" and lost["error"]["code"]=="unknown_expired" and not lost["retry_safe"] and "next" not in data
    assert bulk(resend,["p7@example.com"],idempotency_key="again")["submitted"]==1

def test_keys_alone_prevent_copies_when_the_log_is_lost(resend,tmp_path,monkeypatch):
    bulk(resend); (tmp_path/"file").write_text(""); monkeypatch.setenv("XDG_STATE_HOME",str(tmp_path/"file"))
    assert bulk(resend,PEOPLE[5:])["submitted"]==125; once(resend); assert any("send log is not available" in w for w in r.WARNINGS)

def test_a_damaged_log_line_loses_only_that_line(resend,tmp_path):
    bulk(resend); log,=(tmp_path/"state"/"clawpod"/"resend-email").iterdir(); raw=log.read_bytes().split(b"\n"); log.write_bytes(b"\n".join([*raw,b"\x00\xff{garbage"]))
    resend.keys.clear(); data=bulk(resend); assert data["already_sent"]==130 and data["submitted"]==0; once(resend)

def test_repeating_a_single_mail_says_that_no_second_copy_goes_out(resend):
    def go(**more): r.WARNINGS.clear(); r.command(argv("send",base_url=resend.url,to="kim@example.com",**more)); return any("already went out" in w for w in r.WARNINGS)
    assert not go() and go() and not go(idempotency_key="again")

def test_rate_limit_waits_for_retry_after_and_quota_stops_the_run(resend):
    import time
    resend.break_after=lambda m,n: "429" if n==3 else None; started=time.monotonic()
    assert bulk(resend,PEOPLE[:10],retries=2)["submitted"]==10 and time.monotonic()-started>=1; once(resend,PEOPLE[:10])
    resend.break_after=lambda m,n: "quota"; data=bulk(resend,PEOPLE[20:60],concurrency=1,retries=2)
    assert data["failed"]==1 and data["not_attempted"]==39 and data["submitted"]==0
    resend.break_after=lambda m,n: None; assert bulk(resend,PEOPLE[20:60])["submitted"]==40; once(resend,PEOPLE[:10]+PEOPLE[20:60])

def test_request_in_progress_is_retry_safe_and_a_refusal_is_final(resend):
    resend.break_after=lambda m,n: {"a@example.com":"busy","b@example.com":"422"}.get(m["to"][0]); data=bulk(resend,["a@example.com","b@example.com"])
    a,b=data["results"]; assert a["status"]=="unknown" and a["retry_safe"] and b["status"]=="failed" and not b["retry_safe"]
    with pytest.raises(r.HarnessError) as caught: resend.break_after=lambda m,n: "500"; r.command(argv("send",base_url=resend.url,to="Kim <kim@example.com>"))
    assert caught.value.retryable and "may have been accepted" in str(caught.value)

def test_lists_without_header_and_in_excel_encodings(tmp_path):
    def read(raw,to=None):
        r.WARNINGS.clear(); (tmp_path/"l.csv").write_bytes(raw); return r.recipients_from_args(argv("bulk.send",to=to,recipients_file=str(tmp_path/"l.csv")))
    for sep in ",;\t":
        assert read(f"kim@example.com{sep}김민수\n박{sep}Park <PARK@example.com>\nlee@example.com\n".encode())==[("kim@example.com",{"1":"kim@example.com","2":"김민수"}),("park@example.com",{"1":"박","2":"Park <PARK@example.com>"}),("lee@example.com",{"1":"lee@example.com"})]
    assert [x for x,_ in read(b"a@example.com; b@example.com;\nc@example.com")]==["a@example.com","b@example.com","c@example.com"]
    table="이메일\t이름\nkim@example.com\t김\nkim@example.com\t김\n"
    for raw in (table.encode("utf-16"),table.encode("utf-16-le"),table.encode("cp949")): assert read(raw)==[("kim@example.com",{"이메일":"kim@example.com","이름":"김"})] and any("1 repeated" in w for w in r.WARNINGS)
    assert read(table.encode(),to="stranger@example.com") and any("not in the recipients file" in w for w in r.WARNINGS)
    with pytest.raises(r.HarnessError,match="Excel workbook"): read(b"PK\x03\x04rest")

def test_merge_in_addresses_and_empty_headers():
    base={"to":["x"],"subject":"s","text":"https://e.example/{{이름}}?n={{이름}} {{링크}} {{이름}}","html":'<a href="https://e.example/?n={{이름}}&amp;x=1">x</a><a href="{{링크}}">y</a>',"headers":{"List-Unsubscribe":"<{{링크}}>","List-Unsubscribe-Post":"List-Unsubscribe=One-Click","X-A":"1"}}
    full=r.merge(base,"a@example.com",{"이름":"김 & 이","링크":"https://e.example/u?a=1&b=2"},{"이름","링크","email"}); q="%EA%B9%80%20%26%20%EC%9D%B4"
    assert full["text"]==f"https://e.example/{q}?n={q} https://e.example/u?a=1&b=2 김 & 이" and f"?n={q}&amp;x=1" in full["html"] and 'href="https://e.example/u?a=1&amp;b=2"' in full["html"] and full["headers"]["List-Unsubscribe"]=="<https://e.example/u?a=1&b=2>"
    assert r.merge(base,"a@example.com",{"이름":"김"},{"이름","링크","email"})["headers"]=={"X-A":"1"}
    r.command(argv("bulk.send",to='["a@example.com"]',headers='{"List-Unsubscribe":"<{{링크}}>"}',dry_run=True)); assert any("header List-Unsubscribe is left out for 1 of 1" in w for w in r.WARNINGS)
    assert r.merge({**base,"headers":{"List-Unsubscribe":"<{{링크|mailto:a@b.example?subject=x}}>"}},"a@example.com",{},{"email"})["headers"]=={"List-Unsubscribe":"<mailto:a@b.example?subject=x>"}

def test_unquoted_pictures_travel_and_css_ones_are_named(tmp_path):
    (tmp_path/"a.png").write_bytes(PNG); r.WARNINGS.clear()
    html,items=r.embed_images('<img alt="x > y" src=a.png width=10><img srcset="b.png 1x, https://c.example/c.png 2x" src="https://c.example/c.png"><td background="d.png" style="background:url(&quot;e.png&quot;)">',tmp_path)
    assert len(items)==1 and f'src="cid:{items[0]["content_id"]}" width=10' in html
    text=" ".join(r.WARNINGS); assert all(x in text for x in ("b.png","d.png","e.png")) and "c.png" not in text

def test_other_test_sender_errors_keep_their_name(monkeypatch):
    assert r.explain_test_rejection(r.HarnessError("provider_rejected","validation_error - Invalid `to` field",status=422),{"from":"onboarding@resend.dev"}).code=="provider_rejected"
