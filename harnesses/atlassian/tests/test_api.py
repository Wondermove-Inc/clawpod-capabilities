"""api.request, api.run, paging, retries and errors against a loopback mock of Atlassian Cloud."""
import contextlib, io, json, os, sys, tempfile, threading, unittest, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
HERE=Path(__file__).parents[1];sys.path.insert(0,str(HERE));import atlassian as a

class Mock(BaseHTTPRequestHandler):
 def log_message(self,*x):pass
 def answer(self):
  raw=self.rfile.read(int(self.headers.get("Content-Length") or 0));url=urllib.parse.urlsplit(self.path)
  body=json.loads(raw) if raw and "json" in self.headers["Content-Type"] else raw
  self.server.seen.append((self.command,url.path,urllib.parse.parse_qs(url.query),body,self.headers))
  reply=self.server.reply(self.command,url.path,urllib.parse.parse_qs(url.query),len(self.server.seen))
  if reply is None:self.close_connection=True;return # the answer never arrives
  status,obj,*headers=reply;out=obj if isinstance(obj,bytes) else json.dumps(obj).encode();self.send_response(status)
  for k,v in (headers[0] if headers else {}).items():self.send_header(k,v)
  self.send_header("Content-Length",str(len(out)));self.end_headers();self.wfile.write(out)
 do_GET=do_POST=do_PUT=do_DELETE=answer

