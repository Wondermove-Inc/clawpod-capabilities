"""로봇 팔레타이징 셀: 컨베이어로 들어온 상자를 로봇이 쌓는다 (10초, 두 컷). The arm really reaches: joint angles are solved from where the boxes are."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from industry import *
from spaces import expose, view
from callouts import caption

s = Studio('로봇 셀', '16:9', seconds=10, fps=24, unit='m')
s.samples = 48
hall(s, 34, 26, 7.5, back=9, bays=6, floor='#9BA8A4')

EVERY, SPEED, START = 2.4, .55, .9
PICK, STACK = (-1.45, -.55), (1.45, -.45)
BW, BD, BH, TOP, PAL = .46, .34, .29, .75, .146
robot = Robot(s, (0, .35, 0), color='#F3F3F1', accent='#E8501E', brand='HANBIT', foot=.32)
conveyor(s, 7.0, .56, TOP, (PICK[0] + .36 - 7.0, PICK[1], 0), speed=SPEED, accent='#2B2E32')
s.box('스토퍼', .03, .5, .12, (PICK[0] + .30, PICK[1], TOP - .02), edge=.006, mat='plastic matt #E8501E')

pallet(s, (*STACK, 0))
box = lambda: carton(s, BW, BD, BH, logo='한빛식품')
spots = [(STACK[0] + (i - 1) * .352, STACK[1] + (j - .5) * .474, PAL + k * (BH + .001)) for k in range(4) for j in (1, 0) for i in (2, 1, 0)]
for q in spots[:14]:
    s.put(box(), q, 90)
jobs = []
for i in range(9):
    b = box()
    t = START + i * EVERY - .25                                         # there a moment before the arm comes down
    ride(s, b, [(t - 9.6 / SPEED * .6, (PICK[0] - 9.6 * .6, PICK[1], TOP)), (t, (*PICK, TOP))], ease='line')
    if i < 5:
        q = spots[14 + i]
        jobs.append((b, (*PICK, TOP + BH), (q[0], q[1], q[2] + BH), 90))
robot.pick_place(jobs, START, EVERY, lift=.42)

# the cell around it
fence(s, [(-5.4, 2.7), (4.0, 2.7), (4.0, .8)], 2.0)
cabinet(s, (3.0, 2.15, 0)); cabinet(s, (3.85, 3.5, 0), w=1.2)
floor_line(s, [(.72, -1.2), (2.18, -1.2), (2.18, .3), (.72, .3)], .06, closed=True)
floor_line(s, [(-7, -2.35), (7, -2.35)], .10)
for x in (.40, 2.62):
    s.box('라이트 커튼', .07, .07, 1.5, (x, -1.45, 0), edge=.01, mat='plastic matt #F2B705'); s.box('센서', .04, .02, 1.25, (x, -1.49, .15), edge=.004, mat='plastic gloss #1A1B1D')
for i, x in enumerate((5.6, 7.1, 8.6)):                                 # finished pallets behind
    pallet(s, (x, 3.6, 0))
    for q in spots:
        s.put(box(), (x + q[0] - STACK[0], 3.6 + q[1] - STACK[1], q[2]), 90)
    s.box('랩', 1.09, .98, BH * 4 + .01, (x, 3.6, PAL), edge=.02, mat='glass frosted #F4FAFC')
rack(s, 4, 3, (-10.5, 7.2, 0), w=2.7, seed=3); rack(s, 3, 3, (1.0, 7.2, 0), w=2.7, seed=5)
a = amr(s); st = pallet(s, (0, 0, .27)); st.parent = a
for q in spots[:12]:
    c = s.put(box(), (q[0] - STACK[0], q[1] - STACK[1], q[2] + .27), 90); c.parent = a
ride(s, a, [(-2, (-9, 4.9, 0)), (12, (9, 4.9, 0))], 'line')

view(s, (-2.7, -5.7, 1.75), (.05, 0, 1.12), 30, time=(0, 5.65), path=[((-2.1, -5.1, 1.60), (.05, 0, 1.15))], fstop=4, focus=(0, -.3, 1.2))
view(s, (2.15, -3.15, 2.0), (.95, -.3, 1.12), 32, time=(5.65, 10), path=[((1.75, -3.25, 1.82), (.95, -.3, 1.12))], fstop=3.2, focus=(1.4, -.5, 1.0))
expose(s, .55)
caption(s, '분당 25상자', (.06, .13), .062, '#FFFFFF', time=(.6, 5.3))
caption(s, '2.4초에 한 상자, 사람이 들지 않습니다', (.06, .075), .028, '#FFFFFF', 'Medium', time=(.8, 5.3))
s.render()
