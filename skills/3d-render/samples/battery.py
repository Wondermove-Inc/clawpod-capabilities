"""배터리가 전기를 내는 원리(방전): 리튬 이온은 분리막을 지나 양극으로, 전자는 같은 수만큼 바깥 전선을 돌아 전구를 켠다.
원자 층의 간격과 이온 크기는 같은 배율(흑연 층간 0.335 nm, 산화물 층간 0.475 nm), 각 부품의 두께는 실제 비율이 아니다."""
import math
import os
import random
import sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio, rrect, spline
from mathutils import Matrix, Vector
from callouts import callout, caption
from effects import along
from science import graphene
import numpy as np

A = 7.                                                              # studio units for 0.1 nm in the atomic layers
D, H, EDGE, INK = 104, 142, 60, '#1B2430'                           # depth, height, inner face of the electrodes
rnd = random.Random(4)
s = Studio('배터리', '16:9', seconds=11, fps=24)

# ---- negative side: copper foil and graphite, carbon sheets 0.335 nm apart
cu = s.box('구리박', 5, D + 16, H + 8, (-166, 0, 0), edge=1, mat='copper satin')
gz = [12 + 3.35 * A * i for i in range(6)]
graphite = [graphene(s, 100, D, 1.42 * A, (-111, 0, z), 'plastic gloss #2B3037', atom=4.6, stick=2.2) for z in gz]
# ---- positive side: layered oxide, octahedra sharing edges, slabs 0.475 nm apart; aluminium foil
al = s.box('알루미늄박', 5, D + 16, H + 8, (166, 0, 0), edge=1, mat='aluminium satin')
a, half = 2.87 * A, 1.05 * A


def slab(z):
    v, f = [], []
    for i in range(-3, 4):
        for j in range(-4, 5):
            x, y = a * math.sqrt(3) / 2 * i, a * (j + (i % 2) / 2)
            if abs(x) > 46 or abs(y) > D / 2 - 6:
                continue
            k, r = len(v), a / math.sqrt(3) * .985
            v += [(x + r * math.cos(math.radians(60 * q)), y + r * math.sin(math.radians(60 * q)), half if q % 2 else -half) for q in range(6)]
            f += [(k + 1, k + 3, k + 5), (k + 4, k + 2, k)] + [((k + q, k + (q + 1) % 6, k + (q + 2) % 6) if q % 2 == 0 else (k + (q + 2) % 6, k + (q + 1) % 6, k + q)) for q in range(6)]
    ob = s.mesh('산화물 층', v, f, 'plastic gloss #4660CC', (111, 0, z), smooth=0)
    m = ob.modifiers.new('edge', 'BEVEL')
    m.width, m.segments = .55 * s.u, 3
    return ob


oz = [22 + 4.75 * A * i for i in range(4)]
oxide = [slab(z) for z in oz]
# ---- separator: porous film, the ions go through the holes
holes, P = [], []
for _ in range(6000):
    y, z, r = rnd.uniform(-D / 2 + 3, D / 2 - 3), rnd.uniform(13, H - 5), rnd.uniform(5.2, 8.5)
    if all(math.hypot(y - q[0], z - q[1]) > r + q[2] + 4.4 for q in P) and len(P) < 44:
        P.append((y, z, r))
        holes.append([(y + r * math.cos(t) * rnd.uniform(.94, 1.06), z + r * math.sin(t) * rnd.uniform(.94, 1.06)) for t in np.linspace(0, 2 * math.pi, 14, endpoint=False)])
film = s.plate('분리막', rrect(D + 16, H + 8, 3, (0, H / 2)), 8, mat='plastic soft #FBFAF6', edge=1., holes=[spline(h, 6, True) for h in holes])
film.rotation_euler = (math.pi / 2, 0, math.pi / 2)
film.location.x = -4 * s.u

