"""api.request, api.run, retries and the 2026-12-01 contract against a loopback mock of Notion."""
import contextlib, importlib.util, io, json, os, sys, tempfile, threading, unittest, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
HERE=Path(__file__).parents[1]
spec=importlib.util.spec_from_file_location("notion_api",HERE/"notion.py");n=importlib.util.module_from_spec(spec);sys.modules["notion_api"]=n;spec.loader.exec_module(n)
RID="12345678-1234-1234-1234-1234567890ab"

class Mock(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def answer(self):
  raw=self.rfile.read(int(self.headers.get("Content-Length") or 0));url=urllib.parse.urlsplit(self.path)
  body=json.loads(raw) if raw and "json" in self.headers["Content-Type"] else raw
  self.server.seen.append((self.command,url.path.removeprefix("/v1"),urllib.parse.parse_qs(url.query),body,self.headers))
  reply=self.server.reply(self.command,url.path.removeprefix("/v1"),body,len(self.server.seen))
  if reply is None:self.close_connection=True;return # the answer never arrives
  status,obj,*headers=reply;out=json.dumps(obj).encode();self.send_response(status)
  for k,v in (headers[0] if headers else {}).items():self.send_header(k,v)
  self.send_header("Content-Length",str(len(out)));self.end_headers();self.wfile.write(out)
 do_GET=do_POST=do_PATCH=do_DELETE=answer

class Api(unittest.TestCase):
 def setUp(self):
  self.server=ThreadingHTTPServer(("127.0.0.1",0),Mock);self.server.seen=[];threading.Thread(target=self.server.serve_forever,args=(.01,),daemon=True).start()
  self.addCleanup(self.server.server_close);self.addCleanup(self.server.shutdown)
  d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name);self.slept=[]
  for p in (mock.patch.dict(os.environ,{"NOTION_TOKEN":"fixture-token-value"}),mock.patch.object(n.time,"sleep",self.slept.append)):p.start();self.addCleanup(p.stop)
  self.reply(lambda method,path,body,i:(200,{"object":"page","id":RID,"url":"https://notion.so/x"}))
 def reply(self,f):self.server.reply=f
 @property
 def seen(self):return self.server.seen
 def sent(self):return [f"{m} {p}" for m,p,*_ in self.seen]
 def call(self,*args):
  out=io.StringIO()
  with contextlib.redirect_stdout(out),mock.patch.object(sys,"argv",["notion.py",*args,"--base-url",f"http://127.0.0.1:{self.server.server_port}/v1"]):
   try:n.main()
   except SystemExit:pass
  self.assertNotIn("fixture-token-value",out.getvalue());return json.loads(out.getvalue())
 def file(self,name,value):p=self.dir/name;p.write_text(value if isinstance(value,str) else json.dumps(value),encoding="utf-8");return str(p)
 def plan(self,*steps):return self.file("plan.json",{"steps":list(steps)})
 def state(self):return json.loads((self.dir/"plan.json.state.json").read_text())["steps"]

 # api.request
 def test_request_sends_method_query_body_version_and_agent(self):
  o=self.call("api.request","--method","patch","--path","/v1/blocks/x","--query",'{"filter_properties":["title","Größe"],"flag":true}',"--body",'{"a":1}')
  method,path,query,body,headers=self.seen[0]
  self.assertTrue(o["ok"]);self.assertEqual((method,path,body),("PATCH","/blocks/x",{"a":1}));self.assertEqual(query,{"filter_properties":["title","Größe"],"flag":["true"]})
  self.assertEqual(headers["Notion-Version"],"2026-12-01");self.assertEqual(headers["User-Agent"],"clawpod-notion/"+json.loads((HERE/"harness.json").read_text())["version"])
  self.assertEqual(o["effects"]["updated"],[RID])
 def test_request_api_version_body_path_and_preview(self):
  body=self.file("body.json",{"title":"긴 글"})
  o=self.call("api.request","--method","POST","--path","databases","--body-path",body,"--api-version","2026-03-11","--preview")
  self.assertEqual(self.seen,[]);self.assertEqual(o["data"]["preview"]["request"]["body"],{"title":"긴 글"})
  o=self.call("api.request","--method","POST","--path","databases","--body-path",body,"--api-version","2026-03-11")
  self.assertEqual(self.seen[0][1],"/databases");self.assertEqual(self.seen[0][4]["Notion-Version"],"2026-03-11");self.assertEqual(o["api_version"],"2026-03-11");self.assertEqual(o["effects"]["created"],[RID])
 def test_request_all_pages_by_query_and_by_body(self):
  self.reply(lambda m,p,b,i:(200,{"results":[{"id":str(i)}],"has_more":i%2==1,"next_cursor":"c"}))
  self.assertEqual(len(self.call("api.request","--method","GET","--path","/views?database_id=x","--all-pages")["data"]["results"]),2)
  self.assertEqual(self.seen[1][2],{"database_id":["x"],"page_size":["100"],"start_cursor":["c"]})
  self.assertEqual(len(self.call("api.request","--method","POST","--path","/search","--body",'{"query":"q"}',"--all-pages")["data"]["results"]),2)
  self.assertEqual(self.seen[3][3],{"query":"q","page_size":100,"start_cursor":"c"})
 def test_request_all_pages_keeps_an_answer_that_is_not_a_list(self):
  self.assertEqual(self.call("api.request","--method","GET","--path","/pages/x","--all-pages")["data"]["id"],RID)
 def test_body_path_errors_and_file_for_typed_commands(self):
  self.assertIn("--body-path",self.call("page.create","--body-path",str(self.dir/"none.json"))["error"]["message"])
  self.assertIn("not both",self.call("page.create","--body-path",self.file("b.json",{}),"--body","{}")["error"]["message"])
  self.assertTrue(self.call("page.create","--body-path",self.file("b.json",{"parent":{"page_id":RID}}))["ok"]);self.assertEqual(self.seen[0][3],{"parent":{"page_id":RID}})
 def test_every_command_with_body_takes_body_path(self):
  for name,command in json.loads((HERE/"harness.json").read_text())["commands"].items():
   args={x["arg"] for x in command["argMap"]};self.assertEqual("body" in args,"bodyPath" in args,name);self.assertNotIn("body",command["inputSchema"]["required"],name)

 # retries and errors
 def test_write_is_repeated_on_429_after_retry_after(self):
  self.reply(lambda m,p,b,i:(429,{"code":"rate_limited","message":"slow"},{"Retry-After":"7"}) if i==1 else (200,{"id":RID}))
  self.assertTrue(self.call("api.request","--method","POST","--path","/pages","--body","{}")["ok"]);self.assertEqual(self.slept,[7.0]);self.assertEqual(len(self.seen),2)
 def test_write_is_not_repeated_on_5xx_and_says_unknown(self):
  self.reply(lambda m,p,b,i:(503,{"code":"service_unavailable","message":"saved","additional_data":{"committed_resource_id":RID}}))
  o=self.call("page.create","--body","{}");self.assertEqual(len(self.seen),1);self.assertTrue(o["effects"]["unknown"]);self.assertEqual(o["error"]["details"]["committed_resource_id"],RID)
 def test_retry_after_beyond_the_budget_is_reported_not_waited(self):
  self.reply(lambda m,p,b,i:(429,{"code":"rate_limited","message":"slow"},{"Retry-After":"900"}))
  o=self.call("page.create","--body","{}");self.assertEqual((self.slept,len(self.seen)),([],1));self.assertEqual(o["retry"]["retry_after_seconds"],900);self.assertTrue(o["error"]["retryable"]);self.assertFalse(o["effects"]["unknown"])
 def test_lost_answer_of_a_write_is_unknown_and_refused_connection_is_not(self):
  self.reply(lambda *a:None);o=self.call("page.create","--body","{}");self.assertTrue(o["effects"]["unknown"]);self.assertEqual(len(self.seen),1)
  self.server.shutdown();self.server.server_close();self.assertFalse(self.call("page.create","--body","{}")["effects"]["unknown"])
 def test_upload_error_shows_notions_message(self):
  self.reply(lambda m,p,b,i:(400,{"code":"validation_error","message":"file type is not supported"}))
  self.assertIn("not supported",self.call("file_upload.send","--id",RID,"--source-path",self.file("a.txt","x"))["error"]["message"])

 # 2026-12-01
 def test_data_source_query_names_all_properties(self):
  self.reply(lambda m,p,b,i:(200,{"properties":{"Name":{},"Status":{}}}) if m=="GET" else (200,{"results":[],"has_more":False}))
  self.call("data_source.query","--id",RID);self.assertEqual(self.seen[1][2],{"filter_properties":["Name","Status"]})
  self.call("data_source.query","--id",RID,"--filter-properties",'["Name"]');self.assertEqual(self.seen[2][2],{"filter_properties":["Name"]})
  self.call("data_source.query","--id",RID,"--api-version","2026-03-11");self.assertEqual((len(self.seen),self.seen[3][2]),(4,{}))
  self.call("search.query","--filter-properties",'["Status"]');self.assertEqual(self.seen[4][2],{"filter_properties":["Status"]})
 def test_markdown_update_shapes_are_left_to_notion(self):
  for body in ({"type":"insert_content","insert_content":{"content":"x","position":{"type":"after_content","anchor":"## A"}},"allow_async":True,"markdown_version":"v2"},
    {"type":"insert_content","insert_content":{"content":"x","position":{"type":"start"}}},
    {"type":"update_content","update_content":{"content_updates":[{"old_str":"a","new_str":"b","replace_all_matches":True}],"allow_deleting_content":True}}):
   self.assertTrue(self.call("markdown.page.update","--id",RID,"--body",json.dumps(body))["ok"]);self.assertEqual([x[3] for x in self.seen if x[0]=="PATCH"][-1],body)
 def test_background_task_is_not_read_back_as_a_page(self):
  self.reply(lambda *a:(202,{"object":"async_task","id":"t1","status_url":"https://api.notion.com/v1/async_tasks/t1"}))
  o=self.call("markdown.page.update","--id",RID,"--body",'{"type":"replace_content","replace_content":{"new_str":"x"},"allow_async":true}')
  self.assertEqual((len(self.seen),o["warnings"],o["data"]["id"]),(1,[],"t1"))
 def test_long_markdown_is_valid(self):
  o=self.call("markdown.validate","--markdown","<table></table>"+"가"*30_000);self.assertTrue(o["data"]["valid"]);self.assertEqual(o["data"]["recommendation"],"markdown")
 def test_content_comes_back_as_it_is(self):
  text='![a](https://x.s3.amazonaws.com/a.png?X-Amz-Signature=abc) then? "the rest" stays'
  page={"markdown":text+" Bearer 토큰, access_token: 값, secret_santa_2027","Signature":"홍길동","token":"칩 3개"};self.assertEqual(n.redact(page),page)
  with unittest.mock.patch.dict(os.environ,{"NOTION_TOKEN":"ntn_abcdefgh"}):self.assertEqual(n.redact(["x ntn_abcdefgh y"]),["x [REDACTED] y"])
 def test_new_typed_commands(self):
  for args,want in ((("database.create","--body",'{"parent":{}}'),"POST /databases"),(("database.update","--id",RID,"--body","{}"),"PATCH /databases/"+RID),(("view.list","--id",RID),"GET /views"),(("view.retrieve","--id",RID),"GET /views/"+RID),
    (("view.create","--body","{}"),"POST /views"),(("view.update","--id",RID,"--body","{}"),"PATCH /views/"+RID),(("view.delete","--id",RID),"DELETE /views/"+RID),(("page.move","--id",RID,"--body",'{"parent":{"page_id":"%s"}}'%RID),f"POST /pages/{RID}/move"),
    (("comment.update","--id",RID,"--body",'{"markdown":"x"}'),"PATCH /comments/"+RID),(("comment.delete","--id",RID),"DELETE /comments/"+RID)):
   self.seen.clear();o=self.call(*args);self.assertTrue(o["ok"],args);self.assertEqual(self.sent()[0],want);self.assertEqual(o["warnings"],[])
   if args[0]=="view.list":self.assertEqual(self.seen[0][2]["database_id"],[RID])
   if args[0].endswith(".delete"):self.assertEqual(o["effects"]["deleted"],[RID])

 # api.run
 def test_run_fills_placeholders_and_keeps_types(self):
  self.reply(lambda m,p,b,i:(200,{"object":"database","id":"db1","url":"https://notion.so/db1","title":[{"plain_text":"Tasks"}],"data_sources":[{"id":"ds1","n":3}]}))
  plan=self.plan({"name":"db","method":"POST","path":"/databases","body":{"title":"$${literal} ${HOME"}},
   {"name":"row","method":"PATCH","path":"/v1/pages/${db.id}","query":{"n":"${db.data_sources.0.n}"},"bodyPath":self.file("row.json",{"parent":"${db.data_sources.0}","text":"id=${db.id} n=${db.data_sources.0.n}","n":"${db.data_sources.0.n}","${db.id}":1})})
  o=self.call("api.run","--plan-path",plan)
  self.assertTrue(o["data"]["complete"]);self.assertEqual(o["data"]["steps"][0],{"name":"db","status":"done","id":"db1","url":"https://notion.so/db1","title":"Tasks"})
  self.assertEqual(self.seen[0][3],{"title":"${literal} ${HOME"});self.assertEqual(self.seen[1][1],"/pages/db1");self.assertEqual(self.seen[1][2],{"n":["3"]})
  self.assertEqual(self.seen[1][3],{"parent":{"id":"ds1","n":3},"text":"id=db1 n=3","n":3,"db1":1});self.assertEqual(self.state()["row"]["answer"]["id"],"db1")
  self.assertEqual(o["effects"]["created"],["db1"]);self.assertEqual(os.stat(self.dir/"plan.json.state.json").st_mode&0o777,0o600)
  self.assertTrue(self.call("api.run","--plan-path",plan)["data"]["complete"]);self.assertEqual(len(self.seen),2)
 def test_run_goes_on_after_a_failure_and_creates_nothing_twice(self):
  self.reply(lambda m,p,b,i:(400,{"code":"validation_error","message":"bad colour"}) if b=={"bad":1} else (200,{"id":f"p{i}"}))
  first={"name":"a","method":"POST","path":"/pages","body":{}};o=self.call("api.run","--plan-path",self.plan(first,{"name":"b","method":"POST","path":"/pages","body":{"bad":1}}))
  self.assertFalse(o["ok"]);self.assertIn("steps[1] 'b': bad colour",o["error"]["message"]);self.assertEqual(o["data"]["failed"],{"index":1,"name":"b"});self.assertEqual(o["data"]["steps"][0]["id"],"p1");self.assertIn("same call",o["data"]["next"]);self.assertEqual(o["effects"]["created"],["p1"])
  o=self.call("api.run","--plan-path",self.plan(first,{"name":"b","method":"POST","path":"/pages","body":{"after":"${a.id}"}}))
  self.assertTrue(o["data"]["complete"]);self.assertEqual([x["status"] for x in o["data"]["steps"]],["done_before","done"]);self.assertEqual(self.seen[2][3],{"after":"p1"});self.assertEqual(len(self.seen),3)
 def test_run_is_alone_and_says_when_nothing_was_sent(self):
  import fcntl
  plan=self.plan({"name":"a","method":"POST","path":"/pages","body":{}})
  with open(plan,"rb") as f:
   fcntl.flock(f,fcntl.LOCK_EX);o=self.call("api.run","--plan-path",plan);self.assertIn("another call right now",o["error"]["message"]);self.assertEqual(self.seen,[])
  self.assertNotIn("next",self.call("api.run","--plan-path",plan)["data"]);o=self.call("api.run","--plan-path",plan)
  self.assertTrue(o["data"]["complete"]);self.assertIn("Nothing was sent",o["data"]["next"]);self.assertEqual(len(self.seen),1)
 def test_run_finds_keys_with_dots_and_braces(self):
  self.assertEqual(n.steps.lookup("a.properties.No%2E%7Bx%7D.id",{"a":{"properties":{"No.{x}":{"id":"p1"}}}}),"p1")
  self.assertEqual(n.steps.lookup("a.50%25",{"a":{"50%25":1}}),1)
 def test_run_stops_when_a_finished_step_was_edited_or_removed(self):
  self.call("api.run","--plan-path",self.plan({"name":"a","method":"POST","path":"/pages","body":{}}))
  for step in ({"name":"a","method":"POST","path":"/pages","body":{"x":1}},{"name":"z","method":"POST","path":"/pages","body":{}}):
   o=self.call("api.run","--plan-path",self.plan(step));self.assertFalse(o["ok"]);self.assertIn("plan.json.state.json to start anew",o["error"]["message"])
  self.assertEqual(len(self.seen),1)
 def test_run_checks_placeholders_before_anything_is_sent(self):
  for hole,text in (("${nope.id}","no earlier step is named 'nope'"),("${env.HOME}","no earlier step is named 'env'"),("${b.id}","no earlier step")):
   for extra in ([],["--preview"]):
    o=self.call("api.run","--plan-path",self.plan({"name":"a","method":"POST","path":"/pages"},{"name":"b","method":"POST","path":"/pages","body":{"x":[hole]}}),*extra)
    self.assertFalse(o["ok"]);self.assertIn(hole,o["error"]["message"]);self.assertIn("steps[1] 'b'",o["error"]["message"]);self.assertIn(text,o["error"]["message"])
  self.assertEqual(self.seen,[])
  o=self.call("api.run","--plan-path",self.plan({"name":"a","method":"POST","path":"/pages"},{"name":"b","method":"POST","path":"/pages/${a.properties.0}"}))
  self.assertIn("the answer of step 'a' has no 'properties' there; it has object, id, url",o["error"]["message"]);self.assertEqual(len(self.seen),1);self.assertNotIn("b",self.state())
 def test_run_preview_sends_nothing(self):
  o=self.call("api.run","--preview","--plan-path",self.plan({"name":"a","method":"POST","path":"/pages"},{"name":"b","method":"GET","path":"/pages/${a.id}"}))
  self.assertEqual([(x["name"],x["status"],x["placeholders"]) for x in o["data"]["steps"]],[("a","planned",[]),("b","planned",["a.id"])]);self.assertEqual(self.seen,[]);self.assertFalse((self.dir/"plan.json.state.json").exists())
 def test_run_never_resends_a_write_whose_answer_was_lost(self):
  self.reply(lambda *a:None);plan=self.plan({"name":"a","method":"POST","path":"/pages"})
  for _ in range(2):
   o=self.call("api.run","--plan-path",plan);self.assertFalse(o["ok"]);self.assertEqual(o["data"]["steps"],[{"name":"a","status":"unknown"}]);self.assertTrue(o["effects"]["unknown"]);self.assertIn("remove its entry",o["data"]["next"])
  self.assertEqual(len(self.seen),1)
  state=json.loads((self.dir/"plan.json.state.json").read_text());del state["steps"]["a"];self.file("plan.json.state.json",state);self.reply(lambda *a:(200,{"id":"p"}))
  self.assertTrue(self.call("api.run","--plan-path",plan)["data"]["complete"])
 def test_run_stops_before_the_time_limit(self):
  plan=self.plan(*({"name":x,"method":"POST","path":"/pages"} for x in "abc"));left=iter([100,100,100,20])
  with mock.patch.object(n.steps,"left",lambda:next(left,20)):o=self.call("api.run","--plan-path",plan)
  self.assertTrue(o["ok"]);self.assertFalse(o["data"]["complete"]);self.assertIn("same call",o["data"]["next"]);made=len(o["data"]["steps"]);self.assertTrue(0<made<3)
  self.assertTrue(self.call("api.run","--plan-path",plan)["data"]["complete"]);self.assertEqual(len(self.seen),3)
 def test_run_rejects_malformed_plans(self):
  for step,text in (({"method":"GET"},"path is required"),({"path":"/x"},"method is required"),({"method":"GET","path":"/x","querry":{}},"unknown key querry"),({"upload":str(self.dir/"none")},"is missing"),({"method":"POST","path":"/x","body":{},"bodyPath":"y"},"only one of")):
   self.assertIn(text,self.call("api.run","--plan-path",self.plan(step))["error"]["message"])
  self.assertIn("used twice",self.call("api.run","--plan-path",self.plan({"name":"a","method":"GET","path":"/x"},{"name":"a","method":"GET","path":"/x"}))["error"]["message"]);self.assertEqual(self.seen,[])
 def test_run_uploads_small_file(self):
  self.reply(lambda m,p,b,i:(200,{"object":"file_upload","id":"f1","status":"uploaded" if p.endswith("/send") else "pending","filename":"a.txt"}))
  o=self.call("api.run","--plan-path",self.plan({"name":"logo","upload":self.file("a.txt","hello")},{"name":"p","method":"POST","path":"/pages","body":{"id":"${logo.id}"}}))
  self.assertTrue(o["ok"]);self.assertEqual(self.sent(),["POST /file_uploads","POST /file_uploads/f1/send","POST /pages"]);self.assertEqual(self.seen[0][3],{"mode":"single_part","filename":"a.txt"});self.assertIn(b"hello",self.seen[1][3]);self.assertNotIn(b"part_number",self.seen[1][3]);self.assertEqual(self.seen[2][3],{"id":"f1"})
 def test_run_uploads_large_file_in_parts_and_resumes(self):
  path=self.file("big.bin","");Path(path).write_bytes(b"0123456789"*3);plan=self.plan({"name":"big","upload":path})
  self.reply(lambda m,p,b,i:None if i==3 else (200,{"id":"f1","status":"uploaded"}))
  with mock.patch.object(n,"SINGLE_PART",20),mock.patch.object(n,"PART",12):
   o=self.call("api.run","--plan-path",plan);self.assertFalse(o["ok"]);self.assertEqual(o["data"]["steps"],[{"name":"big","status":"failed"}])
   self.assertTrue(self.call("api.run","--plan-path",plan)["data"]["complete"])
  self.assertEqual(self.seen[0][3],{"mode":"multi_part","filename":"big.bin","number_of_parts":3});self.assertEqual(self.sent().count("POST /file_uploads"),1);self.assertEqual(self.sent()[-1],"POST /file_uploads/f1/complete")
  parts=[x[3] for x in self.seen if x[1].endswith("/send")];self.assertEqual(len(parts),4)
  for i,data in ((0,b"012345678901"),(2,b"234567890123"),(3,b"456789")):self.assertIn(b"\r\n\r\n"+data+b"\r\n--",parts[i])
  self.assertIn(b'name="part_number"\r\n\r\n3\r\n',parts[3])

 def test_steps_module_is_the_same_in_both_harnesses(self):
  self.assertEqual((HERE/"steps.py").read_text(),(HERE.parent/"atlassian/steps.py").read_text())

if __name__=="__main__":unittest.main()
