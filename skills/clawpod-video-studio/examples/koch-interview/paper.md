# 달에 가기로 한 사람

**쓰임:** 유튜브, 16:9, 1분 안쪽, 영어 인터뷰에 한국어 자막. **한 문장:** 벽에 붙인 포스터를 보고 꿈꾸던 아이가 달로 가는 우주선에 배정됐다.

> 견본입니다. 화면과 목소리는 모두 NASA가 2023년 4월 승무원 발표 때 공개한 실제 인터뷰와 자료 영상입니다(퍼블릭 도메인). 편집, 자막 번역, 색 보정만 이 스킬로 했습니다. NASA나 출연자가 이 스킬을 추천한다는 뜻이 아닙니다.
> 원본: NASA/JSC, "Christina Koch Artemis II Crew Announcement Resource Reel" (jsc2023m000095), https://images.nasa.gov

**고른 까닭:** 8분 릴 가운데 말은 1:03–2:18. 가장 짧고 센 문장(1:24.9)을 맨 앞으로 옮기고, 자기소개는 자막으로 돌렸다. "대단한 이력, 대단한 기록, 대단한 경험"은 둘만 남겼다. 우주 유영과 실험 장면은 말이 끊기는 곳이 아니라 그 말이 가리키는 것이 있는 곳에 덮었다.

| 이름 | 파일 | 맞춤 | 얼굴 | 색 |
|---|---|---|---|---|
| 인터뷰 | raw/koch.mp4 | | 48 26 | |
| 촬영장 | raw/koch.mp4 | | | grade/koch-30.cube |
| 실험 | raw/koch.mp4 | | | grade/koch-195.cube |
| 자료 | raw/koch.mp4 | | | |

## 늘 우주비행사가 되고 싶었다

| 순서 | 파일 | 처음 | 끝 | 말 | 화면 | 자막 |
|---|---|---|---|---|---|---|
| 1 | 인터뷰 | 1:24.9 | 1:28.2 | For me, there's never really been a time when I didn't want to be an astronaut. | | 우주비행사가 되고 싶지 않았던 때는 / 한 번도 없었어요 |
| 2 | 인터뷰 | 1:31.6 | 1:42.8 | ~~I think~~ the spark was really lit when I visited Kennedy Space Center with my family and came home with a bunch of posters that then went up on the walls of my bedroom ~~and became the things that I dreamed of from then on.~~ | 이름: 크리스티나 코크 / NASA 우주비행사 · 아르테미스 II 임무 전문가 | 가족과 케네디 우주센터에 간 날 불이 붙었죠 / 포스터를 한 아름 안고 돌아와 / 방 벽에 붙였어요 |

## 배정 소식

| 순서 | 파일 | 처음 | 끝 | 말 | 화면 | 자막 |
|---|---|---|---|---|---|---|
| 3 | 인터뷰 | 1:08.9 | 1:18.5 | When I first found out that I was assigned to Artemis II, my thoughts were disbelief, an immense sense of honor and responsibility, and readiness. | 자료 7:26-7:31 | 아르테미스 II에 배정됐다는 말을 처음 듣고는 / 믿기지 않았어요 / 큰 영광과 책임감, 그리고 준비됐다는 마음 |

## 서로를 채우는 팀

| 순서 | 파일 | 처음 | 끝 | 말 | 화면 | 자막 |
|---|---|---|---|---|---|---|
| 4 | 인터뷰 | 1:48.7 | 1:54.6 | These other astronauts have an amazing history, amazing record, ~~amazing experience,~~ and they're great people. | 촬영장 0:26 | 함께 가는 이들은 이력도 대단하고 / 사람도 참 좋아요 |
| 5 | 인터뷰 | 2:01.6 | 2:09.9 | They all have a military background, and I come from a more raw technical engineering background, ~~and I think that that complements one another really well.~~ | 실험 3:12 | 다들 군 출신이고 / 저는 기술과 공학 쪽에서 왔고요 |

## 준비됐다

| 순서 | 파일 | 처음 | 끝 | 말 | 화면 | 자막 |
|---|---|---|---|---|---|---|
| 6 | 인터뷰 | 1:18.8 | 1:24.2 | I'm ready to try to make everyone proud and to really fulfill what this mission truly means to all humanity. | | 모두에게 자랑이 되고 / 이 임무가 온 인류에게 갖는 뜻을 / 제대로 이뤄 낼 준비가 됐습니다 |
| 7 | 자료 | 0:06 | 0:10 | | 제목: 달에 가기로 한 사람 / 2023년 4월, 승무원 발표 때의 인터뷰 | |

## 다시 만들기

```bash
curl -L --create-dirs -o raw/koch.mp4 "https://images-assets.nasa.gov/video/jsc2023m000095_Christina_Koch_Artemis_II_Crew_Announcement_Resource_Reel-social/jsc2023m000095_Christina_Koch_Artemis_II_Crew_Announcement_Resource_Reel-social~large.mp4"
python3 <skill folder>/scripts/grade.py match raw/koch.mp4@80 raw/koch.mp4@195 raw/koch.mp4@30 -o grade --strength 0.7 --same 885,215,50,40 745,265,30,25 1375,340,30,20
python3 <skill folder>/scripts/cut.py film paper.md out
```
