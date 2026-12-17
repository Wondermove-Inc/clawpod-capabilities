"""calendar.readonly scope expansion, colors.get scope, and acl.get rule in enforce() (0.4.8), checked against the Calendar API v3 reference."""
from __future__ import annotations
import io,json,os,sys,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from google_workspace_core.scopes import enforce,missing_scopes
from google_workspace_core.core import SCOPES
from google_workspace_core import core
import google_workspace

CAL='https://www.googleapis.com/auth/calendar'
CAL_RO='https://www.googleapis.com/auth/calendar.readonly'
CAL_EVENTS='https://www.googleapis.com/auth/calendar.events'
CAL_SETTINGS='https://www.googleapis.com/auth/calendar.settings.readonly'
CAL_LIST_RO='https://www.googleapis.com/auth/calendar.calendarlist.readonly'
CAL_LIST='https://www.googleapis.com/auth/calendar.calendarlist'
CAL_ACL_RO='https://www.googleapis.com/auth/calendar.acls.readonly'
CAL_ACL='https://www.googleapis.com/auth/calendar.acls'

RO_ALLOWED=(
 'calendar.read','calendar.events.list','calendar.events.get','calendar.events.instances',
 'calendar.calendarList.list','calendar.calendarList.get','calendar.calendars.get',
 'calendar.settings.list','calendar.settings.get','calendar.colors.get','calendar.freebusy.query',
 'calendar.acl.get',
)
EVENT_WRITES=tuple('calendar.events.'+a for a in ('insert','update','patch','delete','import','quickAdd','move','watch'))
ACL_READS=('calendar.acl.list','calendar.acl.get')
ACL_WRITES=tuple('calendar.acl.'+a for a in ('insert','update','patch','delete','watch'))
OTHER_WRITES=(
 *ACL_WRITES,
 *('calendar.calendarList.'+a for a in ('insert','update','patch','delete','watch')),
 *('calendar.calendars.'+a for a in ('insert','update','patch','delete','clear','transferOwnership')),
 'calendar.channels.stop',
)
RO_DENIED=EVENT_WRITES+('calendar.acl.list',)+OTHER_WRITES

class CalendarReadonlyScopeTests(unittest.TestCase):
 def test_calendar_read_preset_requests_calendar_readonly(self):
  self.assertEqual(SCOPES['calendar-read'],[CAL_RO])

 def test_calendar_readonly_allows_doc_confirmed_reads(self):
  for c in RO_ALLOWED:
   with self.subTest(command=c):
    self.assertEqual(missing_scopes(c,[CAL_RO]),[])

 def test_calendar_readonly_denies_writes_and_acl_list(self):
  for c in RO_DENIED:
   with self.subTest(command=c):
    self.assertTrue(missing_scopes(c,[CAL_RO]))

 def test_full_calendar_scope_unchanged(self):
  for c in RO_ALLOWED+RO_DENIED:
   with self.subTest(command=c):
    self.assertEqual(missing_scopes(c,[CAL]),[])

 def test_calendar_events_scope_unchanged(self):
  for c in ('calendar.read','calendar.events.list','calendar.events.get','calendar.events.instances')+EVENT_WRITES:
   with self.subTest(command=c):
    self.assertEqual(missing_scopes(c,[CAL_EVENTS]),[])
  for c in ('calendar.calendarList.list','calendar.acl.list','calendar.freebusy.query'):
   with self.subTest(command=c):
    self.assertTrue(missing_scopes(c,[CAL_EVENTS]))

class ColorsGetScopeTests(unittest.TestCase):
 # https://developers.google.com/workspace/calendar/api/v3/reference/colors/get
 def test_settings_readonly_alone_is_denied(self):
  self.assertTrue(missing_scopes('calendar.colors.get',[CAL_SETTINGS]))

 def test_doc_listed_scopes_are_allowed(self):
  for s in (CAL_RO,CAL_LIST_RO,CAL_LIST,CAL):
   with self.subTest(scope=s):
    self.assertEqual(enforce('calendar.colors.get',[s]),[CAL_LIST_RO])

 def test_calendar_events_still_denied(self):
  self.assertTrue(missing_scopes('calendar.colors.get',[CAL_EVENTS]))

 def test_settings_commands_still_accept_settings_readonly(self):
  for c in ('calendar.settings.list','calendar.settings.get'):
   with self.subTest(command=c):
    self.assertEqual(missing_scopes(c,[CAL_SETTINGS]),[])

