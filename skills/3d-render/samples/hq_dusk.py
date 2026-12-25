"""사옥 외관: 비 갠 뒤 노을에서 불 켜진 저녁까지 (9초). A building with real rooms behind the glass, wet street, trees, low sun and clouds that also show in the glass."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import *
from spaces import board, expose, pane, panel, tree, view
from exteriors import *
from vehicles import car, drive

s = Studio('사옥', '16:9', seconds=9, fps=24, unit='m')
s.samples = 48
hq = building(s, 36, 17, 7, at=(0, 0, .15), style='fins', lobby=5.6)
building(s, 20, 14, 5, at=(-36, 3, .15), style='brick', seed=4)
building(s, 22, 16, 10, at=(38, 9, .15), style='grid', seed=5)
skyline(s, 85, 330, 82, (0, 19), gap=(-75, 60), density=0, haze=.10)                    # a park and trees behind: no blank blocks
street(s, -21.5, 9.5, cross=-23)
paving(s, 90, 8.6, (0, -12.8, .15)); wet = s.mat('granite #8F8A82', Coat_Weight=0.)
puddle = Nodes(wet.node_tree); damp = puddle.map(puddle('TexNoise', Vector=puddle('TexCoord').outputs['Object'], Scale=.22, Detail=5.).outputs[0], .40, .62)
puddle.put(shader(wet), 'Roughness', puddle.mixf(damp, .42, .06))              # rain has just stopped: dry and wet patches
paving(s, 90, 22, (0, -42.4, .15), mat=wet); paving(s, 90, 34, (0, 8.5, .148), mat='granite #A9A49B')
# the entrance: canopy with light under it, a portal with glass doors, warm floor in front
EX, dark = 3.0, 'aluminium satin #3A3632'
s.box('캐노피', 8.4, 4.2, .28, (EX, -10.5, 3.55), edge=.02, mat=dark); soffit = s.box('캐노피 등', 7.8, 3.6, .02, (EX, -10.5, 3.53), edge=0, mat='glow #FFDDB0 x2.2')
for x in (-3.9, 3.9):
    s.box('기둥', .16, .16, 3.4, (EX + x, -12.3, .15), edge=.01, mat=dark)
s.box('포털', 4.6, .5, 3.4, (EX, -8.62, .15), edge=.02, mat='walnut'); s.box('포털 속', 3.9, .54, 3.0, (EX, -8.62, .15), edge=.0, mat='oak')
for x in (-1.45, -.48, .48, 1.45):
    s.box('문', .9, .04, 2.6, (EX + x, -8.92, .17), edge=.002, mat=pane(s)); s.box('문틀', .05, .07, 2.7, (EX + x - .46, -8.93, .15), edge=.004, mat=dark)
s.box('문틀', 3.9, .07, .3, (EX, -8.93, 2.85), edge=.004, mat=dark)
door = panel(s, '입구 빛', (EX, -10.5, 3.45), (EX, -10.5, 0), (7.6, 3.4), 520, '#FFD9A8', mirror=False)
sign = s.text('HANBIT', 1.35, .12, 'ExtraBold', (EX, -12.68, 3.92), s.mat('glow #FFF4E4 x2.2', Base_Color='#F4F6F8'), edge=.01)

for i, x in enumerate((-27, -15.5, 16.5, 28)):
    s.put(tree(s, 7.5, seed=1 + i % 3, dense=.75), (x, -15.2, .15), i * 77, .92 + .06 * (i % 3))
for x, w in ((-9.5, 8.5), (9.5, 8.5)):                                   # planters
    s.box('화단', w, 1.7, .45, (x, -12.6, .15), edge=.02, mat='granite #8C8983')
    hedge(s, w - .3, 1.3, .55, (x, -12.6, .55), seed=int(x + 20))
for x in (-9.5, 9.5):
    s.put(tree(s, 4.6, kind='slim', seed=7, dense=.35, leaf='#7D8F45'), (x, -12.6, .5), x * 9)
for i in range(3):
    board(s, (2.0, .45, .07), (-3.5 + i * 3.5, -13.6, .55), 'walnut', edge=.006); s.box('벤치', 1.7, .38, .40, (-3.5 + i * 3.5, -13.6, .15), edge=.01, mat='granite #8C8983')
lamps = [lamp_post(s, (x, -15.4, .15), power=2600) for x in (-21, -9, 3, 10, 22)]
a = car(s, paint='car #B9BEC4'); drive(s, a, [(-3, (-50, -23.9, 0)), (11, (52, -23.9, 0))], ease='line')
b = car(s, paint='car #1D2B3E'); drive(s, b, [(-1, (62, -19.2, 0)), (14, (-70, -19.2, 0))], ease='line')

sun = open_air(s, -38, 9, clouds=.75)
view(s, (-29, -46, 1.7), (4.0, 0, 16.6), 22.5, path=[((-25, -44.5, 1.7), (3.6, 0, 16.8))])
evening_city(s, sun, (-2.5, 7.2), [*lamps, sign, soffit, door], path=((-38, 9), (-52, 4), (-64, 0)))
expose(s, .5)
s.render()