class Api(unittest.TestCase):
 def serve(self):
  s=ThreadingHTTPServer(("127.0.0.1",0),Mock);s.seen=[];threading.Thread(target=s.serve_forever,args=(.01,),daemon=True).start();self.addCleanup(s.server_close);self.addCleanup(s.shutdown);return s
 def setUp(self):
  self.server=self.serve();d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.dir=Path(d.name);self.slept=[]
  root=f"http://127.0.0.1:{self.server.server_port}"
  sites={"oauth":{"jiraBaseUrl":root+"/ex/jira/c1","confluenceBaseUrl":root+"/ex/confluence/c1","resourceUrl":"https://one.atlassian.net","auth":{"type":"oauth","tokenRef":"env:FIXTURE_TOKEN"}},"basic":{"baseUrl":root,"auth":{"type":"basic","emailRef":"env:FIXTURE_MAIL","tokenRef":"env:FIXTURE_TOKEN"}}}
  self.sites=self.file("sites.json",{"sites":sites});os.chmod(self.sites,0o600)
  sleep=self.slept.append;real=a.request
  for p in (mock.patch.dict(os.environ,{"FIXTURE_TOKEN":"fixture-token-value","FIXTURE_MAIL":"a@example.invalid","ATLASSIAN_STATE_DIR":str(self.dir/"state")}),mock.patch.object(a,"request",lambda *x,**k:real(*x,**k,sleep=sleep))):p.start();self.addCleanup(p.stop)
  self.reply(lambda *x:(200,{"id":"1"}))
 def reply(self,f):self.server.reply=f
 @property
 def seen(self):return self.server.seen
 def file(self,name,value):p=self.dir/name;p.write_text(value if isinstance(value,str) else json.dumps(value),encoding="utf-8");return str(p)
 def call(self,command,*args,site="oauth"):
  out=io.StringIO()
  with contextlib.redirect_stdout(out):a.main([command,"--site",site,"--sites-file",self.sites,*args])
  self.assertNotIn("fixture-token-value",out.getvalue());return json.loads(out.getvalue())
 def get(self,path,*args,**k):return self.call("api.request","--method","GET","--path",path,*args,**k)
 def plan(self,*steps):return self.file("plan.json",{"steps":list(steps)})

 # api.request
 def test_request_picks_the_base_url_by_path(self):
  for path,base in (("/rest/api/3/myself","/ex/jira/c1"),("/rest/agile/1.0/board","/ex/jira/c1"),("/rest/servicedeskapi/request","/ex/jira/c1"),("/wiki/api/v2/spaces","/ex/confluence/c1"),("/wiki/rest/api/content","/ex/confluence/c1")):
   o=self.get(path,"--params",'{"a":[1,"둘"],"b":true}');self.assertTrue(o["ok"]);self.assertEqual(self.seen[-1][1],base+path);self.assertEqual(self.seen[-1][2],{"a":["1","둘"],"b":["true"]});self.assertEqual(o["provenance"]["service"],"confluence" if "confluence" in base else "jira")
   self.get(path,site="basic");self.assertEqual(self.seen[-1][1],path)
  self.assertEqual(self.seen[-1][4]["User-Agent"],"clawpod-atlassian/"+json.loads((HERE/"harness.json").read_text())["version"])
  self.assertEqual(self.get("https://x/rest/api/3/myself")["error"]["code"],"path_invalid")
 def test_request_body_body_path_and_dry_run(self):
  body=self.file("b.json",[{"title":"긴 글"}]);args=("--method","put","--path","/rest/api/3/x","--body-path",body)
  o=self.call("api.request",*args,"--dry-run");self.assertEqual((o["data"]["request"]["method"],o["data"]["request"]["body"],o["effects"][0]["status"]),("PUT",[{"title":"긴 글"}],"planned"));self.assertEqual(self.seen,[])
  o=self.call("api.request",*args);self.assertEqual((self.seen[0][0],self.seen[0][3]),("PUT",[{"title":"긴 글"}]));self.assertEqual(o["effects"][0]["status"],"confirmed")
  self.assertTrue(self.get("/rest/x","--dry-run")["data"]["dryRun"]);self.assertEqual(len(self.seen),1)
  self.call("jira.issues.create","--body-path",body);self.assertEqual(self.seen[1][3],[{"title":"긴 글"}])
  for extra,text in ((("--body-path",str(self.dir/"none")),"cannot be read"),(("--body","{"),"body must be JSON"),(("--params","x"),"params must be JSON"),(("--body","{}","--body-path",body),"not both")):
   self.assertIn(text,self.call("jira.issues.create",*extra)["error"]["message"])
 def test_request_uploads_a_file(self):
  self.call("api.request","--method","POST","--path","/rest/servicedeskapi/servicedesk/1/attachTemporaryFile","--input-path",self.file('a"b.txt',"bytes"))
  self.assertIn(b"bytes",self.seen[0][3]);self.assertIn(b'filename="a%22b.txt"',self.seen[0][3]);self.assertEqual(self.seen[0][4]["X-Atlassian-Token"],"no-check")
 def test_download_follows_redirect_without_the_credential(self):
  media=self.serve();media.reply=lambda *x:(200,b"\x00\xffPDF",{"Content-Type":"application/pdf"});self.reply(lambda *x:(303,b"",{"Location":f"http://localhost:{media.server_port}/file?sig=1"}))
  out=self.dir/"new/a.pdf";o=self.call("jira.issues.attachments.get","--attachment-id","10","--output-path",str(out))
  self.assertEqual(o["data"],{"outputPath":str(out),"bytes":5,"contentType":"application/pdf"});self.assertEqual(out.read_bytes(),b"\x00\xffPDF")
  self.assertEqual(self.seen[0][1],"/ex/jira/c1/rest/api/3/attachment/content/10");self.assertIn("Authorization",self.seen[0][4]);self.assertNotIn("Authorization",media.seen[0][4])
  o=self.get("/rest/api/3/attachment/content/10","--output-path",str(out));self.assertEqual(o["error"]["code"],"output_exists");self.assertTrue(self.get("/rest/api/3/attachment/content/10","--output-path",str(out),"--overwrite")["ok"])
  self.assertIn("outputPath",self.get("/rest/api/3/attachment/content/10")["error"]["message"])
 def test_new_typed_commands(self):
  for command,args,want in (("users.search",("--params",'{"query":"kim"}'),"GET /ex/jira/c1/rest/api/3/user/search"),("confluence.comments.list",("--page-id","5"),"GET /ex/confluence/c1/wiki/api/v2/pages/5/footer-comments"),("confluence.comments.create",("--body",'{"pageId":"5"}'),"POST /ex/confluence/c1/wiki/api/v2/footer-comments")):
   self.assertTrue(self.call(command,*args)["ok"]);self.assertEqual(" ".join(self.seen[-1][:2]),want)

 # paging
 def test_all_pages_follow_every_style(self):
  one=lambda i:[{"id":str(i)}]
  for path,pages in (
    ("/rest/api/3/search/jql",[{"issues":one(1),"nextPageToken":"t"},{"issues":one(2),"isLast":True}]),
    ("/rest/agile/1.0/board",[{"maxResults":1,"startAt":0,"isLast":False,"values":one(1)},{"maxResults":1,"startAt":1,"isLast":True,"values":one(2)}]),
    ("/rest/api/3/issue/A-1/comment",[{"maxResults":1,"startAt":0,"total":2,"comments":one(1)},{"maxResults":1,"startAt":1,"total":2,"comments":one(2)}]),
    ("/wiki/api/v2/pages",[{"results":one(1),"_links":{"next":"/wiki/api/v2/pages?cursor=c"}},{"results":one(2),"_links":{}}]),
    ("/wiki/rest/api/search",[{"results":one(1),"_links":{"next":"/rest/api/search?cursor=c","context":"/wiki"}},{"results":one(2)}]),
    ("/rest/servicedeskapi/request",[{"values":one(1),"_links":{"next":"https://one.atlassian.net/rest/servicedeskapi/request?start=1"}},{"values":one(2),"isLastPage":True}]),
    ("/rest/api/3/user/search",[one(1),one(2),[]])):
   with self.subTest(path):
    self.seen.clear();self.reply(lambda m,p,q,i:(200,pages[i-1]));o=self.get(path,"--all-pages","--params",'{"jql":"x"}')
    self.assertEqual([x["id"] for x in o["data"]["items"]],["1","2"]);self.assertFalse(o["data"]["truncated"]);self.assertEqual({x[1].split("/c1")[1] for x in self.seen},{path})
    if "jql" in path:self.assertEqual(self.seen[1][2],{"jql":["x"],"nextPageToken":["t"]})
    if "/user/" in path:self.assertEqual(self.seen[1][2]["startAt"],["1"])
 def test_all_pages_with_an_unpaged_answer(self):
  self.reply(lambda *x:(200,[{"id":"p1"},{"id":"p2"}]));self.assertEqual(len(self.get("/rest/api/3/priority","--all-pages")["data"]["items"]),2);self.assertEqual(len(self.seen),2)
  self.reply(lambda *x:(200,{"id":"1","labels":["a"]}));self.assertEqual(self.get("/rest/api/3/x","--all-pages")["data"],{"id":"1","labels":["a"]})

 # errors, masking, retries
 def test_errors_are_shown_whole(self):
  long="x"*9000
  for body,texts in (({"errorMessages":["Field missing",long],"errors":{"summary":"You must specify a summary"}},("Field missing",long,"summary: You must specify a summary")),({"errors":[{"status":400,"code":"INVALID_REQUEST_PARAMETER","title":"Bad space","detail":"no such id"}]},("INVALID_REQUEST_PARAMETER - Bad space - no such id",)),({"message":"plain"},("plain",))):
   self.reply(lambda *x:(400,body));message=self.get("/rest/api/3/x")["error"]["message"]
   for text in texts:self.assertIn(text,message)
 def test_only_credentials_are_masked(self):
  content={"errorCode":"E1","countryCode":"KR","postalCode":"06236","languageCode":"ko","secretSanta":"Kim","cookiePolicy":"text","text":"Basic plan and bearer of news","nextPageToken":"t","password":{"hint":"field"}}
  self.assertEqual(a.redact(content),content)
  self.assertEqual(a.redact({"password":"문 앞 상자 1234","text":"Bearer 토큰을 넣습니다"}),{"password":"문 앞 상자 1234","text":"Bearer 토큰을 넣습니다"})
  a.HIDDEN.add("tok-12345678");self.addCleanup(a.HIDDEN.clear)
  self.assertEqual(a.redact({"Authorization":"x","m":["call with tok-12345678 failed"]}),{"Authorization":"[REDACTED]","m":["call with [REDACTED] failed"]})
 def test_writes_are_repeated_only_when_nothing_was_done(self):
  for status,headers,count in ((502,{},1),(504,{},1),(503,{},1),(503,{"Retry-After":"9"},2),(429,{"Retry-After":"9"},2)):
   self.seen.clear();self.slept.clear();self.reply(lambda m,p,q,i:(status,{},headers) if i==1 else (200,{"id":"1"}));o=self.call("jira.issues.create","--body","{}")
   self.assertEqual((len(self.seen),o["ok"]),(count,count==2),status);self.assertEqual(self.slept,[9.0] if count==2 else [])
   if count==1:self.assertTrue(o["error"]["ambiguousCommit"])
  self.seen.clear();self.reply(lambda m,p,q,i:(502,{}) if i==1 else (200,{}));self.assertTrue(self.get("/rest/x")["ok"])
 def test_retry_after_beyond_the_budget_is_reported(self):
  self.reply(lambda *x:(429,{"message":"slow"},{"Retry-After":"900"}));o=self.call("jira.issues.create","--body","{}")
  self.assertEqual((len(self.seen),self.slept),(1,[]));self.assertIn("retry after 900 s",o["error"]["message"]);self.assertFalse(o["error"]["ambiguousCommit"])
 def test_lost_answer_is_ambiguous(self):
  self.reply(lambda *x:None);o=self.call("jira.issues.create","--body","{}");self.assertEqual(o["error"]["code"],"network_error");self.assertTrue(o["error"]["ambiguousCommit"])

 # api.run
 def test_run_makes_a_set_in_one_call_and_nothing_twice(self):
  answers=lambda m,p,q,i:(200,{"id":"9","title":"Home","_links":{"base":"https://one.atlassian.net/wiki","webui":"/spaces/A/pages/9"}}) if "/wiki/" in p else (201,{"id":"100","key":"OPS-7"})
  self.reply(answers);steps=({"name":"page","method":"POST","path":"/wiki/api/v2/pages","body":{"title":"Home"}},{"name":"issue","method":"POST","path":"/rest/api/3/issue","body":{"fields":{"text":"see ${page.id}"}}},{"name":"file","path":"/rest/api/3/issue/${issue.key}/attachments","upload":self.file("a.txt","x")})
  plan=self.plan(*steps);o=self.call("api.run","--plan-path",plan,"--dry-run");self.assertEqual([x["placeholders"] for x in o["data"]["steps"]],[[],["page.id"],["issue.key"]]);self.assertEqual((self.seen,o["effects"][0]["status"]),([],"planned"))
  o=self.call("api.run","--plan-path",plan);self.assertTrue(o["data"]["complete"])
  self.assertEqual(o["data"]["steps"][:2],[{"name":"page","status":"done","id":"9","webUrl":"https://one.atlassian.net/wiki/spaces/A/pages/9","title":"Home"},{"name":"issue","status":"done","id":"100","key":"OPS-7","webUrl":"https://one.atlassian.net/browse/OPS-7"}])
  self.assertEqual(self.seen[1][3],{"fields":{"text":"see 9"}});self.assertTrue(self.seen[2][1].endswith("/rest/api/3/issue/OPS-7/attachments"));self.assertIn(b"form-data",self.seen[2][3])
  self.assertEqual([x["status"] for x in self.call("api.run","--plan-path",plan)["data"]["steps"]],["done_before"]*3);self.assertEqual(len(self.seen),3)
  self.assertEqual(self.call("api.run","--plan-path",plan,site="basic")["error"]["code"],"plan_invalid")
  steps[0]["body"]["title"]="Other";self.assertIn("edited since",self.call("api.run","--plan-path",self.plan(*steps))["error"]["message"]);self.assertEqual(len(self.seen),3)
 def test_run_reports_failure_and_goes_on(self):
  self.reply(lambda m,p,q,i:(201,{"id":"1","key":"OPS-1"}) if i!=2 else (400,{"errors":{"summary":"required"}}));plan=self.plan(*({"name":n,"method":"POST","path":"/rest/api/3/issue","body":{}} for n in "ab"))
  o=self.call("api.run","--plan-path",plan);self.assertIn("steps[1] 'b': Atlassian HTTP 400: summary: required",o["error"]["message"]);self.assertEqual([x["status"] for x in o["data"]["steps"]],["done","failed"]);self.assertEqual(o["effects"][0]["status"],"partial")
  o=self.call("api.run","--plan-path",plan);self.assertTrue(o["data"]["complete"]);self.assertEqual(len(self.seen),3)
 def test_run_marks_a_lost_write_unknown(self):
  self.reply(lambda *x:None);plan=self.plan({"name":"a","method":"POST","path":"/rest/api/3/issue"})
  for code in ("network_error","step_unknown"):
   o=self.call("api.run","--plan-path",plan);self.assertEqual((o["error"]["code"],o["error"]["ambiguousCommit"]),(code,True));self.assertEqual(o["data"]["steps"],[{"name":"a","status":"unknown"}]);self.assertIn("remove its entry",o["data"]["next"])
  self.assertEqual(len(self.seen),1)

 def test_generator_reproduces_the_committed_files(self):
  import shutil,subprocess
  copy=self.dir/"atlassian";(copy/"scripts").mkdir(parents=True);shutil.copy(HERE/"scripts/generate_schemas.py",copy/"scripts");subprocess.run([sys.executable,str(copy/"scripts/generate_schemas.py")],check=True)
  for name in ("harness.json","command_contracts.json"):self.assertEqual((copy/name).read_text(),(HERE/name).read_text())
  commands=json.loads((HERE/"harness.json").read_text())["commands"];self.assertLessEqual({"auth.oauth.start","auth.oauth.job.status"},set(commands))
  self.assertEqual(next(x for x in commands["auth.oauth.start"]["argMap"] if x["arg"]=="clientPath")["valueType"],"string")

if __name__=="__main__":unittest.main()
