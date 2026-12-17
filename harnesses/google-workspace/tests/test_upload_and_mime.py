"""Upload media type in every Drive upload mode, and Gmail MIME boundary/text-alternative rules."""
from __future__ import annotations
import base64,email,json,os,re,sys,tempfile,unittest
from email import policy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from google_workspace_core import core
from google_workspace_core.catalog import operation
from google_workspace_core.mime import compose_message
from google_workspace_core.state import issue_preview
from google_workspace_core.transport import ScriptedTransport

DOCX="application/vnd.openxmlformats-officedocument.wordprocessingml.document"

class Recording(ScriptedTransport):
 last=None
 def __init__(self,path):super().__init__(path);Recording.last=self
 def request(self,method,url,headers=None,query=None,body=None,timeout=30):
  out=super().request(method,url,headers=headers,query=query,body=body,timeout=timeout)
  self.requests[-1]["raw"]=body;return out

class UploadMediaType(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup)
  env=patch.dict(os.environ,{"GOOGLE_WORKSPACE_STATE_FILE":str(Path(self.d.name)/"state.json"),"GOOGLE_WORKSPACE_BINDING_ROOT":str(Path(self.d.name)/"bindings")});env.start();self.addCleanup(env.stop)
  Path(self.d.name,"주간보고.docx").write_bytes(b"PK\x03\x04docx")
 def upload(self,mode,responses,body=None):
  p={"account":"a","transferRoot":self.d.name,"inputPath":"주간보고.docx","params":{"uploadType":mode},"body":body or {"name":"주간보고","mimeType":"application/vnd.google-apps.document"}}
  token=issue_preview("drive.files.upload","a",{**p,"dryRun":True},operation("drive.files.upload",p["params"])["url"],None)
  mock=Path(self.d.name)/f"mock-{mode}.json";mock.write_text(json.dumps(responses))
  with patch.dict(os.environ,{"GOOGLE_WORKSPACE_MOCK_HTTP":str(mock)}),patch.object(core,"ScriptedTransport",Recording):
   out,code=core.run("drive.files.upload",{**p,"confirm":token})
  self.assertEqual(code,0,out);return Recording.last.requests
 def test_simple_upload_sends_source_media_type(self):
  for mode in ("simple","media"):
   reqs=self.upload(mode,[{"body":{"id":"f"}}])
   self.assertEqual(reqs[-1]["headers"]["Content-Type"],DOCX,mode)
 def test_multipart_media_part_sends_source_media_type(self):
  reqs=self.upload("multipart",[{"body":{"id":"f"}}])
  raw=reqs[-1]["raw"];self.assertIn(b"Content-Type: "+DOCX.encode()+b"\r\n\r\nPK",raw);self.assertNotIn(b"application/octet-stream",raw)
  self.assertIn(b'"mimeType":"application/vnd.google-apps.document"',raw)
 def test_resumable_announces_and_sends_source_media_type(self):
  reqs=self.upload("resumable",[{"headers":{"Location":"https://upload.invalid/s"}},{"body":{"id":"f"}}])
  self.assertEqual(reqs[0]["headers"]["X-Upload-Content-Type"],DOCX)
  self.assertEqual(reqs[0]["body"]["mimeType"],"application/vnd.google-apps.document")
  self.assertEqual(reqs[1]["headers"]["Content-Type"],DOCX)
 def test_declared_non_google_mime_type_wins(self):
  reqs=self.upload("media",[{"body":{"id":"f"}}],body={"name":"x","mimeType":"application/pdf"})
  self.assertEqual(reqs[-1]["headers"]["Content-Type"],"application/pdf")
 def test_unknown_suffix_falls_back_to_octet_stream(self):
  self.assertEqual(core.media_type(Path("blob.unknownext"),None),"application/octet-stream")
  self.assertEqual(core.media_type(Path("deck.pptx"),{"mimeType":"application/vnd.google-apps.presentation"}),"application/vnd.openxmlformats-officedocument.presentationml.presentation")

class GmailMime(unittest.TestCase):
 def parse(self,compose,**kw):
  raw,_=compose_message(compose,**kw);return email.message_from_bytes(base64.urlsafe_b64decode(raw+"="*(-len(raw)%4)),policy=policy.default)
 def test_boundaries_are_rfc2046_length(self):
  with tempfile.TemporaryDirectory() as d:
   Path(d,"운영점검_12월3주.html").write_text("<p>x</p>")
   msg=self.parse({"to":["kim@example.com"],"subject":"보고","text":"본문","html":"<p>본문</p>","attachments":[{"path":"운영점검_12월3주.html"}]},transfer_root=d)
  bounds=[p.get_boundary() for p in msg.walk() if p.is_multipart()]
  self.assertEqual(len(bounds),2)
  for b in bounds:self.assertLessEqual(len(b),70,b)
  raw,_=compose_message({"to":["kim@example.com"],"subject":"보고","text":"본문","html":"<p>본문</p>"})
  self.assertNotIn(b"boundary*0",base64.urlsafe_b64decode(raw+"="*(-len(raw)%4)))
 def test_html_only_gets_derived_plain_text(self):
  msg=self.parse({"to":["kim@example.com"],"subject":"보고","html":"<html><head><style>p{color:#111}</style></head><body><h1>점검 결과: 정상</h1><p>안녕하세요,&nbsp;김 팀장님.<br>세부 내용입니다.</p><ul><li>A 서버</li><li>B 서버</li></ul></body></html>"})
  text=msg.get_body(("plain",)).get_content().replace("\r\n","\n")
  self.assertEqual(text,"점검 결과: 정상\n안녕하세요, 김 팀장님.\n세부 내용입니다.\n\n- A 서버\n- B 서버\n")
  self.assertIn("<h1>",msg.get_body(("html",)).get_content())
  linked=self.parse({"to":["k@example.com"],"subject":"s","html":'<p>자세한 내용은 <a href="https://status.example.com/w?a=1&amp;b=2" style="color:#0969da"><b>대시보드</b></a>, 문의 <a href="mailto:ops@example.com">ops@example.com</a></p>'})
  self.assertEqual(linked.get_body(("plain",)).get_content().replace("\r\n","\n"),"자세한 내용은 대시보드 (https://status.example.com/w?a=1&b=2), 문의 ops@example.com\n")
  other=self.parse({"to":["k@example.com"],"subject":"s","html":"<p><a href=#top>맨 위로</a> · <a href=https://example.com/a>안내</a> · <a href='https://example.com/b'>참고</a></p>"})
  self.assertEqual(other.get_body(("plain",)).get_content().replace("\r\n","\n"),"맨 위로 · 안내 (https://example.com/a) · 참고 (https://example.com/b)\n")
 def test_html_comments_never_reach_the_text_part(self):
  html='<!-- note: inline styles only, no web fonts > ok --><p>본문</p><!--[if mso]><p>MSO 전용 버튼</p><![endif]-->'
  self.assertEqual(self.parse({"to":["k@example.com"],"subject":"s","html":html}).get_body(("plain",)).get_content().replace("\r\n","\n"),"본문\n")
 def test_explicit_text_is_kept(self):
  msg=self.parse({"to":["k@example.com"],"subject":"s","text":"직접 쓴 본문","html":"<p>다름</p>"})
  self.assertEqual(msg.get_body(("plain",)).get_content().strip(),"직접 쓴 본문")

if __name__=="__main__":unittest.main()
