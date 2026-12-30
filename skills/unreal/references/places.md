# 자연과 도시

## 자연: 숲, 호수, 산, 들

견본 `samples/lake.py`: 새벽 호수와 사슴, 물안개. 어두운 폐허와 숲은 `samples/trailer.py`. 역사 거리, 궁궐, 관광지의 큰 그림은 `samples/wanderer.py`와 [넓은 컷](trailers.md#넓은-컷).

1. **땅은 하나로, 굴곡은 세 겹.** `Land(…, hills=((4200, 420), (260, 22), (70, 5)), shape=함수)`. `shape(x, y, h)`에서 호수 자리를 물 높이(z=0) 아래로 내리고 먼 곳은 올려 산등성이로 막는다. 지평선에 땅끝이 보이면 가짜다.
2. **재질보다 심은 것이 땅을 만든다.** 바위 → 쓰러진 나무 → 덤불 → 풀 → 큰 나무 차례로 `scatter`. 풀은 `clump=.35~.5`로 뭉치게, 카메라 앞 2m는 `avoid`로 비운다. `where=lambda x, y: L.h(x, y) > 8`이면 물 밖에만.
3. **나무는 Megaplants.** `L.forest(…)`가 하나씩 심는다. 가까운 것 60~200그루. **잎이 없고 가지만 보이면** 프로젝트에 식물 설정이 꺼진 것이다: `ue.py new 프로젝트`를 한 번 돌리고 편집기를 다시 켠다. 처음 쓰는 나무는 한 번 몇 분 준비한다.
4. **물** `w.box("물", (24000, 18000, 4), …, mat="water #2F4B46 calm 1400")`. `calm`은 거울, `rough`는 바람 부는 물. 물가는 바위와 풀로 경계를 숨긴다.
5. **빛은 해 뜬 직후.** 해 높이 6~14도를 카메라 앞쪽 옆에 두면 풀과 털의 가장자리가 빛난다. `fog(w, .02, .16, …, anis=.75)`에 `mist`를 물 위에 깔면 빛줄기가 보인다. 한낮의 파란 하늘은 게임 화면처럼 보인다.
6. **살아 있는 것 하나.** 사슴, 새, 걸어가는 사람. 멀리, 역광으로. 받은 동물의 털은 가까이서 약하다.

## 도시와 거리

견본 `samples/night_city.py`: 비 오는 네온 거리. 건물은 City Sample Buildings(15GB, 언리얼로 만든 결과물에만).

```python
from kit.city import *
st = Street(w, length=16000, lanes=2, walk=360); st.row(-1, ["Mid_SFE_C01_N1", "CHA_A01_N1"]); st.row(1, ["CHH_N1"]); st.lamps()
```

- 간판은 `scripts/neon.py "라멘" sign.png --vertical --frame`으로 그려 컴퓨터로 보내고 `w.sign(이름, 파일, (폭, 높이), at, turn, nits)`. 벽에 붙는 것과 길로 튀어나온 세로 간판을 섞고, 높이를 흩는다. 진짜 가게 이름이나 상표는 쓰지 않는다.
- 밤거리의 절반은 **젖은 바닥**이다: `"asphalt_02 420 puddles"`. 카메라를 바닥 가까이(30~60cm) 두면 간판이 두 배가 된다.
- `drift(w, "비", "rain", at, size, 6000)`은 역광에서만 보인다. 가로등이나 전조등 앞에 둔다.
- 낮의 건물 외관·조감은 `World`에 사용자의 모델(glb, fbx, 데이터스미스)을 넣고 `w.day` + `clouds=True`, 렌즈 28~35, 사람 눈높이 160과 드론 높이 두 가지로.
- 차는 [cars.md](cars.md), 사람은 [trailers.md](trailers.md).
