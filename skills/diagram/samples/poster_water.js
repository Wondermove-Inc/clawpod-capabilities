// 여러 그림을 모은 포스터. node poster_water.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'poster',
  page: 'a3',
  title: '우리 집 물, 하루에 얼마나 쓸까',
  subtitle: '네 식구 아파트에서 일주일 동안 재 보았습니다 (가상의 예)',
  hero: { big: '1,120L', text: '네 식구가 하루에 쓴 물. 한 사람이 280L, 2L 생수병 140개만큼입니다.', icon: 'droplet' },
  sections: [
    [
      {
        title: '어디에 많이 쓰나',
        w: 1.35,
        bars: `변기 | 280 {focus}
샤워 | 270
부엌 | 235
빨래 | 200
세면대 | 95
청소 | 40`,
        unit: 'L',
        h: 0.88,
      },
      { title: '새는 물', people: 3, of: 10, count: '집', icon: 'home', text: '변기에서 물이 조금씩 새고 있었습니다.' },
    ],
    [
      {
        title: '한 번에 쓰는 양',
        numbers: `60L | 샤워 5분 {icon:bath}
100L | 세탁기 한 번 {icon:wash}
8L | 변기 한 번 {icon:toilet-paper, focus}
12L | 설거지 물 받아서 {icon:soup}`,
        h: 0.62,
      },
    ],
    [
      {
        title: '줄이는 차례',
        kind: 'cycle',
        center: `한 달
한 바퀴`,
        items: `계량기 적기 | 매달 같은 날 {icon:clipboard}
새는 곳 찾기 | 밤새 바늘이 돌면 {icon:search}
바꾸기 | 절수 꼭지, 변기 부속 {icon:tools}
다시 재기 | 지난달과 비교 {icon:chart-bar, focus}`,
        w: 1.5,
        h: 1.25,
        scale: 1.15,
      },
      {
        title: '오늘 할 일',
        list: `양치 컵 쓰기 | 30초마다 6L가 흘러요 {icon:cup}
샤워 2분 줄이기 | 24L 아낌 {icon:clock, focus}
빨래 모아서 | 일주일에 한 번 덜 {icon:basket}
변기 물 높이 맞추기 | 한 번에 2L {icon:adjustments}`,
      },
    ],
  ],
  source: '가정 계량기를 이용한 예시 기록, 2027년 3월 1일~7일',
};
if (require.main === module) draw(process.argv[2] || 'poster_water', module.exports);
