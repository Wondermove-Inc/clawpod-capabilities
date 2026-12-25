"""광장 조형물 시안: 진짜 사진 속 빈 원형 단 위에 조형물을 세운다. 바닥 블록 네 귀퉁이(1 m x 2.25 m)에서 렌즈와 카메라 자리를 계산하므로 크기와 원근이 실제와 같다.
사진: Poly Haven, Round Platform (CC0)."""
import math
import os
import sys; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'kit'))
from render3d import Studio
from footage import photo, photo_size

PIC = os.path.join(HERE, 'media', 'plaza.jpg')
s = Studio('광장조형물', photo_size(PIC), unit='m')
# Corners of a field of 4 x 9 paving blocks (25 cm each), read off the photo in pixels: front left, front right, back right, back left.
W, H = 1920, 1280
corners = [(x / W, 1 - y / H) for x, y in ((882, 1254.8), (1270, 1262.4), (1196, 1039.6), (935.2, 1037.2))]
P = photo(s, PIC, corners, size=(4 * .25, 9 * .25))

# The round step that is there already: it takes the shadow.
C, STEP = (-.55, 9.7), .42
step = s.cyl('단', 11.5, STEP, (*C, 0), edge=.03)

# The new thing: a ribbon that runs through itself three times (trefoil knot), 3.6 m high.
pts = []
for i in range(480):
    a = 2 * math.pi * i / 480
    r = 1 + .42 * math.cos(3 * a)
    pts.append((r * math.cos(2 * a), .44 * math.sin(3 * a), r * math.sin(2 * a)))
knot = s.tube('매듭', pts, .46, (0, 0, 0), 'carpaint #E2401F', smooth=False, closed=True)
lo, hi = s.bounds(knot)
k = 3.35 / (hi[2] - lo[2])
knot.scale = (k,) * 3
knot.rotation_euler = (0, 0, math.radians(24))
lo, hi = s.bounds(knot)
knot.location = ((C[0]) * s.u, C[1] * s.u, (STEP + .17 - lo[2]) * s.u)
s.cyl('받침', 1.7, .22, (*C, STEP), edge=.02, mat='steel satin')

P.light(sun=(-60, 38), strength=.8, soft=11, sky=.85, shadow=step)
s.samples = 256
s.render()
