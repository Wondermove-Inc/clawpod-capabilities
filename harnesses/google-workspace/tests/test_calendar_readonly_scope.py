"""calendar.readonly scope expansion in enforce() (0.4.8), checked against the Calendar API v3 reference."""
from __future__ import annotations
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from google_workspace_core.scopes import enforce
from google_workspace_core.core import SCOPES

CAL='https://www.googleapis.com/auth/calendar'
CAL_RO='https://www.googleapis.com/auth/calendar.readonly'
CAL_EVENTS='https://www.googleapis.com/auth/calendar.events'

RO_ALLOWED=(
 'calendar.read','calendar.events.list','calendar.events.get','calendar.events.instances',
 'calendar.calendarList.list','calendar.calendarList.get','calendar.calendars.get',
 'calendar.settings.list','calendar.settings.get','calendar.colors.get','calendar.freebusy.query',
)
EVENT_WRITES=tuple('calendar.events.'+a for a in ('insert','update','patch','delete','import','quickAdd','move','watch'))
ACL_READS=('calendar.acl.list','calendar.acl.get')
OTHER_WRITES=(
 *('calendar.acl.'+a for a in ('insert','update','patch','delete','watch')),
 *('calendar.calendarList.'+a for a in ('insert','update','patch','delete','watch')),
 *('calendar.calendars.'+a for a in ('insert','update','patch','delete','clear','transferOwnership')),
 'calendar.channels.stop',
)
RO_DENIED=EVENT_WRITES+ACL_READS+OTHER_WRITES

class CalendarReadonlyScopeTests(unittest.TestCase):
 def test_calendar_read_preset_requests_calendar_readonly(self):
  self.assertEqual(SCOPES['calendar-read'],[CAL_RO])

 def test_calendar_readonly_allows_doc_confirmed_reads(self):
  for c in RO_ALLOWED:
   with self.subTest(command=c):
    self.assertTrue(enforce(c,[CAL_RO]))

 def test_calendar_readonly_denies_writes_and_acl(self):
  for c in RO_DENIED:
   with self.subTest(command=c):
    with self.assertRaises(PermissionError):enforce(c,[CAL_RO])

 def test_full_calendar_scope_unchanged(self):
  for c in RO_ALLOWED+RO_DENIED:
   with self.subTest(command=c):
    self.assertTrue(enforce(c,[CAL]))

 def test_calendar_events_scope_unchanged(self):
  for c in ('calendar.read','calendar.events.list','calendar.events.get','calendar.events.instances')+EVENT_WRITES:
   with self.subTest(command=c):
    self.assertTrue(enforce(c,[CAL_EVENTS]))
  for c in ('calendar.calendarList.list','calendar.acl.list','calendar.freebusy.query'):
   with self.subTest(command=c):
    with self.assertRaises(PermissionError):enforce(c,[CAL_EVENTS])

if __name__=='__main__':unittest.main()
