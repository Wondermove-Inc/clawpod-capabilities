# 전문 자료 찾고 내려받기

**형태는 전문가가 만든 자료로 쓴다.** 코드로는 벽, 바닥, 붙박이장, 커튼, 빛, 카메라, 움직임만 만든다. 상자를 쌓아 만든 가구나 건물은 아무리 빛을 잘 줘도 시제품처럼 보인다. 화면에서 가장 크게 보이는 것 하나의 정밀도가 그림 전체의 한계를 정한다.

| 어디 | 무엇 | 조건 |
|---|---|---|
| **Fab** (에픽 장터) | Megascans 4K 재질·바위, Megaplants 나무, 도시 건물·차량, 가구, 완성된 세트 | 에픽 계정 로그인, 약관 동의 한 번 |
| **Poly Haven** | 가구·소품·식물 500여, 재질 800여, 실제 하늘 1,000여 | 자유 이용(CC0), 로그인 없음 |

## 처음 한 번: 로그인과 약관 (사용자가 직접)

`tick = fab.signed_in()`의 답에 `Not signed in`이 있으면 `tick = fab.sign_in()`. 사용자 컴퓨터의 브라우저에 에픽 로그인 창이 뜬다. 이렇게 부탁한다:

> 전문 자료를 받으려면 에픽 계정 로그인이 한 번 필요합니다. 연결된 컴퓨터 화면에 로그인 창을 띄워 두었습니다. 마친 뒤 알려 주세요.

받을 때 `You must accept the Fab EULA`가 나오면 약관 동의가 남은 것이다. 대신 동의하지 않는다:

> 같은 브라우저, 같은 계정으로 이 주소를 열고 **라이브러리에 추가**를 눌러 약관에 동의해 주세요: https://www.fab.com/listings/62e0fe0f-3fd7-4d40-993a-cae13e8199f4 (무료). 버튼이 바뀌면 끝난 것입니다.

끝났다고 하면 `fab.signed_in()`으로 라이브러리에 그 자료가 보이는지 확인한다. 비어 있으면 브라우저의 계정이 다른 것이다. 편집기를 다시 켜면 로그인이 풀린다. `fab.sign_in()`을 다시 하면 창에 `확인` 단추만 남아 있다. 사용자가 맡기면 그 컴퓨터의 화면에서 대신 누른다. **창이 떠 있는 동안에는 `fab.signed_in()`을 부르지 않는다**: 기다리던 로그인이 끊긴다. 끝났는지는 편집기 기록의 `User logged in`으로 안다.

## 찾기

```python
tick = fab.job(lambda: {q: fab.search(q, 24, "3d-model") for q in ("modern sofa", "designer lounge chair", "floor lamp")})
# 재질·바위는 Megascans에서: fab.search("oak veneer", 12, "material", fab.MEGASCANS)
```

```python
j = fab.job(lambda: {q: fab.search(q, 24, "3d-model") for q in ("modern sofa", "floor lamp")})
def tick(dt):
    r = j(dt)
    if r: json.dump(r, open(OUT + "/found.json", "w")); return {q: len(v.get("results", [])) or str(v)[:90] for q, v in r.items()}
```

- 여러 말로 한꺼번에 찾고, 아래처럼 결과를 파일로 남기고 가져와 `scripts/sheet.py found.json sheet.jpg`로 그림을 한 장에 모아 **눈으로 보고 고른다**. 이름과 별점만 보고 고르지 않는다.
- 검색은 기업용(Professional) 조건이 있는 것만 낸다. 그래도 받기 전에 `fab.Get`이 하나씩 값과 조건을 다시 확인한다.
- `unreal-engine` 형식이 재질까지 갖춰져 있어 가장 낫다. 그다음 glb, fbx.

## 받기

```python
fab.Get([(r["listingId"], r["title"], r["installOptions"][0]) for r in 고른것])      # 뒤에서 받는다. 다른 일을 계속한다
print(fab.progress())                                                               # here 도착, coming 받는 중, waiting 차례 기다림
```

