"""The skill's templates, checked without a Google account: every request body against Google's public discovery schemas
(fixtures/google_discovery.json, trimmed to names, types and enums), every index by replaying the batch, every documented
call through the harness with a mock transport."""
from __future__ import annotations
import importlib.util,json,os,re,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
SKILL=ROOT.parents[1]/"skills"/"google-workspace"
SCRIPTS=SKILL/"scripts"
sys.path.insert(0,str(ROOT))
from google_workspace_core import core
from google_workspace_core.transport import ScriptedTransport
CREATED=ROOT/"tests"/"fixtures"/"slides_created.json"
DISCOVERY=json.loads((ROOT/"tests"/"fixtures"/"google_discovery.json").read_text())

def load(name):
 with patch.object(sys,"path",[str(SCRIPTS),*sys.path]):
  spec=importlib.util.spec_from_file_location("gw_"+name,SCRIPTS/f"{name}.py");module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
gkit,gdocs,gmail,gcal,merge,preview=(load(n) for n in ("gkit","gdocs","gmail","gcal","merge","preview"))

def check(value,schema,api,path,out):
 if "$ref" in schema:schema=DISCOVERY[api]["schemas"][schema["$ref"]]
 kind=schema.get("type")
 if kind=="object":
  if not isinstance(value,dict):out.append(f"{path}: not an object");return
  for k,v in value.items():
   sub=schema.get("properties",{}).get(k) or schema.get("additionalProperties")
   if sub is None:out.append(f"{path}.{k}: unknown field")
   elif sub.get("readOnly"):out.append(f"{path}.{k}: read-only")
   else:check(v,sub,api,f"{path}.{k}",out)
 elif kind=="array":
  if not isinstance(value,list):out.append(f"{path}: not an array");return
  for i,v in enumerate(value):check(v,schema["items"],api,f"{path}[{i}]",out)
 elif kind and not {"string":lambda v:isinstance(v,str),"boolean":lambda v:isinstance(v,bool),"integer":lambda v:isinstance(v,int) and not isinstance(v,bool),"number":lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)}.get(kind,lambda v:True)(value):out.append(f"{path}: {value!r} is not {kind}")
 if schema.get("enum") and value not in schema["enum"]:out.append(f"{path}: {value} is not in the enum")

class Any(ScriptedTransport):
 """Answers every request, so an example fails only when the harness rejects it."""
 def __init__(self,path):self.requests=[]
 def request(self,method,url,headers=None,query=None,body=None,timeout=30):
  self.requests.append({"method":method,"url":url,"query":query,"body":body})
  if "alt" in (query or {}) or url.endswith("/export"):return 200,{"Content-Type":"application/pdf"},b"%PDF"
  return 200,{"Location":"https://www.googleapis.com/upload/x"},{"id":"x"}

