"""DNA 구조(교육용): B형 이중나선을 실제 비율로. 폭 2 nm, 한 바퀴 3.4~3.6 nm(염기쌍 10.5개), 오른쪽 감기, 넓은 홈과 좁은 홈, A-T 수소 결합 2개, G-C 3개."""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'kit'))
from render3d import Studio
from callouts import callout, caption, dimension
from science import dna

NM = 24                                                             # studio units for one nanometre
s = Studio('DNA', '4:5')
d = dna(s, 'GATTACAGCTTGCCATGACGTCAAT', NM)
helix = d['all']
s.put(helix, turn=62)
s.stage('soft', helix, color='#E6ECF2')
s.remove(*s.stage_parts)                                            # it hangs in light, no floor
s.stage_parts = []
s.world('#DDE6EE', .95, top='#F7FAFC')
s.camera(helix, lens=85, up=2, fill=.80, place=(.5, .47), fstop=0)
INK, SOFT = '#17212B', '#5B6875'
caption(s, 'DNA 이중나선', (.07, .925), .05, INK, 'ExtraBold')
caption(s, '염기 25쌍, 실제 비율', (.07, .89), .024, SOFT, 'Medium')
turn = .34 * NM * 10.5
z0 = .8 * .34 * NM + .34 * NM * 7
dimension(s, (NM * 1.0, 0, z0), (NM * 1.0, 0, z0 + turn), '한 바퀴 3.6 nm · 10.5쌍', off=(.15, 0), color=INK)
dimension(s, (-NM, 0, 0), (NM, 0, 0), '폭 2 nm', off=(0, -.035), color=INK)
pairs = d['pairs']
callout(s, pairs[19][0], 'G와 C', '초록과 파랑 · 수소 결합 3개', at=(.07, .72), color=INK)
callout(s, pairs[10][0], 'A와 T', '빨강과 노랑 · 수소 결합 2개', at=(.07, .44), color=INK)
s.samples = 256
s.render()
