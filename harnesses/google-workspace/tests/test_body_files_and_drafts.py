"""Request bodies and results through files, calendar/vacation fields, draft envelopes (0.4.11)."""
from __future__ import annotations
import json,os,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from google_workspace_core import core
from google_workspace_core.transport import HTTPError,ScriptedTransport

SENT=[]
class Recording(ScriptedTransport):
 def request(self,method,url,**kw):
  result=super().request(method,url,**kw);SENT.append(self.requests[-1]);return result

class BodyFiles(unittest.TestCase):
 def setUp(self):
  self.dir=tempfile.TemporaryDirectory();self.addCleanup(self.dir.cleanup);self.root=Path(self.dir.name);SENT.clear()
 def file(self,name,value):
  p=self.root/name;p.write_text(value if isinstance(value,str) else json.dumps(value,ensure_ascii=False),encoding="utf-8");return str(p)
 def call(self,command,payload,responses):
  mock=self.file("mock.json",responses)
  with patch.dict(os.environ,{"GOOGLE_WORKSPACE_MOCK_HTTP":mock,"GOOGLE_WORKSPACE_STATE_FILE":str(self.root/"state.json")}),patch.object(core,"ScriptedTransport",Recording):return core.run(command,{"account":"work",**payload})

 def test_input_path_supplies_the_body_and_inline_keys_win(self):
  requests=[{"insertText":{"location":{"index":1},"text":"가"*50}} for _ in range(900)]
  path=self.file("body.json",{"requests":requests,"writeControl":{"requiredRevisionId":"old"}})
  self.assertGreater(Path(path).stat().st_size,131072)  # longer than one argv entry may be on Linux
  out,code=self.call("docs.documents.batchUpdate",{"params":{"documentId":"d"},"inputPath":path,"body":{"writeControl":{"requiredRevisionId":"new"}}},[{"body":{"documentId":"d"}}])
  self.assertEqual(code,0,out);self.assertEqual(len(SENT[0]["body"]["requests"]),900);self.assertEqual(SENT[0]["body"]["writeControl"],{"requiredRevisionId":"new"})

 def test_a_list_runs_once_per_item(self):
  events=[{"summary":s,"start":{"date":"2027-01-04"},"end":{"date":"2027-01-05"}} for s in ("첫 출근","1주 뒤 점검")]
  out,code=self.call("calendar.events.insert",{"params":{"calendarId":"primary","sendUpdates":"none"},"inputPath":self.file("events.json",events)},[{"body":{"id":"e1"}}])
  self.assertEqual(code,0,out);self.assertEqual(out["data"]["succeeded"],2);self.assertEqual([r["body"]["summary"] for r in SENT],["첫 출근","1주 뒤 점검"])

 def items(self,script):
  """One scripted answer per provider call across a whole list, whatever the number of transports."""
  answers=list(script)
  class Scripted(ScriptedTransport):
   def __init__(self,path):self.requests=[]
   def request(self,method,url,headers=None,query=None,body=None,timeout=30):
    SENT.append({"method":method,"url":url,"body":body});r=answers.pop(0) if answers else {"body":{"id":"x"}}
    if isinstance(r,Exception):raise r
    if "error" in r:raise HTTPError(r["status"],r["error"]["status"],r)
    return 200,{},r["body"]
  return patch.multiple(core,ScriptedTransport=Scripted)
 def run_list(self,command,payload,script):
  SENT.clear()
  with patch.dict(os.environ,{"GOOGLE_WORKSPACE_MOCK_HTTP":"x","GOOGLE_WORKSPACE_STATE_FILE":str(self.root/"state.json")}),self.items(script),patch("google_workspace_core.transport.time.sleep"):return core.run(command,{"account":"work",**payload})

 def test_a_list_can_be_run_again_without_doing_anything_twice(self):
  ok=lambda i:{"body":{"id":i}};bad={"status":400,"error":{"status":"INVALID_ARGUMENT","message":"Invalid To header"}};down={"status":503,"error":{"status":"UNAVAILABLE"}}
  mails=[{"compose":{"to":[f"{n}@example.com"],"subject":"안내","text":"본문"}} for n in "abcd"];path=self.file("mails.json",mails)
  out,code=self.run_list("gmail.messages.send",{"inputPath":path},[ok("1"),bad,down,TimeoutError("timed out")])
  self.assertEqual(code,9);self.assertEqual(len(SENT),4)  # no send is ever repeated by itself
  self.assertEqual([i["result"].get("error",{}).get("code") for i in out["data"]["items"]],[None,"PROVIDER_ERROR","AMBIGUOUS_COMMIT","AMBIGUOUS_COMMIT"])
  mails[1]["compose"]["to"]=["fixed@example.com"];self.file("mails.json",mails)
  out,code=self.run_list("gmail.messages.send",{"inputPath":path},[ok("2")]);items=out["data"]["items"]
  self.assertEqual(len(SENT),1);self.assertEqual(items[0]["result"]["warnings"][0]["code"],"ALREADY_DONE");self.assertEqual(items[0]["result"]["data"]["resource"]["id"],"1")
  self.assertEqual([i["ok"] for i in items],[True,True,False,False]);self.assertIn("earlier run",items[2]["result"]["error"]["message"])
  self.assertEqual(self.run_list("gmail.messages.send",{"body":mails[0]},[ok("3")])[1],0);self.assertEqual(len(SENT),1)  # alone it is sent again on purpose

 def test_a_repeated_list_says_so_and_a_new_key_repeats_it(self):
  mails=self.file("m.json",[{"compose":{"to":[f"{n}@example.com"],"subject":"안내","text":"본문"}} for n in "abc"]);send=lambda **more:self.run_list("gmail.messages.send",{"inputPath":mails,**more},[])
  first,_=send();self.assertEqual((first["data"]["succeeded"],first["data"]["skipped"],first["warnings"],len(SENT)),(3,0,[],3))
  again,code=send();self.assertEqual((code,again["data"]["succeeded"],again["data"]["skipped"],len(SENT)),(0,0,3,0))
  warning=again["warnings"][0];self.assertEqual(warning["code"],"LIST_ITEMS_SKIPPED");self.assertIn("3 of 3",warning["message"]);self.assertIn("idempotencyKey",warning["message"])
  for key,done in (("again-1",3),("again-1",0),("again-2",3)):
   out,code=send(idempotencyKey=key);self.assertEqual((code,out["data"]["succeeded"],len(SENT)),(0,done,done),key)

 def test_an_answer_that_breaks_off_is_ambiguous_not_a_crash(self):
  import http.client
  for error in (http.client.IncompleteRead(b"{"),http.client.BadStatusLine("")):
   mails=self.file("m.json",[{"compose":{"to":[f"{n}@example.com"],"subject":type(error).__name__,"text":"본문"}} for n in "ab"])
   out,code=self.run_list("gmail.messages.send",{"inputPath":mails},[error,{"body":{"id":"1"}}]);self.assertEqual((code,len(SENT)),(9,2))
   self.assertEqual(out["data"]["items"][0]["result"]["error"]["code"],"AMBIGUOUS_COMMIT");self.assertNotIn("run the same file again",out["error"]["remediation"]);self.assertIn("idempotencyKey",out["error"]["remediation"])
   out,_=self.run_list("gmail.messages.send",{"inputPath":mails},[]);self.assertEqual((len(SENT),out["data"]["skipped"],out["data"]["failed"]),(0,1,1))
   out,code=self.run_list("drive.files.get",{"params":{"fileId":"f"}},[error,{"body":{"id":"f"}}]);self.assertEqual((code,len(SENT)),(0,2))

 def test_an_event_that_is_already_there_tells_what_differs(self):
  event={"id":"abc123","summary":"회의","start":{"date":"2027-01-04"},"end":{"date":"2027-01-05"},"attendees":[{"email":"new@example.com"}]};there={"status":409,"error":{"status":"ALREADY_EXISTS"}}
  out,code=self.run_list("calendar.events.insert",{"params":{"calendarId":"primary","sendUpdates":"none"},"inputPath":self.file("e.json",[event])},[there,{"body":{"id":"abc123","summary":"회의","status":"confirmed","attendees":[{"email":"old@example.com"}]}}])
  self.assertEqual((code,out["data"]["skipped"],out["data"]["succeeded"]),(0,1,0));self.assertIn("번호",out["warnings"][0]["message"]);self.assertIn("attendees",out["data"]["items"][0]["result"]["warnings"][-1]["message"])

 def test_two_equal_items_of_one_list_both_run(self):
  event={"summary":"회의","start":{"date":"2027-01-04"},"end":{"date":"2027-01-05"}}
  out,code=self.run_list("calendar.events.insert",{"params":{"calendarId":"primary","sendUpdates":"none"},"inputPath":self.file("e.json",[event,event])},[]);self.assertEqual((code,len(SENT)),(0,2))

 def test_writes_that_may_double_are_not_retried_but_an_event_with_an_id_is(self):
  down={"status":503,"error":{"status":"UNAVAILABLE"}};event={"summary":"회의","start":{"date":"2027-01-04"},"end":{"date":"2027-01-05"}};params={"calendarId":"primary","sendUpdates":"none"}
  for command,payload in (("calendar.events.insert",{"params":params,"body":event}),("docs.documents.batchUpdate",{"params":{"documentId":"d"},"body":{"requests":[{"insertText":{}}]}}),("drive.permissions.create",{"params":{"fileId":"f"},"body":{"type":"user","role":"reader","emailAddress":"a@b.co"}})):
   out,code=self.run_list(command,payload,[down]);self.assertEqual((out["error"]["code"],len(SENT)),("AMBIGUOUS_COMMIT",1),command)
  limited={"status":429,"error":{"status":"RESOURCE_EXHAUSTED"}};out,code=self.run_list("calendar.events.insert",{"params":params,"body":event},[limited]);self.assertEqual((code,len(SENT)),(0,2))
  mine={**event,"id":"abc123"};there={"status":409,"error":{"status":"ALREADY_EXISTS"}}
  out,code=self.run_list("calendar.events.insert",{"params":params,"body":mine},[down,there,{"body":{"id":"abc123","status":"confirmed","hangoutLink":"https://meet"}}])
  self.assertEqual((code,len(SENT)),(0,3));self.assertEqual(out["warnings"][-1]["code"],"ALREADY_EXISTS");self.assertEqual(out["data"]["resource"]["hangoutLink"],"https://meet")
  out,code=self.run_list("calendar.events.insert",{"params":params,"body":mine},[there,{"body":{"id":"abc123","status":"cancelled"}}]);self.assertEqual(out["error"]["code"],"CONFLICT");self.assertIn("deleted",out["error"]["message"]);self.assertIn("번호",out["error"]["message"])

 def test_reads_survive_a_dropped_connection(self):
  out,code=self.run_list("drive.files.get",{"params":{"fileId":"f"}},[ConnectionResetError("reset"),{"body":{"id":"f"}}]);self.assertEqual((code,len(SENT)),(0,2))
  out,code=self.run_list("gmail.messages.send",{"body":{"compose":{"to":["a@b.co"],"subject":"s","text":"t"}}},[ConnectionRefusedError("refused")]*9);self.assertEqual(out["error"]["code"],"NETWORK_ERROR")

 def test_a_refused_kit_file_names_the_option_that_avoids_the_request(self):
  message=lambda i:{"status":400,"error":{"status":"INVALID_ARGUMENT","message":f"Invalid requests[{i}].x: not allowed"}}
  out,_=self.run_list("docs.documents.batchUpdate",{"params":{"documentId":"d"},"body":{"requests":[{"insertText":{}},{"updateNamedStyle":{}}]}},[message(1)]);self.assertIn("--no-styles",out["error"]["details"]["tryNext"]);self.assertIn("updateNamedStyle",out["error"]["details"]["request"])
  out,_=self.run_list("slides.presentations.batchUpdate",{"params":{"presentationId":"d"},"body":{"requests":[{"updateTextStyle":{"objectId":"p6_i0"}}]}},[message(0)]);self.assertIn("--no-master",out["error"]["details"]["tryNext"])
  out,_=self.run_list("docs.documents.batchUpdate",{"params":{"documentId":"d"},"body":{"requests":[{"insertText":{}}]}},[message(0)]);self.assertNotIn("tryNext",out["error"]["details"])

 def test_recurrence_with_time_zone_exceptions(self):
  event={"summary":"회의","start":{"dateTime":"2027-02-01T10:00:00+09:00"},"end":{"dateTime":"2027-02-01T11:00:00+09:00"},"recurrence":["RRULE:FREQ=WEEKLY","EXDATE;TZID=Asia/Seoul:20270208T100000"]}
  self.assertEqual(self.run_list("calendar.events.insert",{"params":{"calendarId":"primary","sendUpdates":"none"},"body":event},[])[1],0)

 def test_a_bad_file_is_named_and_uploads_keep_their_meaning(self):
  out,code=self.call("docs.documents.batchUpdate",{"params":{"documentId":"d"},"inputPath":self.file("x.json","not json")},[])
  self.assertEqual(code,2);self.assertIn("inputPath",out["error"]["message"])
  out,code=self.call("drive.files.upload",{"params":{"uploadType":"multipart"},"transferRoot":str(self.root),"inputPath":self.file("a.csv","이름,점수\n"),"body":{"name":"표","mimeType":"application/vnd.google-apps.spreadsheet"}},[{"body":{"id":"f"}}])
  self.assertEqual(code,0,out);self.assertEqual(SENT[-1]["body"],"[binary]")

 def test_output_path_saves_json_and_a_failed_save_keeps_the_result(self):
  target=str(self.root/"created.json");created={"presentationId":"p1","masters":[{"objectId":"m"}],"layouts":[]}
  out,code=self.call("slides.presentations.create",{"body":{"title":"덱"},"outputPath":target},[{"body":created}])
  self.assertEqual(code,0,out);self.assertEqual(json.loads(Path(target).read_text()),created);self.assertEqual(out["data"]["resource"],{"presentationId":"p1"})
  out,code=self.call("slides.presentations.create",{"body":{"title":"덱"},"outputPath":target},[{"body":created}])
  self.assertEqual(code,0,out);self.assertEqual(out["data"]["resource"],created);self.assertIn("OUTPUT_NOT_SAVED",[w["code"] for w in out["warnings"]])

 def test_google_error_sentence_is_returned(self):
  message="Invalid requests[3].updateTextStyle: Index 90 must be less than the end index of the referenced segment, 80."
  out,code=self.call("docs.documents.batchUpdate",{"params":{"documentId":"d"},"body":{"requests":[{"insertText":{}}]}},[{"status":400,"error":{"code":400,"message":message,"status":"INVALID_ARGUMENT"}}])
  self.assertNotEqual(code,0);self.assertEqual(out["error"]["details"]["providerMessage"],message)

 def test_calendar_event_fields_for_office_use(self):
  body={"summary":"집중 시간","start":{"dateTime":"2027-01-05T09:00:00+09:00"},"end":{"dateTime":"2027-01-05T11:00:00+09:00"},"eventType":"focusTime","focusTimeProperties":{"autoDeclineMode":"declineOnlyNewConflictingInvitations","chatStatus":"doNotDisturb"},"colorId":"8","reminders":{"useDefault":False,"overrides":[{"method":"popup","minutes":10}]},"attachments":[{"fileUrl":"https://docs.google.com/document/d/x","title":"안건"}],"guestsCanModify":True}
  out,code=self.call("calendar.events.insert",{"params":{"calendarId":"primary","sendUpdates":"none","supportsAttachments":True},"body":body},[{"body":{"id":"e"}}])
  self.assertEqual(code,0,out);self.assertEqual(SENT[0]["body"],body);self.assertIs(SENT[0]["query"]["supportsAttachments"],True)

 def test_vacation_reply_uses_googles_field_names(self):
  body={"enableAutoReply":True,"responseSubject":"[부재중]","responseBodyPlainText":"1월 4일에 확인합니다.","startTime":"1798729200000"}
  out,code=self.call("gmail.settings.update",{"params":{"kind":"vacation"},"body":body},[{"body":body}])
  self.assertEqual(code,0,out);self.assertTrue(SENT[0]["url"].endswith("/users/me/settings/vacation"));self.assertEqual((SENT[0]["method"],SENT[0]["body"]),("PUT",body))

 def test_drafts_wrap_the_message_and_send_by_id(self):
  out,code=self.call("gmail.drafts.create",{"body":{"compose":{"to":["kim@example.com"],"subject":"회의","text":"본문"},"threadId":"t1"}},[{"body":{"id":"dr1"}}])
  self.assertEqual(code,0,out);self.assertEqual(set(SENT[0]["body"]),{"message"});self.assertEqual(SENT[0]["body"]["message"]["threadId"],"t1");self.assertIn("raw",SENT[0]["body"]["message"])
  out,code=self.call("gmail.drafts.send",{"params":{"draftId":"dr1"}},[{"body":{"id":"m1"}}])
  self.assertEqual(code,0,out);self.assertTrue(SENT[1]["url"].endswith("/users/me/drafts/send"));self.assertEqual(SENT[1]["body"],{"id":"dr1"})

 def test_manifest_lets_the_body_come_from_a_file(self):
  commands=json.loads((ROOT/"harness.json").read_text())["commands"]
  for name in ("docs.documents.batch-update","sheets.spreadsheets.batch-update","slides.presentations.batch-update","gmail.messages.send","calendar.events.insert","sheets.spreadsheets.create"):
   self.assertNotIn("body",commands[name]["inputSchema"].get("required",[]),name);self.assertIn("inputPath",[a["arg"] for a in commands[name]["argMap"]])

if __name__=="__main__":unittest.main()
