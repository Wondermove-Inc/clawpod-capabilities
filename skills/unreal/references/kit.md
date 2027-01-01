# 키트 호출 목록

한 단계는 `ue.py do 프로젝트 [초]`에 파이썬을 넣어 보낸다. `from kit import *`는 저절로 된다(World, Shot, Shots, Film, Render, Drive, Keys, Path, Play, Try, fab, library, materials, shapes, find, material). 나머지는 `from kit.people import *`, `kit.perform`, `kit.land`, `kit.lights`, `kit.cars`, `kit.city`, `kit.toon`. 단위는 cm와 도, x 앞, y 오른쪽, z 위. `tick`이라는 이름의 함수가 있으면 끝날 때까지 매 순간 불린다.

## 세계 (`World`)

| 호출 | 하는 일 |
|---|---|
| `World("이름")` · `World("이름", fresh=False)` · `World.on("이름", "/Game/…/Map")` | 새로(비우고) · 이어서 · 받은 세트의 복사본 위에서 |
| `w.place(이름, "폴더/메시" 또는 메시, at, turn, scale, mats={칸: 재질})` | 받은 것을 바닥 가운데 기준으로 놓는다 |
| `w.model(이름, "polyhaven이름", …)` · `w.soft(…)` · `w.rug(…)` · `w.sign(이름, 그림파일, (폭, 높이), at, turn, nits)` | Poly Haven 모델 · 쓰던 소파 · 올이 있는 러그 · 빛나는 간판 |
| `w.box / cyl / form(이름, shapes.…)` | 벽, 바닥, 붙박이 |
| `w.dome(이름, power, turn, tint, grey)` | 배경에 보이는 하늘 사진(구름, 별). `hdri`는 비추기만 하고 안개에 가린다. 어느 그리는 방식에서나 보인다 |
| `w.day(height, turn)` · `w.hdri(이름, lux, turn)` · `w.panel / spot / bulb(…, lumen, kelvin, reach)` | 해와 하늘 · 실제 하늘 사진 · 면, 원뿔, 점 조명. `reach`(cm) 밖으로는 빛이 없다 |
| `w.sun_at("2027-03-21 15:00", 위도, 경도, zone, north)` · `w.scan(이름, "파일.spz", at, turn, scale, tilt)` | 실제 날짜와 곳의 해 · 사진으로 스캔한 장소([lighting.md](lighting.md)) |
| `softbox` `pattern` `lamp` `tube` `beam` `strike` `screen` `fire` (`kit.lights`) | 소프트박스, 블라인드와 나뭇잎 그림자, 진짜 등의 모양, 네온, 빛줄기, 번개, TV, 불([lighting.md](lighting.md)) |
| `w.expose(값 또는 "sunny" …)` · `w.look_good()` · `w.post(…)` | 고정 노출 · 깨끗한 화면 · 언리얼 후처리 항목 그대로 |
| `w.camera(이름, at, to, lens, f, focus)` · `w.things[이름]` · `w.save()` | 카메라 · 놓은 것 꺼내기 · 저장. 카메라와 물건의 이름은 다르게 |
| `maps_in("폴더")` · `scout(w, 24)` | 받은 세트의 레벨 목록 · 볼 만한 자리를 훑어 작은 그림으로(`views.json`에 자리) |
| `w.unlit(lamps)` · `w.ground(x, y)` | 세트의 빛을 걷어 내기 · 땅 높이 |
| `w.backdrop(이름, 그림파일, 찍는자리, 볼곳, horizon, lens, power)` | 3.4km 뒤에 세우는 먼 산과 하늘 그림. 두 자리 모두 `(x, y, z)`. 카메라 물건이 아니다 |
| `w.bring("폴더", {재질: "말"}, at, turn, name)` | `split_set.py`로 정리한 집이나 방 전체([buildings.md](buildings.md)) |
| `cars.Own(w, 이름, "폴더", at, turn, {재질: "말"})` · `car.slots()` · `cars.spray(car, much=1.6)` | `split_car.py`로 나눈 아무 차 · 재질 이름 · 물보라([cars.md](cars.md)) |
| `whole(메시)` | 유리가 섞여 뭉개진 물체를 원래 형태로 |
| `shapes.hoop([(반지름, 높이), …])` | 가운데가 뚫린 고리: 반지, 테, 타이어 |
| `shapes.brilliant(반지름)` · `materials.solid(색, 깊이, 굴절)` · `materials.print_(그림, 색)` · `materials.halo(색, 세기)` | 다이아몬드 · 광선 추적용 두꺼운 유리, 액체, 보석 · 박으로 찍은 글씨 · 빛 카드([products.md](products.md)) |
| `materials.cloth(그림파일, 색, 섞는 정도, 주름)` | 천 그림으로 옷감 |
| `w.remove("컷", "주인공")` | 이름이 이렇게 시작하는 것을 모두 치운다(카메라까지). 장면을 다시 짤 때 |
| `bridge.Layer(w, cam, "빛").tick` · `bridge.model_file(w, 이름, "x.glb", at, turn, looks=)` · `bridge.sky_picture(w, at, 파일).tick` · `bridge.camera_out(f, 파일).tick` · `bridge.camera_in(f, 파일, at, turn)` (`kit.bridge`) | 겹마다 비교 그림 · 블렌더나 CAD의 물건 · 장소의 360도 빛 · 카메라를 블렌더로, 블렌더에서([workflow.md](workflow.md)) |
| `materials.aged(재질, "old wet drying dirty flesh #색")` | 받은 재질에 때, 물기, 색을. `flesh`는 빛이 스미는 살갗 |
| `Shot(파일, 카메라, 폭, 높이).tick` · `Shots({파일: 카메라}).tick` | 시안 한 장 · 여러 장 |