class AclScopeTests(unittest.TestCase):
 # acl.get accepts calendar.readonly; acl.list does not:
 # https://developers.google.com/workspace/calendar/api/v3/reference/acl/get
 # https://developers.google.com/workspace/calendar/api/v3/reference/acl/list
 def test_acl_get_allowed_with_calendar_readonly(self):
  self.assertEqual(enforce('calendar.acl.get',[CAL_RO]),[CAL_ACL_RO])

 def test_acl_list_and_writes_denied_with_calendar_readonly(self):
  for c in ('calendar.acl.list',)+ACL_WRITES:
   with self.subTest(command=c):
    self.assertTrue(missing_scopes(c,[CAL_RO]))

 def test_acl_reads_allowed_with_acl_and_full_scopes(self):
  for s in (CAL_ACL_RO,CAL_ACL,CAL):
   for c in ACL_READS:
    with self.subTest(scope=s,command=c):
     self.assertEqual(enforce(c,[s]),[CAL_ACL_RO])

class _FakeProvider:
 scopes=[]
 def __init__(self,*a,**k):self.resolved_alias=None
 def token(self,account):return 'synthetic-test-token',{'email':'fake@example.invalid','subject_hash':'fake','scopes':list(self.scopes)}

class _FakeTransport:
 def request(self,method,url,headers=None,query=None,body=None,timeout=30):return 200,{},{}

class HarnessPathScopeTests(unittest.TestCase):
 """Drive the CLI entrypoint so the command name reaches enforce() exactly as in production."""
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup)
  env={'GOOGLE_WORKSPACE_STATE_FILE':os.path.join(self.d.name,'state.json'),'GOOGLE_WORKSPACE_BINDING_ROOT':os.path.join(self.d.name,'bindings')}
  for k in ('GOOGLE_WORKSPACE_MOCK_HTTP','GOOGLE_WORKSPACE_ACCOUNT'):env[k]=''
  p=mock.patch.dict(os.environ,env);p.start();self.addCleanup(p.stop)
  for k in ('GOOGLE_WORKSPACE_MOCK_HTTP','GOOGLE_WORKSPACE_ACCOUNT'):os.environ.pop(k,None)
  for target,value in (('CredentialProvider',_FakeProvider),('Transport',_FakeTransport)):
   p=mock.patch.object(core,target,value);p.start();self.addCleanup(p.stop)
  self.seen=[];real=core.enforce
  def spy(command,granted,safety=()):
   self.seen.append(command);return real(command,granted,safety)
  p=mock.patch.object(core,'enforce',spy);p.start();self.addCleanup(p.stop)

 def cli(self,command,scopes,params=None):
  _FakeProvider.scopes=scopes;buf=io.StringIO();argv=[command,'--json']
  if params is not None:argv+=['--params',json.dumps(params)]
  with redirect_stdout(buf):google_workspace.main(argv)
  return json.loads(buf.getvalue())

 def test_acl_get_passes_gate_with_calendar_readonly(self):
  out=self.cli('calendar.acl.get',[CAL_RO],{'calendarId':'primary','ruleId':'r'})
  self.assertEqual(self.seen,['calendar.acl.get'])
  self.assertTrue(out['ok'],out)

 def test_acl_list_sent_with_warning_under_calendar_readonly(self):
  out=self.cli('calendar.acl.list',[CAL_RO],{'calendarId':'primary'})
  self.assertEqual(self.seen,['calendar.acl.list'])
  self.assertTrue(out['ok'],out)   # never refused locally: Google decides
  self.assertIn('SCOPE_MAY_BE_MISSING',[w['code'] for w in out['warnings']])

 def test_colors_get_passes_gate_with_calendar_readonly(self):
  out=self.cli('calendar.colors.get',[CAL_RO])
  self.assertEqual(self.seen,['calendar.colors.get'])
  self.assertTrue(out['ok'],out)

 def test_colors_get_sent_with_warning_under_settings_readonly(self):
  out=self.cli('calendar.colors.get',[CAL_SETTINGS])
  self.assertEqual(self.seen,['calendar.colors.get'])
  self.assertTrue(out['ok'],out)
  self.assertIn('SCOPE_MAY_BE_MISSING',[w['code'] for w in out['warnings']])

if __name__=='__main__':unittest.main()
