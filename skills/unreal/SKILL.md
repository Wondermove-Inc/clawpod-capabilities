---
name: unreal
description: "Use when the user wants something made in Unreal Engine: game trailers, action films and dynamic adverts (cars, jewellery, products), architecture inside and out, shops, cities, nature, drawn anime scenes, or places to walk through and change, on their connected computer. For quick product shots with Blender use 3d-render."
---

# Unreal

부탁 한마디(“기사와 괴물이 나오는 게임 예고편”, “신차 광고 15초”, “이 집을 걸어 다니며 바꿔 보게”)를 상업용 수준을 목표로 한 영상, 그림, 체험으로 만든다. 언리얼은 **연결된 컴퓨터**에서 화면 없이 켜 두고, 이 폴더의 키트로 빛·카메라·재질·움직임을 다룬다. 형태는 전문가가 만든 자료를 내려받아 쓴다.

## 순서

어떤 장면이든 **한 겹씩 쌓고, 겹마다 같은 카메라로 찍어 앞의 그림과 비교한다**: 덩어리와 카메라 → 주인공 → 표면 → 장소 → 빛 → 공기 → 움직임 → 마무리 → 심사. 겹마다 무엇을 하고 언제 끝나는지, 지면 어디로 돌아가는지, 블렌더와 어떻게 나누어 하는지는 [workflow.md](references/workflow.md). 아래는 그 앞뒤의 준비다.