# ---- outer circuit and lamp
top = H + 78
wire = s.tube('전선', [(-166, 0, H + 4), (-166, 0, H + 40), (-150, 0, top - 6), (-120, 0, top), (-14, 0, top)], 4.2, mat='copper satin')
wire2 = s.tube('전선', [(14, 0, top), (120, 0, top), (150, 0, top - 6), (166, 0, H + 40), (166, 0, H + 4)], 4.2, mat='copper satin')
cap = s.lathe('소켓', [(0, 0), (15, 0, 2), (15, 14, 2), (12, 18, 2), (0, 18)], (0, 0, top - 8), 'plastic matt #23282E')
bulb = s.lathe('전구', [(10.5, 0), (11, 6), (17, 17), (22, 30), (20, 43), (11, 52), (0, 55)], (0, 0, top + 9), 'glass', smooth=True, wall=None)
coil = [(-6, 0, top + 14), (-6.5, 0, top + 30)] + [(-6.5 + 13 * i / 40, 2.4 * math.sin(i * .785), top + 33 + 2.4 * math.cos(i * .785)) for i in range(41)] + [(6.5, 0, top + 30), (6, 0, top + 14)]
glow = s.mat('flat #FFC266').copy()
s.tube('필라멘트', coil, 1.5, mat=glow)
em = next(n for n in glow.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength']
shine = s.ball('불빛', 15, (0, 0, top + 25.5), glow)                # the light the filament gives to the room
shine.visible_camera = shine.visible_transmission = shine.visible_glossy = False
for side in (-1, 1):
    s.cyl('단자', 7, 8, (19 * side, 0, top), mat='brass').rotation_euler = (0, math.pi / 2 * side, 0)

# ---- lithium ions and electrons: one electron through the wire for every ion through the film
N, START, WAY = 30, 1.6, 3.1
order = sorted(range(len(P)), key=lambda i: rnd.random())
loop = along([(-166, 0, H + 6), (-166, 0, H + 40), (-150, 0, top - 6), (-120, 0, top), (0, 0, top), (120, 0, top), (150, 0, top - 6), (166, 0, H + 40), (166, 0, H + 6)])
sites = [(x, y, k) for k in range(5) for x in (-140, -118, -96, -74) for y in (-37, -12, 13, 38)]
ends = [(x, y, k) for k in range(3) for x in (74, 91, 108, 125, 142) for y in (-38, -19, 0, 19, 38)]
rnd.shuffle(sites), rnd.shuffle(ends)
ions = []
for i in range(N):
    x0, y0, k0 = sites[i]
    x1, y1, k1 = ends[i]
    z0, z1 = (gz[k0] + gz[k0 + 1]) / 2, (oz[k1] + oz[k1 + 1]) / 2
    # nearest free hole
    h = min(P, key=lambda q: math.hypot(q[0] - (y0 + y1) / 2, q[1] - (z0 + z1) / 2) + 40 * (q in [w[1] for w in ions[-6:]]))
    ion = s.ball('리튬 이온', 1.52 * A, mat='plastic gloss #FF6B2C')
    ion.data.transform(Matrix.Translation((0, 0, -.76 * A * s.u)))
    way = along([(x0, y0, z0), (-54, y0, z0), (-22, h[0], h[1]), (22, h[0], h[1]), (56, y1, z1), (x1, y1, z1)])
    t0 = START + i * (8.3 - WAY) / N * 1.25
    g = s._ramp((t0, t0 + WAY), 'even')
    ph = rnd.random() * 6
    s.follow(ion, 'location', lambda t, w=way, g=g, p=ph: (w(g(t)) + Vector((0, 1.0 * math.sin(5 * t + p), .8 * math.sin(6.3 * t + p)))) * s.u)
    ions.append((ion, h))
    e = s.ball('전자', 7.5, mat='glow #FFE15A x5')
    e.data.transform(Matrix.Translation((0, 0, -3.75 * s.u)))
    ge = s._ramp((t0, t0 + WAY), 'line')
    s.follow(e, 'location', lambda t, g=ge: loop(g(t)) * s.u)
    s.show(e, t0, t0 + WAY)
s.follow(em, 'default_value', lambda t: .5 + 60 * min(1, max(0, (t - START - WAY * .5) / .5)))

everything = [cu, al, wire, bulb, *graphite, *oxide]
s.stage('soft', everything, color='#DCE4EA', power=.7)
s.camera(everything, lens=60, turn=-24, up=13, fill=.86, place=(.5, .47), time=(0, 4.2), to={'turn': -14, 'fill': .9}, ease='even')
near = s.box('화면', 110, 70, 84, (-14, 0, 50))                     # only a frame for the camera
s.camera(near, lens=48, turn=-34, up=15, fill=.9, place=(.52, .32), time=(4.2, 7.4), to={'turn': -20, 'fill': .96}, ease='even')
s.remove(near)
s.camera(everything, lens=60, turn=26, up=11, fill=.76, place=(.5, .56), time=(7.4, 11), to={'turn': 14, 'fill': .80}, ease='even')
one = (.5, 4.1)
callout(s, graphite[5], '음극 · 흑연', '리튬이 층 사이에 들어 있다', at=(.06, .60), time=one, color=INK, size=.046)
callout(s, film, '분리막', '이온만 지나간다', at=(.42, .07), time=one, color=INK, size=.046)
callout(s, oxide[3], '양극 · 층상 산화물', '리튬이 들어갈 빈자리', at=(.755, .60), time=one, color=INK, size=.046)
caption(s, '리튬 이온 Li⁺', (.06, .87), .055, '#C6420C', 'Bold', time=(4.7, 7.3))
caption(s, '분리막의 구멍을 지나 양극으로', (.06, .81), .034, INK, 'Medium', time=(4.9, 7.3))
caption(s, '전자는 바깥 전선으로 돌아 전구를 켠다', (.06, .11), .05, INK, 'Bold', time=(7.9, 99))
caption(s, '이온 하나에 전자 하나. 부품 두께는 실제 비율이 아님', (.06, .055), .03, '#5A6673', 'Medium', time=(8.2, 99))
s.finish(bloom=.5)
s.samples = 40
s.render()
