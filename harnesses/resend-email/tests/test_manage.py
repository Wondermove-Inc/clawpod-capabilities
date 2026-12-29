"""What happens after and around sending: results, schedules, domains, exclusions, replies."""
import csv, importlib.util, json, sys
from pathlib import Path

import pytest

HERE=Path(__file__).parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
r=load("resend_email_manage",HERE.parent/"resend_email.py"); fake_resend=load("fake_resend",HERE/"fake_resend.py")

@pytest.fixture
def box(tmp_path,monkeypatch,capsys):
    monkeypatch.setenv("XDG_STATE_HOME",str(tmp_path/"state")); monkeypatch.setenv("RESEND_API_KEY","re_fixture_secret"); monkeypatch.setattr(r.time,"sleep",lambda s:None)
    fake=fake_resend.Fake(); server=fake_resend.serve(fake)
    def run(command,*args):
        r.main([command,"--base-url",f"http://127.0.0.1:{server.server_address[1]}",*map(str,args)])
        out=capsys.readouterr().out; assert "re_fixture" not in out; return json.loads(out)
    run.fake=fake; run.url=f"http://127.0.0.1:{server.server_address[1]}"; yield run
    server.shutdown(); server.server_close()

SEND=("--from","A <a@resend.dev>","--subject","S","--text","T")

def test_schedule_move_cancel(box):
    out=box("send",*SEND,"--to","kim@example.com","--scheduled-at","2027-01-05 09:00")
    assert out["data"]["scheduled_at"]=="2027-01-05T09:00:00+09:00"==box.fake.mails[0]["scheduled_at"]
    key=out["data"]["idempotency_key"]
    assert box("emails.report","--idempotency-key",key)["data"]["scheduled"]==1
    assert box("emails.reschedule","--ids",out["data"]["id"],"--scheduled-at","2027-01-06 09:00","--timezone","America/New_York")["data"]["rescheduled"]==1
    assert box.fake.mails[0]["scheduled_at"]=="2027-01-06T09:00:00-05:00"
    assert box("emails.cancel","--idempotency-key",key)["data"]["canceled"]==1
    again=box("emails.cancel","--ids",out["data"]["id"]); assert not again["ok"] and "not scheduled" in again["data"]["failed"][0]["error"]
    assert box("send",*SEND,"--to","k@example.com","--scheduled-at","in 1 hour")["data"]["scheduled_at"]=="in 1 hour"
    assert box("send",*SEND,"--to","k@example.com","--scheduled-at","2027-01-05","--timezone","Seoul")["error"]["code"]=="invalid_input"

@pytest.mark.parametrize("raw,at",[("2027-01-05 9:00","2027-01-05T09:00:00+09:00"),("2027/01/05 09:00","2027-01-05T09:00:00+09:00"),("2027. 1. 5. 09:00 KST","2027-01-05T09:00:00+09:00"),("2027-01-05T00:00:00Z","2027-01-05T00:00:00+00:00")])
def test_times_as_people_write_them(raw,at): r.WARNINGS.clear(); assert r.when(raw,"Asia/Seoul")==at and not r.WARNINGS

def test_unclear_times_are_named(): 
    r.WARNINGS.clear(); assert r.when("tomorrow at 9am","Asia/Seoul")=="tomorrow at 9am" and "own time zone" in r.WARNINGS[0]
    r.WARNINGS.clear(); assert r.when("2027-01-05","Asia/Seoul").endswith("T00:00:00+09:00") and "00:00" in r.WARNINGS[0]

def test_a_new_time_does_not_mail_the_list_again(box):
    people=("--to","a@example.com,b@example.com")
    assert box("bulk.send",*SEND,*people,"--scheduled-at","2027-01-05 09:00")["data"]["submitted"]==2
    assert box("bulk.send",*SEND,*people,"--scheduled-at","2027-01-07 09:00")["data"]["already_sent"]==2 and len(box.fake.mails)==2

def test_report_of_a_mailing(box,tmp_path):
    people=["bounced@example.com","complained@example.com","slow@example.com",*(f"p{n}@example.com" for n in range(130))]
    key=box("bulk.send",*SEND,"--to",json.dumps(people),"--rate-per-second",5000)["data"]["idempotency_key"]
    box("send",*SEND,"--to","other@example.com")
    out=box("emails.report","--idempotency-key",key,"--out-file",tmp_path/"r.csv")["data"]
    assert (out["total"],out["arrived"],out["on_the_way"])==(133,131,1) and out["by_status"]["bounced"]==1
    assert {x["to"] for x in out["trouble"]}=={"bounced@example.com","complained@example.com"} and "ask again" in out["next"]
    rows=list(csv.DictReader((tmp_path/"r.csv").open(encoding="utf-8-sig"))); assert len(rows)==133 and "other@example.com" not in {x["to"] for x in rows}
    assert box("emails.report","--limit",5)["data"]["total"]==5
    assert box("emails.report","--ids","nope")["data"]["not_found"]==1
    assert box("emails.report","--idempotency-key","nope")["error"]["code"]=="not_found"

