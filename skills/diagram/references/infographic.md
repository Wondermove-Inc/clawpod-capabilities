# 한 장 포스터

`kind: 'poster'`. 가장 놀라운 숫자 하나가 머리에 서고, 나머지는 줄마다 한두 칸. `page`: `a3` `a4` `poster` `story`(세로 화면) `square`.

```js
draw('out/물', { kind: 'poster', page: 'a3', title: '…', source: '자료, 날짜',
  hero: { big: '1,120L', text: '네 식구가 하루에 쓴 물.', icon: 'droplet' },
  sections: [
    [{ title: '어디에', w: 1.4, bars: '변기 | 280 {focus}\n샤워 | 270', unit: 'L' }, { title: '새는 물', people: 3, of: 10, count: '집', icon: 'home', text: '변기가 새고 있었습니다.' }],
    [{ title: '한 번에', h: 0.6, numbers: '60L | 샤워 5분 {icon:bath}\n8L | 변기 한 번' }],
    [{ title: '차례', kind: 'cycle', items: '…', scale: 1.1 }, { title: '할 일', list: '양치 컵 쓰기 | 30초마다 6L {icon:cup}' }]] });
```

칸에 들어가는 것: `numbers`(큰 수), `bars`(순위), `people`(열에 몇), `big`(수 하나와 글), `list`(글), `kind`(이 키트의 어떤 종류든 제 원본 그대로), `draw(S, area, T)`(직접). `w`는 줄 안의 폭 비율, `h`는 줄 높이 비율, `scale`은 안쪽 그림의 글씨. 칸 번호를 빼려면 `numbered: false`.

- 숫자는 모두 받은 자료나 출처가 있는 것. 합계와 비율을 검산하고 `source`를 적는다.
- 칸은 네댓 개까지. 칸마다 모양이 달라야 지루하지 않다: 막대 다음에는 사람 그림, 그다음은 흐름.
- 줄이 비어 보이면 그 줄의 `h`를 줄이고, 빽빽하면 늘리거나 칸을 뺀다.
- 본문이 길면 포스터가 아니라 `word`나 `pdf`의 일이다.
