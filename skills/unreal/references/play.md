# 걸어 다니며 바꿔 보는 체험

```python
w = World("거실", fresh=False); p = Play(w, start=(-150, 60, 0), turn=8)
p.choice("One", "소파 천", ["소파"], 1, ["ms:Plain_Wool #CDC4B5 52 rough chunky fabric", "ms:Plain_Wool #7C3B22 52 rough chunky fabric"])     # 키, 이름, 물건들, 재질 칸, 고를 재질
p.mood("N", "낮과 저녁", first=["Sun", "하늘창"], second=["밤하늘"], post_second=["밤노출"])
p.solid(); p.smooth(); p.done(hints=["WASD  걷기", "1  소파 천", "N  낮과 저녁"])
tick = Try(OUT + "/walk", keys=[(1.4, "W", 1.6), (3.4, "One"), (5.6, "N")], shots=(1.2, 3.2, 5.4, 7.4), seconds=8, size=(1600, 900)).tick
```

- 동작은 언리얼 블루프린트로 만들어지고 개발 도구가 필요 없다. 키 이름은 언리얼의 것: `One`, `N`, `E`, `SpaceBar`, `LeftMouseButton`.
- `Try`가 스스로 걸어 보고 눌러 보며 화면을 찍는다. 끝에 선 자리와 초당 그림 수를 준다. **찍힌 그림을 보고** 벽을 뚫지 않는지, 바뀐 것이 보이는지, 안내 글이 읽히는지 확인한다. 시험하는 동안 그 컴퓨터의 마우스가 움직이면 시선이 돌아가 벽만 찍힌다: 다시 돌린다.
- `p.smooth()`는 영상용 설정을 실시간용으로 낮춘다. 60장이 안 나오면 `smooth(scale=50)`, 등의 수와 러그의 실제 올을 줄인다.
- 다른 동작(문 열기, 순서대로 하는 교육, 점수)은 `play.blueprint(이름, 부모, 변수, 코드)`로 쓴다. 코드 문법은 `play._dsl().call_method("Docs")`, 노드 이름은 `call_method("FindNodeReferences", (블루프린트 경로, "찾는 말"))`. 틀리면 어디가 왜 틀렸는지 알려 준다.
- **넘겨주기:** 같은 컴퓨터에서는 언리얼로 프로젝트를 열어 Play. 다른 사람에게 줄 실행 파일은 그 컴퓨터에 개발 도구(맥은 Xcode, 윈도우는 Visual Studio C++)가 있어야 만들 수 있다. 맥에서는 맥용만 된다. 링크로 바로 여는 웹 버전은 5.9에서 아직 실험 단계다. 받는 사람이 언리얼을 쓰지 않으면 걸어 다니는 영상과 마감재별 그림을 함께 준다.
