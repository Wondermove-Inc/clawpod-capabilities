"""The mail kit of the skill: what an agent plausibly writes must come out whole in both parts."""
import json, re, sys
from pathlib import Path

sys.dont_write_bytecode=True; sys.path.insert(0,str(Path(__file__).parents[3]/"skills/resend-email/kit"))
import mailkit
from mailkit import Mail

def test_marks_links_and_odd_values():
    m=Mail("clean").text("**[신청](https://x.com/?a=1&b={{번호}})** <b>",None).facts({"비고":None}).table(["가","나","다"],[["A",None],["B",1,"2원"]],total="3원").progress(["하나","둘"],at=0)
    page,text=m.html(),m.plain()
    assert '<b style="font-weight:700"><a href="https://x.com/?a=1&amp;b={{번호}}"' in page and "**" not in page and "&lt;b&gt;" in page and "None" not in page+text
    assert "A / - / -" in text and "합계 / 3원" in text and "하나 (1/2)" in text
    assert "02-000-0000 (" not in Mail().text("[02-000-0000](tel:020000000)").plain()

def test_same_script_same_mail_and_calendar():
    make=lambda: Mail("bold",sender="A").event("모임","2027-01-21T14:00:00-05:00",place="홀",address="서울, 중구")
    a,b=make(),make(); assert a.files==b.files
    ics=a.files["invite.ics"].replace("\r\n ",""); assert "DTSTART:20270121T190000Z" in ics and "SUMMARY:모임" in ics and "홀\\, 서울\\, 중구" in ics and all(len(x.encode())<=75 for x in a.files["invite.ics"].split("\r\n"))
    assert "1월 22일(금) 04:00~05:00" in a.html()
    day=Mail().event("휴무","2027-01-11","2027-01-24"); assert "DTEND;VALUE=DATE:20270125" in day.files["invite.ics"] and "1월 11일(월) ~ 2027년 1월 24일(일)" in day.plain()

def test_pictures_and_attachments_from_where_the_script_runs(tmp_path,monkeypatch,capsys):
    monkeypatch.chdir(tmp_path); (tmp_path/"a.png").write_bytes(b"x"); m=Mail("clean",logo="a.png",subject="S").picture("a.png").picture("https://x.com/b.png").attach("a.png")
    m.event("e","2027-01-21 14:00"); m.footer("A",unsubscribe="mailto:a@example.com"); m.save("out",from_="a@example.com",to=[{"email":"b@example.com"}])
    send=json.loads((tmp_path/"out/send.json").read_text()); assert (tmp_path/"out/mail.html").read_text().count(f'src="{tmp_path}/a.png"')==2
    assert [Path(x["path"]).is_file() for x in json.loads(send["attachments"])]==[True,True] and json.loads(send["headers"])=={"List-Unsubscribe":"<mailto:a@example.com>"} and json.loads(send["to"])[0]["email"]=="b@example.com"
    Mail().table(["a","b","c","d"],[["1","2","3","4"]]*200).save("long"); assert "Gmail" in capsys.readouterr().out

def test_every_look_reads_on_every_brand():
    for brand in ("#ffe600","#000000","#ff0000","#7fd1ae","#0f6b5c","#ffffff"):
        for look in mailkit.LOOKS:
            m=Mail(look,brand=brand); assert mailkit.contrast(m.accent,"#ffffff")>=4.5 and mailkit.contrast(m.on_tint,m.tint)>=4.5 and mailkit.contrast(m.on,m.fill)>=3.4
