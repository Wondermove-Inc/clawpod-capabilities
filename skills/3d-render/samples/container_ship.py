"""컨테이너선: 이른 아침 바다를 가르는 배, 두 컷 (9초). Waves that run, a wake, low sun, thousands of tonnes that move slowly."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from vehicles import sea, ship, wake
from spaces import expose, view
from callouts import caption

s = Studio('컨테이너선', '16:9', seconds=9, fps=24, unit='m')
s.samples = 48
V, CUT = 8.0, 4.6                                                       # metres a second: 16 knots
b = ship(s, L=190, logo='HANBIT LINE', hull='#17324F')
w = wake(s, 190, 29.5, (0, 0, .55))
sea(s, 1400, wind=8, swell=.8, color='#0A2B38')
run = s.group('배', b, w, at=(0, 0, 0))
s.move(run, (0, 9), by=(-V * 9, 0, 0), ease='line')
s.turn(b, (0, 9), deg=(.6, .25, 0), ease='even')                        # a hint of roll
s.sky(-66, 14, 1.)
s.tone('film', -.3); s.finish(bloom=.10)
view(s, (-210, -165, 62), (-30, 0, 9), 45, time=(0, CUT), path=[((-228, -150, 56), (-48, 0, 9))], ease='line')
view(s, (-190, -62, 6.5), (-88, 0, 15), 30, time=(CUT, 9), path=[((-204, -60, 7.5), (-116, 0, 15))], ease='line')
caption(s, '부산 → 하이퐁', (.06, .13), .062, '#FFFFFF', time=(.6, CUT - .1))
caption(s, '1,800 TEU · 닷새', (.06, .075), .03, '#FFFFFF', 'Medium', time=(.8, CUT - .1))
expose(s, .47)
s.render()