1. **컴퓨터.** `nodes`(`status`)로 연결을 확인하고 `ue.py find`. 연결된 컴퓨터나 언리얼이 없으면 [computer.md](references/computer.md)대로 알리고 돕는다. 다른 프로그램으로 바꿔 만들지 않는다.
2. **기준 그림을 정한다.** 같은 분야에서 실제로 팔린 작품 서너 장을 찾아 사용자에게 보여 주고 하나를 추천한다. 사용자가 준 것이 있으면 그것이다. 구도와 물건을 베끼지 않고 빛, 질감, 밀도의 수준만 맞춘다. 이미지 생성이 되면 첫 시안을 다시 그린 [목표 그림](references/trailers.md#목표-그림을-먼저-만든다)이 큰 도움이 된다(궁궐 장면 하나에서 5.4점이 6.3점이 됐다).
3. **자료를 받는다.** [library.md](references/library.md): Fab에서 찾아 그림을 보고 고르고, 조건을 확인해 받는다. 무료로 모자라면 값과 그림을 보여 주고 **사서 써도 되는지 묻는다.**
4. **짓고, 바로 본다.** 단계마다 시안(8초)을 열어 본다. 물건마다 놓을지, 매달지, 벽에 붙일지, 일부러 띄울지 정하고(`w.rest` `w.hang` `w.mount` `w.floats`) `w.held()`로 그대로인지 본다([quality.md](references/quality.md#놓인-것과-뜬-것)). 한 번에 다 짓고 나중에 보지 않는다.
5. **기준 그림과 나란히 놓고 고친다.** [quality.md](references/quality.md)의 점검표로 스스로 흠을 다섯 개 찾는다. 다른 에이전트에게 누가 만들었는지 말하지 않고 심사를 맡긴다. 지면 고치고, 계속 지는 컷은 뺀다.
6. **최종본.** 영상은 움직임 번짐까지, 등이 많은 실내와 밤은 `how="best"`, 정지 그림과 유리·액체·보석은 `how="path"`로([lighting.md](references/lighting.md)). 결과와 쓴 자료, 남은 흠을 함께 알린다.

| 부탁 | 보기 | 견본 |
|---|---|---|
| **사람의 연기: 걷기, 물건 잡기와 건네기, 대사, 표정, 시선**(드라마, 로맨스, 광고 속 인물) | [people.md](references/people.md) | `samples/two_people.py`(두 사람, 27초) |
| **게임 예고편, 인물·괴물이 나오는 장면** | [trailers.md](references/trailers.md) | `samples/teaser.py`(근접) `samples/wanderer.py`(넓은 컷) `samples/trailer.py`(손으로 지은 폐허) |
| 자연, 관광, 다큐 | [places.md](references/places.md) | `samples/lake.py` |
| **촬영 기법과 장르: 달리, 크레인, 롱테이크 … 액션, 공포, 로맨스, 브랜드, 건축, 상품 …** | [camera.md](references/camera.md) | `samples/genre_film.py`(장르 이름만 바꾼다) |
| **역동적인 영화·광고: 속도 조절, 추격, 전환, 폭발** | [motion.md](references/motion.md) | `samples/car_film.py` |
| 도시, 밤거리 | [places.md](references/places.md) | `samples/night_city.py` |
| **자동차 광고**(테슬라 같은 실제 차 포함) | [cars.md](references/cars.md) | `samples/car_film.py`(푸른 저녁, 심사 6.7) `samples/car_ad.py` |
| **제품 광고: 향수, 보석**(화장품, 음료도 같은 방법) | [products.md](references/products.md) | `samples/product_film.py`(광선 추적, 심사 6.75) |
| **건축 영상: 외관, 실내, 분양** | [buildings.md](references/buildings.md) | `samples/residence.py`(거실과 빌라) |
| **빛: 그리는 방식(루멘, 메가라이츠, 레이 트레이싱, 패스 트레이싱), 네온·블라인드·번개 같은 광원, 스캔한 실제 장소** | [lighting.md](references/lighting.md) | |
| 도면이나 치수로 짓는 방, 매장, 전시 | [spaces.md](references/spaces.md) | `samples/living.py` |
| 걸어 다니며 바꿔 보기, 체험, 교육, 전시 | [play.md](references/play.md) | `samples/walk.py` |
| 애니, 만화, 그림책 느낌 | [drawn.md](references/drawn.md) | `samples/anime.py` |

이 밖의 분야(공장, 방송, 의료, 행사)도 같은 순서로 한다. 형태는 받은 자료나 사용자의 CAD·glb, 빛과 카메라는 가장 가까운 견본에서 가져온다. 제품 한 컷이나 로고처럼 간단한 것은 `3d-render`가 빠르다.

## 편집기에 시키기

키트를 보내고 켜는 법은 [computer.md](references/computer.md). 켜 둔 뒤에는 한 단계가 한 명령이다:

```bash
python3 kit/ue.py do ~/unreal/프로젝트 60 <<'STEP'
w = World("거실")                                  # 레벨 하나. 같은 이름이면 비우고 다시; fresh=False는 이어서
w.box("벽", (20, 860, 300), (0, 0, 0), mat="white_plaster_02 #DDD5C8")      # cm. x 앞, y 오른쪽, z 위
w.place("소파", "MODERN_LUXURY_SOFA_1/SM_SOFA_1", (440, 0, 0), turn=90, mats={1: "ms:Plain_Wool #D3CBBD 24 rough fabric"})
w.day(height=30, turn=50); w.expose("bright room"); w.look_good()
w.camera(at=(-150, 0, 94), to=(430, 0, 98), lens=24, f=8); w.save()
s = Shot(OUT + "/look.png", w.cam, 1600, 900); tick = s.tick
STEP
```

- `OUT`은 프로젝트의 `Saved/out`이다. 결과를 모두 여기에 두고 [computer.md](references/computer.md)대로 가져온다.
- **`[ok]`는 오류가 없었다는 뜻일 뿐이다.** 머리가 잘린 컷, 벽만 찍힌 체험, 잎이 없는 나무도 `[ok]`로 나온다. 그림을 가져와 눈으로 본 것만 되었다고 말한다.
- `tick`이 있으면 끝날 때까지 돈다. 오래 걸리면 `ue.py wait`, 무엇을 하는지는 `ue.py log`. 같은 이름의 물건은 새것이 옛것을 바꾼다.
- 파이썬의 `unreal` 모듈을 그대로 섞어 쓴다. 모르는 이름은 `dir(unreal)`에서 찾고 `print(unreal.이름.__doc__)`로 읽는다.
- 호출 목록: [kit.md](references/kit.md).

**재질은 짧은 말로:** `"paint #E8E2D6 matt"`, `"ms:Oak_Veneer 100 satin"`(받은 Megascans, 한 장이 100cm), `"herringbone_parquet 180"`(Poly Haven), `"steel satin"`, `"glass"`, `"sheer #EDE8DE 0.8"`(속커튼), `"light 3000K 60"`. 뒤에 `clean` `dirty` `grimy` `wet` `puddles`를 붙이면 때와 물기가 생긴다. 받은 모델은 **원래 재질을 먼저 쓰고**, 색이나 천을 바꿀 때만 손댄다.

## 영상과 최종본

```python
f = Film(w, "광고", fps=24)
f.shot(w.camera("컷1", at=A, to=B, lens=35), 2.5, path=[(0, A, B), (2.5, A2, B2)])                        # 초, 위치, 볼 곳
tick = Render(f, OUT + "/look", (1280, 536), samples=(1, 8), step=24).tick                              # 1초에 한 장: 구성 확인
tick = Render(f, OUT + "/film", (1920, 804), samples=(1, 48), warm=32, how="best").tick                  # 완성
tick = Render(f, OUT + "/still", (2560, 1600), how="path", samples=(1, 1), spp=512, warm=8).tick            # 정지 그림
```

PNG 묶음은 `scripts/finish.py`가 제목·소리까지 붙여 영상으로 만든다([trailers.md](references/trailers.md#제목과-소리)). 소리가 필요 없으면 `--mood none`. 도구는 `uv run --with numpy --with pillow --with imageio-ffmpeg`로 돌리면 ffmpeg를 따로 설치하지 않아도 된다. 걸리는 시간을 먼저 말하고, 기다리는 동안 다른 일을 한다.

## 넘겨줄 때

결과 파일, 기준 그림과 견준 솔직한 평가, 쓴 자료의 이름과 조건(에픽의 도시·차량은 언리얼로 만든 결과물에만), 남은 용량. **스스로 만든 것을 “실제 광고 수준”이라고 말하지 않는다.** 나란히 놓고 사용자가 판단하게 한다.