- `here`가 되어야 쓸 수 있다. 스캔은 한 건에 10~30초, 큰 묶음은 몇 분에서 한 시간. 실패한 것은 스스로 다시 받는다. 정밀한 근접 촬영에 쓸 스캔은 `prefer=("raw", "4k", "high")`로 원본을 받는다(몇 배 크다).
- 스캔 이름은 받은 제목으로 폴더가 된다: `library.scans("Old_Gravestone")`, 재질은 `"ms:Moist_Chunky_Mud 230 wet"`.
- **영상을 뽑는 동안에는 받지 않는다.** 그때 도착한 것은 이름만 있고 속이 빈다. 다 받은 뒤 `fab.mend()`를 한 번 부르면 빈 것을 찾아 다시 받는다.
- 받기 전에 남은 용량을 본다. 도시 건물 묶음은 15GB, 차량 7GB. 처음 열 때 텍스처를 한 번 준비하느라 몇 분 멈춘 것처럼 보인다. 정상이다.
- 받은 것은 `library.meshes_in("/Game/폴더")`로 크기와 삼각형 수를 보고, 중립 조명에 늘어놓아 한 장 찍어 본 뒤 쓴다.
- `complete_project`는 프로젝트로 여는 것이라 여기로 받을 수 없다.
- 에픽의 도시·차량·자동차 세트는 **언리얼로 만든 결과물에만** 쓸 수 있다. 결과를 넘길 때 알린다. 어떤 자료를 썼는지 이름과 주소를 작업 폴더의 `materials.md`에 적어 둔다.

## 완성 세트

넓은 장면은 건물 하나하나보다 **완성된 세트 하나**가 낫다. 무료이고 심사에서 이긴 것: `Asian Canal Environment`(옛 거리와 운하), `KHS - Gyeongbokgung Palace Vol.1`(실측한 궁궐). 무료이지만 완성본까지 찍어 보지는 않은 것: `KHS -`로 시작하는 국가유산청의 다른 궁궐과 성, `Soul: City`(미래 빈민가), `Soul: Cave`, `African Slate Quarry`, `Old Mine`, `Modular Rural Cabins`. 받은 뒤 `maps_in("폴더")`와 `scout`로 훑는다([trailers.md](trailers.md#넓은-컷)). 세트의 폴더 이름은 제목과 다를 수 있다: `os.listdir(프로젝트의 Content)`로 본다.

## 사서 쓰는 것이 나을 때: 먼저 묻는다

무료로는 목표 수준이 안 되는 물건이 있다. 특히 **화면을 가득 채우는 주인공**(가까이 찍는 자동차, 사람, 특정 제품, 특정 도시)이다. 무료 후보를 실제로 찍어 보고 모자라면 묻는다.

```python
tick = fab.Offer(["sports car interior", "luxury sofa"], each=3).tick      # 값, 조건, 별점, 미리보기, 주소
```

후보의 미리보기를 보고 부탁과 맞는 것만 남긴다(검색에는 엉뚱한 것도 섞인다). 그리고 한 번에 묻는다:

> 지금 무료 차는 가까이 찍으면 전조등과 이음새가 단순하게 보입니다. 유료 자료를 쓰면 이 부분이 해결됩니다. 사서 써도 될까요?
> 1. **이름** (만든 곳, 별점 4.8/32명) 기업용 73,000원. 실내와 엔진까지 있음. [보기](https://www.fab.com/listings/…)
> 2. …
> 3. 사지 않고 무료로 계속: 차를 멀리, 빠르게, 어둡게 찍어 약점을 가립니다.
>
> 사시려면 위 주소에서 같은 에픽 계정으로 결제해 주세요. 끝나면 제가 바로 받아서 씁니다.

- 그림(미리보기), 값과 통화, 필요한 조건(회사면 기업용), 무엇이 좋아지는지, 무료로 했을 때의 결과를 함께 준다. 추천을 하나 고른다.
- 결제는 사용자가 한다. 카드 정보를 받지 않는다. 답을 기다리는 동안 무료 자료로 계속 만든다.
- 샀다고 하면 `tick = fab.job(lambda: {"mine": fab.owned("이름")})`로 라이브러리에 있는지 보고 `fab.Get([후보의 "get" 값], owned=True)`로 받는다(`fab.Offer`가 후보마다 `get`을 준다. 어느 것을 권했는지 적어 둔다).
- 같은 묶음을 두 번 권하지 않는다. 안 산다고 하면 그 일이 끝날 때까지 다시 묻지 않는다.

## Poly Haven

```python
find("models", "chair"); find("textures", "wood", "floor"); find("hdris", "sunset")
w.model("의자", "mid_century_lounge_chair", at=(0, 0, 0), turn=30)      # 받아서 바로 놓는다
w.hdri("canary_wharf", lux=2); material("herringbone_parquet 180 satin")
```

많이 받을 때는 `tick = library.prefetch(models=[…], surfaces=[…])`로 먼저 한꺼번에 내려받는다. 나무는 수백 MB짜리도 있으니 Megaplants를 먼저 본다.
