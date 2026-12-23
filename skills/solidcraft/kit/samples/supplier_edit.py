"""받은 STEP 고치기: 협력사 펌프 받침의 안지름을 넓히고 고정나사 구멍과 배수 홈을 더한 뒤 변경도를 만든다."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from sckit import Design

here = Path(__file__).resolve().parent
d = Design.open(here / 'pump-base.step', name='펌프 받침', material='GC200', org='한빛펌프', by='임수빈', no='HP-203', rev='B', out=sys.argv[1] if len(sys.argv) > 1 else 'out')
d.describe()                                                             # 받은 파일이 무엇인지 먼저 말한다
p = d.parts[0]
p.name_ko('펌프 받침', no='HP-203')

p.hole((0, 0), 52, all=True)                                             # Ø48 → Ø52, 위쪽 Ø56 자리는 그대로
p.hole((0, 24), 'M6', kind='tap', face='-y')                             # 앞쪽 고정나사: 바깥에서 안지름까지
p.box(40, 14, 3, at=(60, 0, 0), cut=True)                                # 바닥 배수 홈
d.check(overhang=False)

d.change_drawing(p, why=['펌프 몸통이 도는 것을 막음', '새 펌프 몸통이 Ø51.8', '고인 물을 빼냄'], names={3: '바닥 배수 홈 14×3'}, views=('top', 'front', 'right', 'iso'))     # 순서는 d.changes(p)가 알려 준다
d.drawing(p, title='펌프 받침')
d.save()
d.export()
