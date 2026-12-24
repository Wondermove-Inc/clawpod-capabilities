# `project.md`

One page a person can read. It is written in the user's language, kept short, and updated the moment something is decided or made. The parts are listed in `SKILL.md`; here they are filled in. Leave out what a film does not need. A finished one: `examples/left-umbrella/project.md`.

```markdown
# 두고 간 우산
**상태:** 그림과 프리비즈 완료, 클립 06까지 만듦 → 다음: 클립 07 (2026-12-24)

## 브리프
| | |
|---|---|
| 목적 | 카페 온기 브랜드 필름, 단골에게 "비 오는 날 들르는 곳"으로 남기 |
| 보는 사람 | 동네 20~40대, 인스타그램과 매장 화면 |
| 한 줄 이야기 | 손님이 두고 간 우산을 돌려주러 간 알바생이 제 우산도 없이 젖는다 |
| 형식 | 16:9, 46초, 24fps, 한국어 대사, 자막 |
| 크레딧 | 사용자가 정한 한도 또는 "알아서" |

## 룩 (모든 프롬프트에 그대로)
> Photoreal Korean indie drama, 35 mm film look, rainy blue dusk outside …

## 사람 · 제품 · 장소 (이 말을 그대로 베껴 쓴다)
| 이름 | 프롬프트 이름 | 프리비즈 색 | 그대로 쓰는 말 | 참조 그림 |
|---|---|---|---|---|
| 서연 | SEOYEON | 연두 | Korean woman, 28, long straight black hair, beige wool coat … | refs/seoyeon-face.png, refs/seoyeon-body.png |

## 샷
| 샷 | 시작 | 길이 | 그림 | 카메라 | 화면 글자 | 대사 | 소리 | 클립 |
|---|---|---|---|---|---|---|---|---|
| 8 | 24.5 | 4 | 민재가 우산을 내민다 | 50mm(40°) · 미디엄 · 높이 1.5m · 거리 2.7m / 0–4초 오른쪽으로 돌기 22°, 느리게 | | 민재: 이거… 두고 가셨어요. | 가쁜 숨 | 08 |

## 클립
| 클립 | 샷 | 길이 | 프리비즈 | 붙인 그림 | 모델 | 만든 것 | 고른 것 | 크레딧 | 상태 |
|---|---|---|---|---|---|---|---|---|---|
| 08 | 8 | 4 | previs/out/clips/08.mp4 | seoyeon 2, minjae 2, umbrella, street | (이름) | 08-a, 08-b | 08-b, 0.4초부터 | 12+12 | 완료 |

## 결정
- 12-24 사용자: 순자 안경은 둥근 것으로. 버스는 초록색.
- 12-24 내가 정함: 비는 7번 샷부터 약하게.
```

- **Look** and **the fixed words** are English sentences that go into every prompt letter for letter. Change them here first, then everywhere.
- **Shots** are what the viewer sees, in film order. **Clips** are what a model makes in one go: often one shot, sometimes two or three neighbours. The clip row tells the next person what to attach, what was made, and which try and which second the edit uses.
- With a previs, the kit writes the cast, shot and clip tables and the edit order into this page and renews them after every change of `scene.json` (`python3 <skill folder>/previs/previs.py previs/scene.json previs/out`). You write the columns only you know: model, tries, the chosen one, credits, state. They stay with the shot they were made for:
  - Its picture, camera or length has changed: the state gets "프리비즈 바뀜, 다시 확인". Compare again, make a new try if needed, then remove the note.
  - A shot was put in or taken out and the numbers moved: the row moves along, files keep their names, and the edit order names the real file, such as `09 (08-b)`. Name new tries with a letter that `clips/` does not have yet.
  - The shot is gone: its row stays at the end as `옛 08`.
- **State** says what is finished and the one next step, so anyone can go on after an interruption.

## Who does what

| Step | Skill | Reads | Writes |
|---|---|---|---|
| Brief, story, shots, sound plan | Video Studio | the user's request | `project.md` |
| Pictures of people and products, style frame | Image Studio | fixed words, look | `refs/`, the picture column |
| Previs, storyboard, shot prompts | Video Studio | shots, colours | `previs/` |
| Pictures of places | Image Studio | fixed words, `previs/out/floorplan-*.png` | `refs/` |
| One look by the user at pictures and storyboard | Video Studio | `refs/`, `previs/out/storyboard-*.png` | decisions |
| First and last frames, where a clip needs them | Image Studio | `previs/out/frames/`, `refs/` | `frames/` |
| Clips | Higgsfield, or your own `video_generate` | `previs/out/clips/`, `previs/out/prompts.md`, `refs/` | `clips/`, clip row |
| Voice, music, sound effects | Video Studio; Higgsfield for effects, dubbing, another voice | spoken lines, sound column | `sound/` |
| Compare and choose | Video Studio | `clips/` against `previs/out/clips/` | chosen try and second |
| Edit, titles, captions | Video Studio | shot and clip tables | `edit/` |
| Logo and title graphics, thumbnail, poster | Image Studio | `edit/final.mp4` frames, look | `edit/` |

## Asked to change something later

"2번 컷만 바꿔줘", weeks later: open `project.md`, find the clip that covers shot 2, change that shot in `previs/scene.json`, and run the kit once in the workspace: tables and prompt follow. Render the previs again with `--shots 2`, make the next letter of that clip with the same pictures and model, compare, put it into the edit at the same place, and note the decision.
