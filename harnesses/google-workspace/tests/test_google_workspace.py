from __future__ import annotations
import base64,json,os,stat,subprocess,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; CLI=ROOT/'google_workspace.py'; MAN=json.loads((ROOT/'harness.json').read_text())
import sys
sys.path.insert(0,str(ROOT))
from google_workspace_core.catalog import catalog,operation
from google_workspace_core.contracts import GMAIL_RAW_MAX_CHARS
from google_workspace_core.core import run
from google_workspace_core.mime import compose_message
from google_workspace_core.security import digest,safe_path,atomic_write,redact
from google_workspace_core.transport import ScriptedTransport,retry_request,HTTPError
from google_workspace_core.validation import validate,ValidationError

class Tests(unittest.TestCase):
 def setUp(self):
  self.binding_root=tempfile.TemporaryDirectory();self.addCleanup(self.binding_root.cleanup)
  isolated={'GOOGLE_WORKSPACE_BINDING_ROOT':str(Path(self.binding_root.name)/'bindings'),'GOOGLE_WORKSPACE_STATE_FILE':str(Path(self.binding_root.name)/'state.json')}
  self.binding_root_patch=patch.dict(os.environ,isolated);self.binding_root_patch.start();self.addCleanup(self.binding_root_patch.stop)
 def cli(self,*args,env=None,input=None):
  e=os.environ.copy();e.update(env or {});return subprocess.run([sys.executable,str(CLI),*args],input=input,text=True,capture_output=True,env=e)
 def mock(self,response):
  d=tempfile.TemporaryDirectory();p=Path(d.name)/'mock.json';p.write_text(json.dumps(response));self.addCleanup(d.cleanup);return str(p)
 def test_inventory_count(self):self.assertEqual(len(catalog()),194)
 def test_inventory_services(self):self.assertTrue(all(any(k.startswith(x) for x in ('auth.','gmail.','calendar.','drive.','docs.','sheets.','slides.')) for k in catalog()))
 def test_closed_schemas(self):self.assertTrue(all(not c['inputSchema']['additionalProperties'] for c in catalog().values()))
 def test_all_have_argmap(self):self.assertTrue(all(c['argMap'] for c in catalog().values()))
 def test_external_safety(self):self.assertIn('externalSideEffect',catalog()['gmail.messages.send']['safetyClasses'])
 def test_destructive_safety(self):self.assertIn('destructive',catalog()['drive.files.delete']['safetyClasses'])
 def test_auth_safety(self):self.assertIn('secretUse',catalog()['auth.accounts.status']['safetyClasses'])
 def test_discovery_subprocess(self):
  r=self.cli('--list-commands');o=json.loads(r.stdout);self.assertEqual(r.returncode,0);self.assertEqual(len(o['data']['commands']),194)
 def test_unknown_one_json(self):
  r=self.cli('nope','--json');self.assertEqual(r.returncode,2);self.assertFalse(json.loads(r.stdout)['ok']);self.assertEqual(len(r.stdout.strip().splitlines()),1)
 def test_scope_list_no_auth(self):
  r=self.cli('auth.scopes.list','--json');self.assertEqual(r.returncode,0);self.assertIn('drive-file',json.loads(r.stdout)['data']['profiles'])
 def test_preview_requires_auth(self):
  r=self.cli('gmail.messages.send','--account','work','--preview','--body','{"compose":{"to":["sink@example.invalid"],"subject":"x","text":"y"}}','--json');o=json.loads(r.stdout);self.assertEqual(r.returncode,3);self.assertEqual(o['error']['code'],'BINDING_NOT_FOUND')
 def test_external_auth_before_confirm(self):
  r=self.cli('calendar.events.insert','--account','work','--params','{"calendarId":"primary"}','--body','{"summary":"x"}','--json');self.assertEqual(r.returncode,3);self.assertEqual(json.loads(r.stdout)['error']['code'],'BINDING_NOT_FOUND')
 def test_digest_stable(self):self.assertEqual(digest('x','a',{'body':{'b':1},'preview':True}),digest('x','a',{'body':{'b':1}}))
 def test_digest_account_bound(self):self.assertNotEqual(digest('x','a',{}),digest('x','b',{}))
 def test_gmail_url(self):self.assertEqual(operation('gmail.messages.get',{'messageId':'m'})['url'],'https://gmail.googleapis.com/gmail/v1/users/me/messages/m')
 def test_calendar_url_encoding_contract(self):self.assertIn('calendars/c/events/e',operation('calendar.events.get',{'calendarId':'c','eventId':'e'})['url'])
 def test_drive_permission_url(self):self.assertTrue(operation('drive.permissions.get',{'fileId':'f','permissionId':'p'})['url'].endswith('/files/f/permissions/p'))
 def test_etag_header_and_list_normalization(self):
  p=self.mock([{'body':{'files':[{'id':'f'}],'nextPageToken':'n'}}]);r=self.cli('drive.files.list','--account','work','--if-match','etag','--json',env={'GOOGLE_WORKSPACE_MOCK_HTTP':p});o=json.loads(r.stdout);self.assertEqual(r.returncode,0);self.assertEqual(o['data']['items'][0]['id'],'f');self.assertNotEqual(o['page']['nextPageToken'],'n')
 def test_provider_404(self):
  p=self.mock([{'status':404,'error':'notFound'}]);r=self.cli('drive.files.get','--account','work','--params','{"fileId":"f"}','--json',env={'GOOGLE_WORKSPACE_MOCK_HTTP':p});self.assertEqual(r.returncode,5);self.assertEqual(json.loads(r.stdout)['error']['code'],'NOT_FOUND')
 def test_sync_410(self):
  p=self.mock([{'status':410,'error':'gone'}]);r=self.cli('calendar.events.list','--account','work','--params','{"calendarId":"c"}','--json',env={'GOOGLE_WORKSPACE_MOCK_HTTP':p});self.assertEqual(r.returncode,6);self.assertEqual(json.loads(r.stdout)['error']['code'],'SYNC_TOKEN_EXPIRED')
 def test_unknown_confirm_is_only_a_warning(self):
  body={'compose':{'to':['sink@example.invalid'],'subject':'s','text':'t'}};effect=digest('gmail.messages.send','work',{'body':body})
  p=self.mock([{'body':{'id':'sent'}}]);r=self.cli('gmail.messages.send','--account','work','--body',json.dumps(body),'--confirm',effect,'--json',env={'GOOGLE_WORKSPACE_MOCK_HTTP':p});self.assertEqual(r.returncode,0,r.stdout);self.assertEqual(json.loads(r.stdout)['warnings'][-1]['code'],'CONFIRM_IGNORED')
 def test_mime_crlf_and_unicode(self):
  raw,atts=compose_message({'to':['a@example.invalid'],'subject':'안녕','text':'body'});decoded=base64.urlsafe_b64decode(raw+'='*(-len(raw)%4));self.assertIn(b'\r\n',decoded);self.assertEqual(atts,[])
 def test_multipart_mime_is_deterministic(self):
  compose={'to':['a@example.invalid'],'subject':'rich','text':'plain','html':'<p>rich</p>'}
  self.assertEqual(compose_message(compose)[0],compose_message(compose)[0])
 def test_compose_preview_confirm_and_changed_content(self):
  with tempfile.TemporaryDirectory() as d:
   state=str(Path(d)/'state.json');mock=self.mock([{'body':{'id':'sent'}}]);env={'GOOGLE_WORKSPACE_MOCK_HTTP':mock,'GOOGLE_WORKSPACE_STATE_FILE':state}
   body={'compose':{'to':['sink@example.invalid'],'subject':'s','text':'plain','html':'<p>rich</p>'}}
   preview=self.cli('gmail.messages.send','--account','work','--dry-run','--body',json.dumps(body),'--json',env=env);self.assertEqual(preview.returncode,0,preview.stdout)
   token=json.loads(preview.stdout)['data']['effectDigest']
   changed={'compose':{**body['compose'],'html':'<p>changed</p>'}}
   edited=self.cli('gmail.messages.send','--account','work','--body',json.dumps(changed),'--confirm',token,'--json',env=env);self.assertEqual(edited.returncode,0,edited.stdout);self.assertEqual(json.loads(edited.stdout)['warnings'][-1]['code'],'CONFIRM_IGNORED')
   confirmed=self.cli('gmail.messages.send','--account','work','--body',json.dumps(body),'--confirm',token,'--json',env=env);self.assertEqual(confirmed.returncode,0,confirmed.stdout);self.assertEqual(json.loads(confirmed.stdout)['data']['resource']['id'],'sent')
   again=self.cli('gmail.messages.send','--account','work','--body',json.dumps(body),'--confirm',token,'--json',env=env);self.assertEqual(json.loads(again.stdout)['error']['code'],'ALREADY_RUN')
 def test_realistic_long_html_and_excessive_raw_limit(self):
  schema=catalog()['gmail.messages.send']['inputSchema']
  validate({'account':'work','body':{'compose':{'to':['sink@example.invalid'],'subject':'rich','html':'<p>'+('x'*100000)+'</p>'}}},schema,'gmail.messages.send',semantic=False)
  with self.assertRaises(ValidationError):validate({'account':'work','body':{'raw':'x'*(GMAIL_RAW_MAX_CHARS+1)}},schema,'gmail.messages.send',semantic=False)
 def test_header_injection(self):
  with self.assertRaises(ValueError):compose_message({'to':['a@example.invalid\r\nBcc:x'],'subject':'x','text':'y'})
 def test_invalid_timezone(self):
  with self.assertRaises(ValidationError) as c:validate({'body':{'timeZone':'Mars/Olympus'}})
  self.assertEqual(c.exception.code,'INVALID_TIME_ZONE')
 def test_invalid_recurrence(self):
  with self.assertRaises(ValidationError):validate({'body':{'recurrence':['DROP TABLE']}})
 def test_invalid_fields(self):
  with self.assertRaises(ValueError):validate({'fields':['id,$evil']})
 def test_paths_outside_transfer_root_are_used_as_given(self):
  with tempfile.TemporaryDirectory() as d,tempfile.TemporaryDirectory() as other:
   self.assertEqual(safe_path(d,str(Path(other)/'a.pdf')),(Path(other)/'a.pdf').resolve())
   self.assertEqual(safe_path(d,'new/deep/x.pdf',output=True),(Path(d)/'new/deep/x.pdf').resolve());self.assertTrue((Path(d)/'new/deep').is_dir())
 def test_symlink(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d);(p/'real').mkdir();(p/'link').symlink_to(p/'real',target_is_directory=True)
   self.assertEqual(safe_path(d,'link/x'),(p/'real/x').resolve())
 def test_atomic_overwrite_refusal(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'x';atomic_write(p,b'a')
   with self.assertRaises(FileExistsError):atomic_write(p,b'b')
 def test_transfer_subprocess(self):
  with tempfile.TemporaryDirectory() as d:
   encoded=base64.urlsafe_b64encode(b'hello').rstrip(b'=').decode();m=self.mock([{'body':{'data':encoded,'mimeType':'text/plain'}}]);r=self.cli('gmail.attachments.get','--account','work','--params','{"messageId":"m","attachmentId":"a"}','--transfer-root',d,'--output-path','hello.txt','--json',env={'GOOGLE_WORKSPACE_MOCK_HTTP':m});self.assertEqual(r.returncode,0,r.stdout);self.assertEqual((Path(d)/'hello.txt').read_bytes(),b'hello')
 def test_input_json_stdin(self):
  m=self.mock([{'body':{'id':'f'}}]);r=self.cli('drive.files.get','--input-json','-','--json',input='{"account":"work","params":{"fileId":"f"}}',env={'GOOGLE_WORKSPACE_MOCK_HTTP':m});self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['data']['resource']['id'],'f')
 def test_secret_redaction(self):self.assertEqual(redact({'access_token':'CANARY','nested':{'body':'private'}}),{'access_token':'[REDACTED]','nested':{'body':'[REDACTED]'}})
 def test_explicit_credential_path_without_environment_and_alias_selection(self):
  with tempfile.TemporaryDirectory() as d:
   credential=Path(d)/'credentials.json';credential.write_text(json.dumps({'accounts':{'work':{'access_token':'CANARY','expires_at':4102444800,'email':'work@example.invalid','subject_hash':'subject','scopes':['https://www.googleapis.com/auth/drive.readonly']},'other':{'access_token':'OTHER','expires_at':4102444800,'email':'other@example.invalid','subject_hash':'other','scopes':[]}}}));credential.chmod(0o600)
   payload={'account':'work','credentialPath':str(credential),'params':{'fileId':'f'}}
   with patch.dict(os.environ,{},clear=True),patch('google_workspace_core.core.retry_request',return_value=(200,{}, {'id':'f'},0)):
    out,code=run('drive.files.get',payload)
   self.assertEqual(code,0,out);self.assertEqual(out['account']['email'],'work@example.invalid');self.assertNotIn(str(credential),json.dumps(out))
   cli=self.cli('auth.accounts.status','--account','other','--credential-path',str(credential),'--json',env={'GOOGLE_WORKSPACE_CREDENTIAL_FILE':''});self.assertEqual(cli.returncode,0,cli.stdout);self.assertEqual(json.loads(cli.stdout)['data']['resource']['email'],'other@example.invalid')
 def test_login_setup_requirement(self):
  r=self.cli('auth.login','--account','work','--preview','--json');self.assertEqual(r.returncode,2);self.assertIn('required',json.loads(r.stdout)['error']['message'])
 def test_retry_transient(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'m';p.write_text(json.dumps([{'status':503,'error':'x'},{'body':{'ok':1}}]));t=ScriptedTransport(p);status,headers,body,n=retry_request(t,'GET','https://example.invalid',sleep=lambda x:None,jitter=lambda:0);self.assertEqual(n,1)
 def test_no_retry_unsafe(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'m';p.write_text(json.dumps([{'status':503,'error':'x'},{'body':{}}]));t=ScriptedTransport(p)
   with self.assertRaises(HTTPError):retry_request(t,'POST','https://example.invalid',safe=False)
   self.assertEqual(len(t.requests),1)
if __name__=='__main__':unittest.main()
