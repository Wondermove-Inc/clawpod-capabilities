"""제주도 지형 모형: 공개 표고 자료로 만든 실제 지형. 높이는 3배로 과장했고 그 사실을 그림에 적는다."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import callout, caption
from data3d import terrain

s = Studio('제주지형', '16:9')
g = terrain(s, 33.345, 126.555, (84, 55), width=420, look=[(0, '#3F6147'), (.10, '#5C774C'), (.28, '#8A8A58'), (.5, '#80623F'), (.75, '#5F4537'), (1, '#D9D1C4')], exaggerate=3, foot=16, grid=1000)
s.stage('soft', g.ob, color='#E9E4DA')
s.lights['key'].data.energy *= .45
s.sun(-68, 24, .95, 'sun', 1.2)                                     # low light draws the shape of the land
s.camera(g.ob, lens=75, turn=-24, up=33, fill=.92, place=(.5, .45), fstop=0)
INK = '#1F2A2E'
caption(s, '제주도', (.05, .87), .075, INK, 'ExtraBold')
caption(s, '높이 3배 과장', (.05, .825), .026, '#5C6764', 'Medium')
for name, sub, lat, lon, at in (('한라산 백록담', '1,947 m', 33.3617, 126.5333, (.47, .90)), ('성산일출봉', '182 m', 33.4588, 126.9425, (.80, .80)), ('산방산', '395 m', 33.2411, 126.3131, (.10, .20))):
    callout(s, g.at(lat, lon, .3), name, sub, at=at, color=INK)
caption(s, '표고: Mapzen/AWS Terrain Tiles(SRTM 등 공개 자료)', (.62, .05), .02, '#6A7370', 'Medium')
print('· highest point in the data', round(float(g.h.max())), 'm')
s.samples = 256
s.render()
