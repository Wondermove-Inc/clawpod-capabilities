# 컴퓨터와 언리얼 준비

## 언리얼은 연결된 컴퓨터에서만

ClawPod 안에서는 돌리지 않는다. 그래픽카드와 수십 GB가 필요하다.

| `nodes`의 답 | 할 일 |
|---|---|
| 연결된 컴퓨터가 없다 | “언리얼은 연결된 컴퓨터에서 작업합니다. ClawPod Node를 설치하고 연결해 주세요.” `clawpod-node-host` 스킬로 돕는다 |
| 등록됐지만 꺼져 있다 | 새로 설치하라고 하지 않는다. 컴퓨터를 켜고 ClawPod Node를 실행해 달라고 한다 |
| 연결됐는데 언리얼이 없다 | 아래 설치를 돕는다 |
| 여러 대다 | 언리얼이 있는 것을 쓴다. 둘 이상이면 어느 것인지 한 번 묻는다 |

기다리는 동안 장면 구성, 자료 목록, 카메라 계획을 만들어 둔다. 다른 프로그램으로 바꿔 만들어 놓고 언리얼 작업이 끝났다고 말하지 않는다.

## 설치 (사용자가 로그인, 나머지는 도와준다)

- 필요한 것: 5.8 이상(5.9 권장), 여유 용량 100GB. 윈도우는 RTX 3060/8GB 이상, 맥은 M2 이상·메모리 32GB 권장.
- 1) [Epic Games Launcher](https://store.epicgames.com/download) 설치(맥은 `brew install --cask epic-games`도 된다) 2) 사용자가 에픽 계정으로 로그인 3) Unreal Engine → Library → 5.9 설치. 옵션에서 쓰지 않을 플랫폼(Android, iOS, Linux)을 빼면 45GB쯤.
- 외장 SSD에 설치해도 된다(HDD는 안 된다). 맥은 APFS로 포맷한다. 포맷하면 안의 파일이 모두 지워진다고 먼저 알린다.
- 실제 사람 같은 얼굴이 필요하면 메타휴먼 자료를 더 설치한다: [trailers.md](trailers.md)의 메타휴먼.
- 영상, 그림, 편집기 안의 체험에는 개발 도구(Xcode, Visual Studio)가 필요 없다.

## 키트 보내기와 시작

```bash
mkdir -p /tmp/share && tar czf /tmp/share/unreal-kit.tgz -C <이 스킬 폴더> kit samples scripts
nohup python3 <이 스킬 폴더>/scripts/share_folder.py /tmp/share > /tmp/share.txt 2>&1 & sleep 1; cat /tmp/share.txt
```

연결된 컴퓨터에서(`exec`, `host: "node"`):

```bash
mkdir -p ~/unreal && cd ~/unreal && curl -fsS "주소/unreal-kit.tgz" | tar xz
python3 kit/ue.py find && python3 kit/ue.py start ~/unreal/프로젝트이름     # 이름은 영문
python3 kit/ue.py ready ~/unreal/프로젝트이름                              # 처음은 3~10분, 그다음부터 1분
```

**일 시키기와 결과 가져오기.** 단계 파일도 같은 길로 보낸다: 여기서 `/tmp/share/step.py`에 쓰고, 연결된 컴퓨터에서

```bash
curl -fsS "주소/step.py" | python3 kit/ue.py do ~/unreal/프로젝트 60
curl -fT ~/unreal/프로젝트/Saved/out/look.png "주소/look.png"                     # 시안을 가져와 직접 본다
cd ~/unreal/프로젝트/Saved/out && tar cf trailer.tar trailer && curl -fT trailer.tar "주소/trailer.tar" && rm trailer.tar   # 영상 프레임 묶음(500장에 1GB쯤)
```

주소의 유효 시간은 기본 60분이다. 긴 렌더링이면 `share_folder.py /tmp/share 300`.

**전에 만든 프로젝트**나 사용자의 프로젝트에서 쓸 때는 처음에 `ue.py new 폴더`를 한 번 돌린다. 키트가 쓰는 기능 중 꺼진 것만 켠다(사용자가 정한 설정은 그대로 둔다). 다음에 켤 때부터 적용된다.

파이썬이 없는 윈도우: 언리얼 안의 것을 쓴다. `"C:\Program Files\Epic Games\UE_5.9\Engine\Binaries\ThirdParty\Python3\Win64\python.exe" kit\ue.py find`

- 편집기는 **화면 없이** 켜 둔다. 사용자가 다른 프로젝트를 열어 놓았어도 건드리지 않는다.
- 한 번에 하나만 보낸다. 앞의 일이 끝나야 다음이 돈다. 시간이 지나면 `ue.py wait`, 무엇을 하는지는 `ue.py log`.
- 같은 이름의 재질이나 레벨을 `AssetTools.create_asset`으로 다시 만들면 편집기가 죽는다. 키트의 `make()`를 쓴다.
- **전편을 뽑기 직전에 `ue.py stop`과 `start`를 한 번 한다.** 여러 장면을 연 편집기는 메모리를 붙들고 있다. 36GB 맥에서 껐다 켜기 전에는 한 장에 25초, 켠 뒤에는 3초였다. 도는 중에도 한 장에 걸리는 시간이 처음의 두 배가 넘으면 멈추고 다시 켠 뒤 `Render(…, start=남은 첫 장, end=끝)`으로 잇는다.
- `kIOGPUCommandBufferCallbackErrorOutOfMemory`로 꺼지면 그래픽 메모리가 넘친 것이다. 장면은 저장돼 있다. 다시 켜고, 그리기 직전에 `breathe()`를 부른 **다음** `r.Streaming.PoolSize 1800`과 `r.Shadow.Virtual.MaxPhysicalPages 2048`을 준다(`samples/teaser.py`의 끝부분). 시안을 스무 번쯤 뽑았으면 꺼지기 전에 미리 다시 켠다.
- 끝나면 `ue.py stop`. 큰 중간 파일을 지울지는 사용자에게 묻는다: 결과(`Saved/out`)를 모두 가져온 뒤 프로젝트의 `Saved`(받은 자료의 기록도 함께 지워진다), 받은 묶음, 에픽 공용 캐시(`Zen/Data`, 다른 프로젝트도 쓴다).

## 속도 (M4 Max 36GB, 5.9에서 잰 값)

| 일 | 시간 |
|---|---|
| 시안 한 장 1600×1000 | 8초 |
| 영상 한 장 1920×804, 자동차, 16샘플 (48샘플은 6~8초) | 1~1.3초 (11초 영상 264장에 4분 35초) |
| 광선 추적 최종본 2560×1600, 512샘플 | 4분 48초 |
| 영상 한 장 1920×804, 안개·숲·20샘플 | 2~3초 (22초 예고편에 20분) |
| 영상 한 장 1920×1080, 메타휴먼 머리카락·48샘플 | 4~5초 (10초 티저에 20분) |
| 걸어 다니기 | 초당 30~40장 |

맥에서 하드웨어 레이 트레이싱, 메가라이츠, 패스 트레이서는 공식 문서에 없지만 5.9에서 된다(M4 Max에서 확인). 방식마다 걸리는 시간은 [lighting.md](lighting.md).