## 영화 (`Film`, `Render`)

| 호출 | 하는 일 |
|---|---|
| `f = Film(w, "이름", fps)` · `f.shot(카메라, 초, path=[(초, at, to)])` | 천천히 움직이는 단순한 컷. 초점은 처음 거리에 머문다: 인물에게 다가가면 `take` |
| `f.take(카메라, 초, at=함수, to=함수, hand, focus=함수)` | 손에 든 카메라, 초점 따라가기 |
| `cine(f, "달리 인", who, 초, size, lens, side)` · `plan(…)` · `oner(…)` · `two(a, b)` · `genre(f, "공포", who, to=)` · `shots("공포")` · `march(…)` · `grade(w, "공포")` (`kit.cine`, `kit.genres`) | 영화 용어로 부르는 컷, 롱테이크, 장르별 컷 묶음과 색([camera.md](camera.md)) |
| `Ramp` `whip` `lag` `fly` `orbit` `jolt` `lens` `vertigo` `look` `shatter` `Burst` (`kit.moves`) | 속도 조절, 전환, 추격, 드론, 충격, 깨짐([motion.md](motion.md)) |
| `f.flicker(빛, level=함수)` · `f.burst(효과, 초)` · `f.show(물건, 처음, 끝)` | 떨리는 불빛 · 그 순간 터지는 효과 · 그동안만 보임 |
| `Render(f, 폴더, (폭, 높이), samples=(1, 16), warm=32, step=1, start, end).tick` | 그림 묶음. `step=24`면 1초에 한 장, `start/end`로 일부만 다시 |
| `Render(…, how="lumen" / "hit" / "mega" / "best" / "path", extra={"r.이름": 값})` | 그리는 방식([lighting.md](lighting.md)) |
| `Render(…, how="path", samples=(1, 1), spp=512, warm=8).tick` | 패스 트레이싱 정지 그림. 유리·액체·보석이 주인공이면 영상도(`warm=8, spp=48`, [products.md](products.md)) |

## 자료 (`fab`, `library`)

`fab.search(말, 수, 종류, 판매자, free)` · `tick = fab.job(lambda: {…})` · `fab.Get([(id, 제목, 설치옵션)])`(뒤에서 받는다) · `fab.progress()` · `fab.mend()`(빈 채로 온 것 다시 받기) · `fab.got()` · `fab.Offer([말]).tick`(유료 후보) · `fab.sign_in()` / `signed_in()` · `library.meshes_in("/Game/폴더")` · `library.scans("Old_Gravestone")` · `find("models", "chair")`

## 인물, 땅, 자동차, 체험, 그림체

[people.md](people.md)(`kit.perform`: `Actor` `Thing`) · [trailers.md](trailers.md) · [places.md](places.md) · [cars.md](cars.md) · [play.md](play.md) · [drawn.md](drawn.md). 정확한 인자는 키트 파일의 첫 줄 설명에 있다: `grep -n "def \|\"\"\"" kit/people.py`.