class Templates(unittest.TestCase):
 def setUp(self):
  self.dir=tempfile.TemporaryDirectory();self.addCleanup(self.dir.cleanup);self.out=Path(self.dir.name)
 def script(self,*args):
  r=subprocess.run([sys.executable,*map(str,args)],capture_output=True,text=True,env={**os.environ,"PYTHONIOENCODING":"utf-8","PYTHONDONTWRITEBYTECODE":"1"})
  self.assertEqual(r.returncode,0,r.stdout+r.stderr);self.assertNotIn("!",r.stderr,r.stderr);return r.stdout
 def valid(self,body,api,name):
  out=[];check(body,{"$ref":name},api,name,out);self.assertEqual(out[:5],[])
 def body(self,name):return json.loads((self.out/name).read_text(encoding="utf-8"))
 def harness(self,command,payload):
  with patch.dict(os.environ,{"GOOGLE_WORKSPACE_MOCK_HTTP":"x","GOOGLE_WORKSPACE_STATE_FILE":str(self.out/"state.json")}),patch.object(core,"ScriptedTransport",Any):return core.run(command,{"account":"a",**payload})

 def test_docs(self):
  names=sorted(p.stem for p in (SCRIPTS/"docs").glob("*.py"));self.assertGreaterEqual(len(names),10)
  for name in names:
   with self.subTest(name):
    self.script(SCRIPTS/"docs"/f"{name}.py",self.out);body=self.body(f"{name}.json");self.valid(body,"docs","BatchUpdateDocumentRequest")
    text=preview.DocSim().run(body["requests"]).text()
    self.assertNotIn("**",text);self.assertNotIn("[[",text)
    ok,code=self.harness("docs.documents.batchUpdate",{"params":{"documentId":"d"},"inputPath":str(self.out/f"{name}.json")});self.assertEqual(code,0,ok)

 def test_docs_indices_cover_emoji_nested_lists_chips_and_adjacent_tables(self):
  d=gdocs.Doc("t");d.table(["가","😀"],[["**굵게** 뒤","<2027-01-04> 🙂 끝"]]);d.table(["a"],[["b"]]);d.bullets(["😀 **하나**",["둘",["**셋**"]],"넷"]);d.table(["x"],[["[글](https://a.b)"]]);d.p("@[한지민](han@example.com) [[완료]] **끝**")
  sim=preview.DocSim().run(d.requests());bold="".join(x["c"] for x in sim.items if x["k"]=="c" and x["s"].get("bold"))
  for word in ("굵게","하나","셋","끝"):self.assertIn(word,bold)
  self.assertNotIn("뒤",bold);self.assertNotIn("\t",sim.text())
  self.assertEqual([p["b"][1] for p in sim.items if p["k"]=="nl" and p.get("b")],[0,1,2,0])
  plain=gdocs.Doc("t",plain=True);plain.h1("제목");plain.p("<2027-01-04> [[완료]]");req=plain.requests();self.assertIn("1월 4일 완료",preview.DocSim().run(req).text())
  self.assertFalse({next(iter(r)) for r in req}&{"updateNamedStyle","insertDate","insertDropdown","createDropdownDefinition","insertPerson"})
  self.assertIn(14,[r["updateTextStyle"]["textStyle"].get("fontSize",{}).get("magnitude") for r in req if "updateTextStyle" in r])  # the heading's own format moved into the paragraph
  odd=gdocs.Doc("t");odd.choices("결재",[("승인","good")]);odd.p("[[없는 값]] <2027-13-45> **굵게 [[승인]] 끝** [글](https://a.b/c_(d))");odd.table(["가","나"],[["x",None],["y"]]);odd.kpis([]);odd.callout([]);odd.page_break();odd.table(["빈칸"],[[""]])
  sim=preview.DocSim().run(odd.requests());self.assertIn("없는 값 2027-13-45 굵게 승인 끝 글",sim.text());self.assertNotIn("None",sim.text());self.valid({"requests":odd.requests()},"docs","BatchUpdateDocumentRequest")
  self.assertEqual(odd.blocks[-1]["align"],"l");self.assertFalse([x for x in odd.requests() if "createDropdownDefinition" in x])

 def test_sheets(self):
  names=sorted(p.stem for p in (SCRIPTS/"sheets").glob("*.py"));self.assertGreaterEqual(len(names),8)
  for name in names:
   with self.subTest(name):
    self.script(SCRIPTS/"sheets"/f"{name}.py",self.out);body,create=self.body(f"{name}.json"),self.body(f"{name}.create.json")
    self.valid(body,"sheets","BatchUpdateSpreadsheetRequest");self.valid(create,"sheets","Spreadsheet")
    preview.SheetSim(create).run(body["requests"])
    for command,payload in (("sheets.spreadsheets.create",{"inputPath":str(self.out/f"{name}.create.json")}),("sheets.spreadsheets.batchUpdate",{"params":{"spreadsheetId":"s"},"inputPath":str(self.out/f"{name}.json")})):
     ok,code=self.harness(command,payload);self.assertEqual(code,0,ok)

 def test_slides_with_notes(self):
  for path in sorted((SCRIPTS/"slides").glob("*.py")):
   with self.subTest(path.stem):
    self.assertIn("slides.presentations.create",self.script(path,self.out))
    self.script(path,self.out,CREATED);body=self.body(f"{path.stem}_deck.json");self.valid(body,"slides","BatchUpdatePresentationRequest")
    sim=preview.SlideSim(json.loads(CREATED.read_text())).run(body["requests"]);self.assertGreaterEqual(len(sim.slides),6)
    got=self.out/"got.json";got.write_text(json.dumps({"slides":[{"objectId":s["id"],"slideProperties":{"notesPage":{"notesProperties":{"speakerNotesObjectId":"n_"+s["id"]}}}} for s in sim.slides]}))
    self.script(path,self.out,CREATED,got);self.valid(self.body(f"{path.stem}_deck.notes.json"),"slides","BatchUpdatePresentationRequest")

 def test_fallbacks_without_layout_edits_or_typed_tables(self):
  gslides,gsheets=load("gslides"),load("gsheets");created=json.loads(CREATED.read_text())
  deck=gslides.Deck("t",created=str(CREATED),master=False);deck.slide("제목은 주장입니다");req=deck.requests();self.valid({"requests":req},"slides","BatchUpdatePresentationRequest")
  self.assertFalse([r for r in req if next(iter(r.values())).get("objectId","").startswith("p6")]);title=preview.SlideSim(created).run(req).slides[0]["items"][0];self.assertEqual((round(title["y"]),round(title["x"],1)),(40,32.8))
  self.assertNotIn("createLine",json.dumps(req));plain=gslides.Deck("t",created=str(CREATED),plain=True);plain.slide("제목");self.assertNotIn("themeColor",json.dumps(plain.requests()));self.valid({"requests":plain.requests()},"slides","BatchUpdatePresentationRequest")
  for flag,gone in (("--plain","updateNamedStyle"),("--no-styles","updateNamedStyle"),("--no-chips","insertDate")):
   self.script(SCRIPTS/"docs"/"minutes.py",self.out,flag);self.assertNotIn(gone,json.dumps(self.body("minutes.json")))
  self.script(SCRIPTS/"sheets"/"budget.py",self.out,"--plain");text=json.dumps(self.body("budget.json"));self.assertFalse(any(x in text for x in ("addTable","customUiMode","spreadsheetTheme")))
  book=gsheets.Book("t",tables=False);sheet=book.sheet("가",cols=[100],rows=20);sheet.grid("A1",["이름"],[["나"]],name="표");self.assertNotIn("addTable",json.dumps(book.requests()))

 def test_slides_with_awkward_numbers_and_overlaps(self):
  import contextlib,io
  gslides=load("gslides");d=gslides.Deck("t",created=str(CREATED));p=d.slide("막대")
  p.columns(40,104,300,200,[("가",0),("나",-50),("다",533),("라",None)],title="t");p.bars(380,104,300,[("가",0),("나",-3),("다",None)]);p.stats(330,[("이름","-1,234,567,890원","설명")]);p.table(40,104,300,["a","b"],[["x",None],["y"]])
  sim=preview.SlideSim(json.loads(CREATED.read_text())).run(d.requests());self.assertTrue(all(o["h"]>0 and o["y"]>=0 for o in sim.slides[0]["items"] if o["k"]=="shape"))
  zero=d.slide("모두 0");zero.columns(40,104,300,200,[("가",0)]);zero.bars(380,104,300,[("가",0)])
  err=io.StringIO()
  with contextlib.redirect_stderr(err),contextlib.redirect_stdout(io.StringIO()):d.save(self.out,"x")
  self.assertIn("slide01: 겹칩니다",err.getvalue())

 def test_sheet_templates_follow_their_lists(self):
  cases={"project_tracker":[(r'STAGES = \[.*?\]','STAGES = ["기획", "섭외", "홍보", "준비", "당일", "정리"]'),(r'PEOPLE = \[.*?\]','PEOPLE = ["박서연", "이도현", "정우성", "한지민", "최은호", "남궁민수", "황보선우"]'),(r'D\(12, 14\), D\(12, 31\)','None, D(12, 31)')],"kpi_dashboard":[(r'ORG, CH = .*','ORG, CH = "가", ["자사몰", "오픈마켓", "매장", "도매", "해외"]'),(r'BASE = \{.*?\}','BASE = {k: (100, 1.0, 40) for k in CH}')]}
  for name,subs in cases.items():
   text=(SCRIPTS/"sheets"/f"{name}.py").read_text(encoding="utf-8")
   for a,b in subs:self.assertRegex(text,a);text=re.sub(a,lambda m:b,text,count=1)
   (self.out/f"{name}.py").write_text(text.replace("sys.path[:0] = [",f"sys.path[:0] = [{str(SCRIPTS)!r}, "),encoding="utf-8");self.script(self.out/f"{name}.py",self.out)
   sim=preview.SheetSim(self.body(f"{name}.create.json")).run(self.body(f"{name}.json")["requests"]);cells=[str(v) for s in sim.sheets.values() for v in s["v"].values()]
   for need in (("=설정!A10","=설정!C11") if name=="project_tracker" else ("=계산!F1",)):self.assertIn(need,cells,name)

 def test_mail(self):
  book=gmail.templates();self.assertGreaterEqual(len(book),24)
  for name,t in book.items():
   self.assertEqual(set(t["tones"]),{"정중","친근"},name)
   for tone,text in t["tones"].items():
    with self.subTest(name+tone):
     keys={m[2] for m in gmail.SLOT.finditer(t["subject"]+text)};data={k:"https://example.com/a" if "주소" in k and name!="signature" else [["가","나","다"]] if k=="할 일 표" else "값" for k in keys}
     filled,missing=gmail.fill(text,data);self.assertEqual(missing,[]);self.assertNotIn("{{",filled);self.assertNotIn("확인 필요",filled)
     empty,missing=gmail.fill(text,{});self.assertTrue(missing);self.assertNotIn("{{",empty);self.assertIn("〔확인 필요: ",empty)
     page,plain=gmail.render(filled),gmail.plain(filled);self.assertNotIn("**",page+plain);self.assertNotIn(" | ",plain)
     if name in ("out-of-office","signature"):continue
     ok,code=self.harness("gmail.messages.send",{"body":{"compose":{"to":["kim@example.com"],"subject":gmail.fill(t["subject"],data)[0],"html":page,"text":plain}}});self.assertEqual(code,0,ok)
  self.assertEqual([gmail.josa(w,"을","를") for w in ("자료","견적","5","A","Slack","Google","Meet","KTX","Kakao Talk")],["자료를","견적을","5를","A를","Slack을","Google을","Meet를","KTX를","Kakao Talk을(를)"])
  self.assertEqual([gmail.josa(w,"으로","로") for w in ("배송 지연","서울","전화","010-0000-0003","Google","14:00","14:30","50%","3kg")],["배송 지연으로","서울로","전화로","010-0000-0003으로","Google로","14:00로","14:30으로","50%로","3kg으로"]);self.assertEqual(gmail.josa("월요일","이에요","예요"),"월요일이에요")
  self.assertEqual(gmail.fill("{{가}}님, {{나}}",{"가":"여러분","나":"2027-01-04"})[0],"여러분, 1월 4일(월)");self.assertIn("- 공지 | 올리기 (담당: 이준호)",gmail.plain(gmail.fill("| 할 일 | 담당 |\n{{표}}",{"표":[["공지 | 올리기","이준호"]]})[0]))

 def test_mail_command_writes_files_and_names_what_is_unknown(self):
  data=self.out/"d.json";data.write_text(json.dumps({"받는 사람":"김도윤","보내는 사람":"박서연"},ensure_ascii=False))
  said=self.script(SCRIPTS/"gmail.py","build","quote-send","--data",data,"--out",self.out/"m.json");self.assertTrue(said.startswith("! 아직 모르는 것"),said);self.assertIn("품목, 합계",said);self.assertIn("받는 사람이 비어",said);self.assertIn("--attach가 없습니다",said);self.assertNotIn("gmail.messages.send",said);self.assertIn("gmail.drafts.create",said);self.assertIn("〔확인 필요: 품목〕",self.body("m.json")["compose"]["text"])
  self.assertTrue((self.out/"m.html").exists())
  self.script(SCRIPTS/"gmail.py","build","out-of-office","--data",data,"--out",self.out/"v.json");self.valid(self.body("v.json"),"gmail","VacationSettings");self.assertIs(self.body("v.json")["enableAutoReply"],False)
  data.write_text(json.dumps({"소속":"온아침상사","보내는 사람":"박서연","시작일":"2027-01-01","종료일":"2027-01-04","돌아오는 날":"2027-01-05","급한 일 1":"주문","대신할 사람 1":"한지민"},ensure_ascii=False))
  said=self.script(SCRIPTS/"gmail.py","build","out-of-office","--data",data,"--out",self.out/"v.json");self.assertIs(self.body("v.json")["enableAutoReply"],True);self.assertIn('\\"startTime\\": \\"1798729200000\\", \\"endTime\\": \\"1799074800000\\"',said)

 def test_calendar(self):
  base={"날짜":"2027-01-04","시작":"10:00","분":40,"일수":2,"이름":"회의","직무":"매니저","장소":"3층","가는 편":"KTX","오는 편":"KTX","분기 마지막 날":"2027-03-31","참석":["kim@example.com"],"회의실":"r@resource.calendar.google.com","마일스톤":[["확정","2027-01-08"],["전환","2027-04-05"]]}
  for name in gcal.SETS:
   with self.subTest(name):
    events,missing=gcal.build(name,base);self.assertEqual(missing,[]);path=self.out/"e.json";path.write_text(json.dumps(events))
    for e in events:self.valid(e,"calendar","Event")
    ok,code=self.harness("calendar.events.insert",{"params":{"calendarId":"primary","sendUpdates":"all","conferenceDataVersion":1},"inputPath":str(path)});self.assertEqual((code,ok["data"]["succeeded"]),(0,len(events)),ok)
  week=gcal.build("weekly-meeting",{**base,"끝":"2027-03-31"})[0][0];self.assertEqual(week["recurrence"],["RRULE:FREQ=WEEKLY;UNTIL=20270331T145959Z;BYDAY=MO","EXDATE;TZID=Asia/Seoul:20270208T100000,20270301T100000"])
  self.assertEqual(gcal.build("weekly-meeting",{**base,"날짜":"2027-02-08"})[0][0]["start"]["dateTime"][:10],"2027-02-15")
  self.assertEqual(gcal.build("quarter-review",{**base,"분기 마지막 날":"2026-12-31"})[0][0]["start"]["dateTime"][:10],"2027-01-04")
  again=[e["id"] for e in gcal.build("event-day",{**base,"참석":["other@example.com"]})[0]];self.assertEqual(again,[e["id"] for e in gcal.build("event-day",base)[0]]);self.assertEqual(len(set(again)),len(again));self.assertTrue(all(re.fullmatch("[a-v0-9]{5,1024}",i) for i in again))
  self.assertNotEqual(again,[e["id"] for e in gcal.build("event-day",{**base,"번호":2})[0]])
  marks=gcal.build("milestones",base)[0];self.assertFalse([e for e in marks if "attendees" in e]);self.assertEqual([o["minutes"]%1440 for o in marks[0]["reminders"]["overrides"]],[900,900])
  self.assertEqual([gcal.read_time(x) for x in ("9:30","14시","오후 2시 30분","오전 12시")],["09:30","14:00","14:30","00:00"])
  for wrong in ({"날짜":"2027-02-30"},{"시작":"점심"}):
   with self.assertRaises(SystemExit):gcal.build("meeting",{**base,**wrong})
  days=[e["start"]["dateTime"][:10] for e in gcal.build("onboarding-30",{**base,"휴일":["2027-01-08"]})[0]];self.assertEqual(days[:3],["2027-01-04","2027-01-04","2027-01-11"])

 def test_calendar_command_says_what_it_leaves_behind(self):
  data,out=self.out/"d.json",self.out/"e.json";run=lambda name,**d:(data.write_text(json.dumps(d,ensure_ascii=False)),subprocess.run([sys.executable,str(SCRIPTS/"gcal.py"),"build",name,"--data",str(data),"--out",str(out)],capture_output=True,text=True))[1]
  first=run("weekly-meeting",**{"날짜":"2027-02-01","시작":"10:00","분":30,"이름":"주간","끝":"2027-03-05"});self.assertIn("쉬는 날 빼고: 2/8, 3/1",first.stdout);old=json.loads(out.read_text())[0]["id"]
  self.assertEqual(first.stderr,"");moved=run("weekly-meeting",**{"날짜":"2027-02-01","시작":"11:00","분":30,"이름":"주간","끝":"2027-03-05"});self.assertIn(old,moved.stderr)
  self.assertIn("지울 때까지 반복",run("focus-time",**{"날짜":"2027-02-01","시작":"10:00","분":30}).stderr)
  once=run("focus-time",**{"날짜":"2027-02-01","시작":"10:00","분":30,"반복":False});self.assertNotIn("recurrence",json.loads(out.read_text())[0]);self.assertNotIn("지울 때까지",once.stderr)

 def test_mail_command_lists_particles_it_could_not_choose(self):
  data=self.out/"d.json";data.write_text(json.dumps({"문제":"Kakao Talk","연락처":"02-000-0001"},ensure_ascii=False));said=self.script(SCRIPTS/"gmail.py","build","apology","--data",data,"--out",self.out/"m.json")
  self.assertIn("! 조사를 골라 고쳐 주세요: Kakao Talk(으)로",said)

 def test_live_check_files(self):
  folder=self.out/"live";first=self.script(SCRIPTS/"live_check.py",folder,"me@example.com");self.assertEqual(first,self.script(SCRIPTS/"live_check.py",folder,"me@example.com"))
  body=lambda n:json.loads((folder/n).read_text(encoding="utf-8"))
  for name in ("live_doc.json","live_form.json"):self.valid(body(name),"docs","BatchUpdateDocumentRequest");preview.DocSim().run(body(name)["requests"])
  self.valid(body("live_sheet.json"),"sheets","BatchUpdateSpreadsheetRequest");self.valid(body("live_sheet.create.json"),"sheets","Spreadsheet");preview.SheetSim(body("live_sheet.create.json")).run(body("live_sheet.json")["requests"])
  self.assertIn("insertPerson",json.dumps(body("live_doc.json")));self.assertIn("addChart",json.dumps(body("live_sheet.json")))
  events={n:body(f"live_{n}.json")[0] for n in ("meet","repeat","focus","away")}
  for name,event in events.items():self.valid(event,"calendar","Event");self.assertNotIn("attendees",event);self.assertIn(event["id"],first);self.assertEqual("recurrence" in event,name=="repeat")
  self.assertIn("EXDATE",events["repeat"]["recurrence"][1]);self.assertIn("UNTIL",events["repeat"]["recurrence"][0]);self.assertEqual((events["focus"]["eventType"],events["away"]["eventType"]),("focusTime","outOfOffice"))
  self.script(SCRIPTS/"live_check.py",folder,"me@example.com",CREATED,"SHEET");deck=body("live_deck.json");self.valid(deck,"slides","BatchUpdatePresentationRequest");self.assertIn("createSheetsChart",json.dumps(deck))
  got=folder/"got.json";got.write_text(json.dumps({"slides":[{"objectId":f"slide0{i}","slideProperties":{"notesPage":{"notesProperties":{"speakerNotesObjectId":f"n{i}"}}}} for i in (1,2)]}))
  self.script(SCRIPTS/"live_check.py",folder,"me@example.com",CREATED,"SHEET",got);self.assertEqual(len(body("live_deck.notes.json")["requests"]),2)
  sent=[body(f"live_{n}.json")["compose"]["to"] for n in ("mail","draft")];self.assertEqual(sent,[["me@example.com"]]*2)

 def test_free_slots(self):
  busy=lambda a,b:{"start":f"2027-01-04T{a}:00Z","end":f"2027-01-04T{b}:00Z"}  # 09:00 KST is 00:00Z
  doc={"timeMin":"2027-01-03T15:00:00Z","timeMax":"2027-01-05T15:00:00Z","calendars":{"a":{"busy":[busy("00:00","02:00")]},"b":{"busy":[busy("04:00","08:00")]},"c":{"errors":[{"reason":"notFound"}]}}}
  picks,blind=gcal.slots(doc,30,["09:30","17:30"],3);self.assertEqual(blind,["c"])
  self.assertIn("2027-01-04T11:00:00+09:00",[p[0].isoformat() for p in picks]);self.assertEqual({p[0].date().isoformat() for p in picks},{"2027-01-04","2027-01-05"})
  self.assertTrue(all(not(p[0].hour==12) for p in picks))
  empty={"data":{"resource":{"timeMin":"2027-02-07T15:00:00Z","timeMax":"2027-02-11T15:00:00Z","calendars":{"a":{"busy":[]}}}}}
  self.assertEqual({p[0].day for p in gcal.slots(empty,30,["09:30","17:30"],5,off=gcal.holidays(["2027-02-10"]))[0]},{11})

 def doc_json(self,sim):
  """What documents.get returns for the simulated body: enough structure for merge.py."""
  items,i=sim.items,1
  def flow(stop):
   nonlocal i
   content,start=[],i
   while i<len(items) and items[i]["k"] not in stop:
    if items[i]["k"]=="table":
     at=i;i+=1;rows=[]
     while items[i]["k"]=="row":
      r0=i;i+=1;cells=[]
      while items[i]["k"]=="cell":i+=1;cells.append({"content":flow(("cell","row","tend"))})
      rows.append({"startIndex":r0,"endIndex":i,"tableCells":cells})
     i+=1;content.append({"startIndex":at,"endIndex":i,"table":{"tableRows":rows}});start=i;continue
    if items[i]["k"]=="nl":
     content.append({"startIndex":start,"endIndex":i+1,"paragraph":{"elements":[{"startIndex":start,"endIndex":i+1,"textRun":{"content":"".join(x["c"] for x in items[start:i] if x["k"]=="c")+"\n"}}]}});start=i+1
    i+=1
   return content
  return {"documentId":"copy","body":{"content":flow(())}}

 def test_merge_docs_grows_rows_and_places_an_image(self):
  d=gdocs.Doc("양식");d.p("{{거래처}} 귀하 {{로고}}");d.table(["품목","수량"],[["{{품목.이름}}","{{품목.수량}}개"],["합계","{{합계}}"]]);d.p("담당 {{담당}}")
  sim=preview.DocSim().run(d.requests());got=self.doc_json(sim)
  data={"거래처":"누리로지스틱스","합계":"3","품목":[{"이름":"상자","수량":1},{"이름":"테이프","수량":2}],"로고":{"image":"https://example.com/a.png","width":80},"오타":"x"}
  kind,req,unknown,unused,_=merge.merge(got,data);self.assertEqual((kind,unknown,unused),("docs",["담당"],["오타"]));self.valid({"requests":req},"docs","BatchUpdateDocumentRequest")
  sim.do_insertInlineImage=lambda a:sim.items.insert(sim.at(a["location"]["index"]),{"k":"chip","s":{},"text":"[그림]","type":"image"})
  text=sim.run(req).text()
  self.assertIn("누리로지스틱스 귀하 [그림]",text);self.assertRegex(text,r"상자\n1개\n테이프\n2개\n합계\n3\n")

 def test_merge_docs_reports_what_it_could_not_fill(self):
  d=gdocs.Doc("양식");d.p("{{로고}}{{로고}} {{담당}} {{없음}}");d.table(["이름","역할"],[["{{사람.이름}}","{{사람.역할}}"]]);d.table(["이름"],[["{{손님.이름}}"]])
  sim=preview.DocSim().run(d.requests());got=self.doc_json(sim)
  line=got["body"]["content"][0]["paragraph"]["elements"];whole=line[0]["textRun"]["content"];line[:]=[{"startIndex":1,"endIndex":4,"textRun":{"content":whole[:3]}},{"startIndex":4,"endIndex":line[0]["endIndex"],"textRun":{"content":whole[3:]}}]  # a format change inside the first place
  kind,req,unknown,unused,notes=merge.merge(got,{"담당":None,"로고":{"image":"https://example.com/a.png"},"사람":[{"이름":"가"},{"이름":"나"}],"손님":[]})
  sim.do_insertInlineImage=lambda a:sim.items.insert(sim.at(a["location"]["index"]),{"k":"chip","s":{},"text":"[그림]","type":"image"});text=sim.run(req).text()
  self.assertTrue(text.startswith("[그림][그림] {{담당}} {{없음}}"),text);self.assertNotIn("None",text);self.assertNotIn("{{사람",text);self.assertNotIn("{{손님",text)
  self.assertEqual((unknown,unused),(["담당","없음"],[]));self.assertEqual(len(notes),2,notes)

 def test_merge_keeps_formulas_and_fixed_numbers_of_the_list_row(self):
  s=lambda v:{"userEnteredValue":{"stringValue":v}};n=lambda v:{"userEnteredValue":{"numberValue":v}};f=lambda v:{"userEnteredValue":{"formulaValue":v}}
  book={"spreadsheetId":"s","sheets":[{"properties":{"sheetId":7,"title":"견적"},"data":[{"rowData":[{"values":[s("{{제목}}")]},{"values":[s("{{줄.이름}}"),s("{{줄.수량}}"),n(1000),f("=B2*C2"),f("=SUM(B2:C2)")]},{"values":[s("합계"),{},{},f("=SUM(D2:D2)")]},{"values":[s("세금"),{},{},f("=D3*0.1")]}]}]},{"properties":{"sheetId":8,"title":"요약"},"data":[{"rowData":[{"values":[f("=견적!D3+SUM('견적'!D$2:D$2)")]}]}]}]}
  kind,req,unknown,_,notes=merge.merge(book,{"제목":"견적서","줄":[{"이름":"상자","수량":"1,200"},{"이름":"테이프","수량":3},{"이름":"끈"}]});self.valid({"requests":req},"sheets","BatchUpdateSpreadsheetRequest");self.assertEqual((unknown,notes),([],["빈칸으로 둔 값: 줄.수량"]))
  written=[(r["updateCells"]["start"]["sheetId"],r["updateCells"]["start"]["rowIndex"],r["updateCells"]["start"]["columnIndex"],r["updateCells"]["rows"]) for r in req if "updateCells" in r]
  self.assertEqual([w[:3] for w in written],[(7,1,0),(7,1,1),(7,4,3),(8,0,0)])  # never the price, the product or the row's own sum
  self.assertEqual(written[1][3][0]["values"][0]["userEnteredValue"],{"numberValue":1200});self.assertEqual(written[2][3][0]["values"][0]["userEnteredValue"]["formulaValue"],"=SUM(D2:D4)");self.assertEqual(written[3][3][0]["values"][0]["userEnteredValue"]["formulaValue"],"=견적!D5+SUM('견적'!D$2:D$4)")
  copy=next(r["copyPaste"] for r in req if "copyPaste" in r);self.assertEqual((copy["source"]["startRowIndex"],copy["destination"]["startRowIndex"],copy["destination"]["endRowIndex"]),(1,2,4))

 def test_merge_slides_and_sheets(self):
  cell=lambda s:{"text":{"textElements":[{"textRun":{"content":s+"\n"}}]}}
  deck={"presentationId":"p","slides":[{"objectId":"s","pageElements":[{"objectId":"tbl01","table":{"tableRows":[{"tableCells":[cell("이름")]},{"tableCells":[cell("{{사람.이름}}")]}]}}]}]}
  kind,req,unknown,_,_=merge.merge(deck,{"사람":[{"이름":"가"},{"이름":"나"},{"이름":"다"}]});self.assertEqual((kind,unknown),("slides",[]));self.valid({"requests":req},"slides","BatchUpdatePresentationRequest")
  self.assertEqual(req[0]["insertTableRows"]["number"],2);self.assertEqual([r["insertText"]["text"] for r in req[1:3]],["나","다"])
  book={"spreadsheetId":"s","sheets":[{"properties":{"sheetId":7},"data":[{"rowData":[{"values":[{"userEnteredValue":{"stringValue":"{{제목}}"}}]},{"values":[{"userEnteredValue":{"stringValue":"{{줄.금액}}"}},{"userEnteredValue":{"stringValue":"{{줄.금액}}원"}}]}]}]}]}
  kind,req,_,_,_=merge.merge(book,{"제목":"견적","줄":[{"금액":100},{"금액":200}]});self.assertEqual(kind,"sheets");self.valid({"requests":req},"sheets","BatchUpdateSpreadsheetRequest")
  self.assertEqual([r["updateCells"]["rows"][1]["values"][0] for r in req if "updateCells" in r],[{"userEnteredValue":{"numberValue":200}},{"userEnteredValue":{"stringValue":"200원"}}])

 def test_theme_text_contrast(self):
  def lum(h):
   v=[int(h[i:i+2],16)/255 for i in (1,3,5)];v=[x/12.92 if x<=.03928 else ((x+.055)/1.055)**2.4 for x in v];return .2126*v[0]+.7152*v[1]+.0722*v[2]
  ratio=lambda a,b:(max(lum(a),lum(b))+.05)/(min(lum(a),lum(b))+.05)
  for name,t in gkit.THEMES.items():
   for fg in ("ink","accent","muted"):
    for bg in ("#FFFFFF",t["soft"]):self.assertGreaterEqual(ratio(t[fg],bg),4.5,(name,fg,bg))
  for name,(fg,bg) in gkit.TONES.items():self.assertGreaterEqual(ratio(fg,bg),4.5,name)

 def test_every_documented_call_runs(self):
  manifest=json.loads((ROOT/"harness.json").read_text())["commands"];seen=0
  for doc in sorted([SKILL/"SKILL.md",*(SKILL/"references").glob("*.md")]):
   for block in re.findall(r"```text\n(.*?)```",doc.read_text(encoding="utf-8"),re.S):
    for line in filter(None,block.splitlines()):
     with self.subTest(doc.name+": "+line[:90]):
      command,raw=line.split("  ",1);self.assertIn(command,manifest);payload=json.loads(raw);entry=manifest[command];seen+=1
      self.assertLessEqual(set(payload),{a["arg"] for a in entry["argMap"]});self.assertLessEqual(set(entry["inputSchema"].get("required",[])),set(payload))
      for key in ("params","body"):
       if key in payload:self.assertIsInstance(payload[key],str);payload[key]=json.loads(payload[key])
      if "fields" in payload:payload["fields"]=[payload["fields"]]
      for key in ("inputPath","outputPath","transferRoot"):
       if key in payload:payload[key]=payload[key].replace("/workspace/out",str(self.out)).replace("/workspace/skills/google-workspace",str(SKILL))
      if "outputPath" in payload:Path(payload["outputPath"]).unlink(missing_ok=True)
      (self.out/"live").mkdir(exist_ok=True)
      if payload.get("inputPath","").startswith(str(self.out)):Path(payload["inputPath"]).write_text(json.dumps(self.stub(command)))
      out,code=self.harness(entry["baseArgv"][0],payload);self.assertEqual(code,0,out)
      self.assertNotIn("OUTPUT_NOT_SAVED",[w["code"] for w in out["warnings"]])
  self.assertGreater(seen,60)
 def stub(self,command):
  event={"summary":"회의","start":{"date":"2027-01-04"},"end":{"date":"2027-01-05"}}
  return {"gmail":{"enableAutoReply":True} if command.endswith("settings.update") else {"signature":"<b>박서연</b>"} if "send-as" in command else {"compose":{"to":["kim@example.com"],"subject":"회의","text":"본문"}},"calendar":[event],"sheets":{"properties":{"title":"표"}} if command.endswith("create") else {"requests":[{"deleteSheet":{"sheetId":1}}]}}.get(command.split(".")[0],{"requests":[{"insertText":{"text":"x"}}]})

 def test_links_and_files_named_in_the_skill_exist(self):
  for doc in [SKILL/"SKILL.md",*(SKILL/"references").glob("*.md")]:
   text=doc.read_text(encoding="utf-8")
   for link in re.findall(r"\]\((?!https?:)([^)#\s]+)",text):
    if re.search(r"[가-힣<@]",link):continue
    self.assertTrue((doc.parent/link).exists(),f"{doc.name}: {link}")
   for name in re.findall(r"`(?:scripts/)?((?:docs|sheets|slides)/\w+\.py)`",text):self.assertTrue((SCRIPTS/name).exists(),name)
  for name in ("docs","sheets","slides"):
   listed=set(re.findall(r"^\| `(\w+)\.py`",(SKILL/"references"/f"{name}.md").read_text(),re.M));self.assertEqual(listed,{p.stem for p in (SCRIPTS/name).glob("*.py")})
  mail=(SKILL/"references"/"mail.md").read_text();calendar=(SKILL/"references"/"calendar.md").read_text()
  for name in gmail.templates():self.assertIn(f"`{name}`",mail)
  for name in gcal.SETS:self.assertIn(f"`{name}`",calendar)

if __name__=="__main__":unittest.main()