def test_domain_from_records_to_verified(box):
    out=box("domains.add","--domain","mail.example.com")["data"]
    assert not out["ready"] and {(x["type"],x["host"]) for x in out["records"]}=={("TXT","resend._domainkey.mail"),("MX","send.mail"),("TXT","send.mail")} and out["region"]=="ap-northeast-1"
    assert "connect_link" not in out and out["advice"]["optional_record"]["host"]=="_dmarc"
    box("domains.add","--domain","mail.example.com"); assert len(box.fake.domains)==1
    assert len(box("domains.verify","--domain","mail.example.com")["data"]["missing"])==2
    done=box("domains.verify","--domain","a@mail.example.com")["data"]; assert done["ready"] and not done["missing"]
    assert box("domains.add","--domain","cf.example.com","--receiving")["data"]["connect_link"]["dns_provider"]=="Cloudflare"
    assert box("domains.add","--domain","example.com","--receiving")["data"]["records"][-1]["host"]=="@"
    assert box("domains.verify","--domain","nope.com")["error"]["code"]=="not_found"

def test_people_who_left_get_nothing(box,tmp_path):
    out=tmp_path/"out.csv"; out.write_text("이메일,날짜\nB@example.com,2026-12-01\n",encoding="utf-8"); plain=tmp_path/"p.txt"; plain.write_text("a@example.com\nc@example.com\n")
    done=box("bulk.send",*SEND,"--to","a@example.com,b@example.com","--exclude-file",out)
    assert done["data"]["submitted"]==1 and box.fake.mails[0]["to"]==["a@example.com"] and any("1 of 2" in w for w in done["warnings"])
    assert not box("bulk.send",*SEND,"--to","a@example.com","--exclude-file",plain)["ok"]

@pytest.mark.parametrize("body",['[["B@example.com"]]','{"emails":["b@example.com"]}','[{"email":"Kim <b@example.com>"}]'])
def test_exclude_file_of_any_shape(box,tmp_path,body):
    f=tmp_path/"x.json"; f.write_text(body); out=box("bulk.send",*SEND,"--to","a@example.com,b@example.com","--cc","b@example.com","--exclude-file",f)
    assert out["data"]["submitted"]==1 and any("cc/bcc" in w for w in out["warnings"])

def test_blank_mail_column_is_nobody(box,tmp_path):
    f=tmp_path/"l.csv"; f.write_text("이름,이메일,추천인 이메일\n박,,ref@example.com\n김,kim@example.com,ref@example.com\n")
    out=box("bulk.send",*SEND,"--recipients-file",f); assert [x["to"] for x in box.fake.mails]==[["kim@example.com"]] and "skipped 1" in " ".join(out["warnings"])

def test_partly_verified_domain_can_send(box):
    box("domains.add","--domain","example.com","--receiving"); x=box.fake.domains[0]; x["status"]="partially_verified"
    assert not box("sender.readiness","--from","a@example.com")["data"]["ready"]
    for y in x["records"][:3]: y["status"]="verified"
    assert box("sender.readiness","--from","a@example.com")["data"]["ready"] and box("domains.add","--domain","example.com")["data"]["ready"]

def test_exclusion_list(box,tmp_path):
    many=[f"p{n}@example.com" for n in range(150)]
    assert box("suppressions.add","--to",json.dumps(many))["data"]=={"asked":150,"added":150}
    assert box("suppressions.list")["data"]["count"]==150 and box("suppressions.list","--origin","bounce")["data"]["count"]==0
    assert box("suppressions.remove","--to","p1@example.com")["data"]["removed"]==1
    box("suppressions.list","--out-file",tmp_path/"s.csv"); assert len((tmp_path/"s.csv").read_text().splitlines())==150

def test_read_and_answer_in_the_thread(box,tmp_path):
    box.fake.received.append({"id":"r1","from":"Kim <kim@example.com>","to":["help@reply.example.com"],"cc":[],"bcc":[],"reply_to":[],"subject":"환불 문의","message_id":"<m1@example.com>","created_at":"2026-12-29T01:00:00Z","html":"<style>p{}</style><p>안녕하세요</p><p>환불 &amp; 교환</p>","text":None,"headers":{"references":"<m0@example.com>"},"attachments":[{"id":"f1","filename":"../../a.pdf","content_type":"application/pdf","size":9,"download_url":box.url+"/file/f1"}]})
    assert box("inbox.list")["data"]["mails"][0]["attachments"]==1
    got=box("inbox.get","--id","r1","--out-dir",tmp_path/"in")["data"]; assert got["text"]=="안녕하세요\n환불 & 교환" and len(got["files"])==3
    assert all(Path(x).parent==tmp_path/"in" for x in got["files"])
    out=box("inbox.reply","--id","r1","--from","a@resend.dev","--text","네"); assert out["ok"] and out["command"]=="inbox.reply"
    sent=next(x for x in box.fake.calls if x[:2]==("POST","/emails"))[2]
    assert sent["to"]==["Kim <kim@example.com>"] and sent["subject"]=="Re: 환불 문의" and sent["headers"]=={"In-Reply-To":"<m1@example.com>","References":"<m0@example.com> <m1@example.com>"}

def test_any_other_call(box,tmp_path):
    assert box("api.request","--path","/contacts","--body",'{"email":"a@example.com"}')["ok"] and len(box("api.request","--path","/contacts")["data"]["data"])==1
    out=box("api.request","--path","/webhooks","--body","{}","--out-file",tmp_path/"w.json"); assert "whsec" not in json.dumps(out) and "whsec" in (tmp_path/"w.json").read_text()
    assert "whsec" not in json.dumps(box("api.request","--path","/webhooks","--body","{}")) and not box("api.request","--path","contacts")["ok"]

def test_a_sending_only_key_is_connected(box):
    box.fake.kind="sending"; out=box("verify"); assert out["ok"] and out["data"]["key_permission"]=="sending_only" and out["warnings"]
    assert box("send",*SEND,"--to","kim@example.com")["ok"] and box("emails.report")["error"]["code"]=="sending_only_key"
