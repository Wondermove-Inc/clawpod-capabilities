// 제품 비교 브리프 견본(4쪽 + 비교 엑셀): 짐 무게로 고르는 답, 위치 그림, 비교표, 5년 비용.
// 문서의 비용과 엑셀 수식은 같은 입력값을 쓴다.   node report.js [out 폴더]
const path = require('path'), out = path.resolve(process.argv[2] || 'out');
const r = require('../../report.js')({ notes: path.join(__dirname, 'notes.md'), theme: 'pine', numbered: false, brief: true, title: '도심 배송용 전기 화물차 비교', org: '바로배송' });
const { num } = r, won = (v) => num(Math.round(v));

const IN = { km: 110, days: 300, years: 5, kwh: 348.4, lpg: 1178.1 };                             // 하루 km, 연 운행일, 사용 연수, 원/kWh(공공 급속), 원/ℓ
const yearKm = IN.km * IN.days;
// 가격·국비 만 원, 저온 주행거리 km, 적재 kg, 부피 ㎥, 전고 mm, 전비 km/kWh(LPG는 km/ℓ)
const cars = [
  { name: 'PV5 카고 롱 롱레인지', short: 'PV5 롱레인지', price: 4520, aid: 1150, cold: 316, load: 600, vol: '5.4', high: 1905, eff: 4.7, fast: '30분', cover: '10년/20만km', src: '[@pv5_price]' },
  { name: 'PV5 카고 롱 스탠다드', short: 'PV5 스탠다드', price: 4250, aid: 1000, cold: 231, load: 700, vol: '5.4', high: 1905, eff: 4.8, fast: '30분', cover: '10년/20만km', src: '[@pv5_price]' },
  { name: 'ST1 카고 스타일', short: 'ST1 카고', price: 5946, aid: 1200, cold: 214, load: 1000, vol: '8.3', high: 2230, eff: 3.6, fast: '20분', cover: '8년/12만km', src: '[@st1_price]' },
  { name: '포터 II 일렉트릭 내장탑차', short: '포터 EV 탑차', price: 5103, aid: 780, cold: 141, load: 1000, vol: '7.5', high: 2420, eff: 2.5, fast: '32분', cover: '8년/12만km', src: '[@porterbox_price]' },
];
const lpg = { short: '포터 LPG 탑차', price: 2684, aid: 0, eff: 7.0 };
const fuel = (c, unit) => yearKm / c.eff * unit / 10000;                                           // 만 원/년
cars.forEach((c) => { c.net = c.price - c.aid; c.fuel = fuel(c, IN.kwh); c.sum = c.net + c.fuel * IN.years; });
lpg.net = lpg.price; lpg.fuel = fuel(lpg, IN.lpg); lpg.sum = lpg.net + lpg.fuel * IN.years;
const [pv5, std, st1, porter] = cars, rank = [...cars, lpg].sort((a, b) => a.sum - b.sum);

r.save(path.join(out, '전기화물차_비교'), [
  r.brief({ band: true, kind: '구매 검토', question: '서울·경기 배송용 1톤급 6대, 2027년에 어떤 전기 화물차를 살까', answer: '600kg까지는 PV5 롱레인지, 700kg까지는\nPV5 스탠다드, 그보다 무거우면 ST1입니다', date: '2026-12-24' }),
  r.lead(`하루 ${IN.km}km를 달리는 조건에서 PV5 롱레인지는 겨울 주행거리가 가장 길고 5년 비용도 ST1보다 ${won(st1.sum - pv5.sum)}만 원 적습니다. 다만 실을 수 있는 무게가 600kg입니다.`),
  r.figure({ title: 'PV5 롱레인지가 겨울에 가장 멀리 간다', chart: () => r.scatter({ height: 84, x: { title: '최대 적재량 (kg)', min: 500, max: 1200, interval: 100 }, y: { title: '저온 인증 주행거리 (km)', min: 100, max: 350, interval: 50 },
    points: [{ name: 'PV5 롱레인지', x: 600, y: 316, pick: true }, { name: 'PV5 스탠다드', x: 700, y: 231 }, { name: '스타리아 카고', x: 900, y: 294 }, { name: 'ST1 카고', x: 1000, y: 214 }, { name: '포터 EV 탑차', x: 1000, y: 141 }], alt: '적재량과 저온 주행거리. PV5 롱레인지 600kg 316km, ST1 1000kg 214km, 포터 탑차 1000kg 141km' }),
    source: r.from('pv5_price', 'st1_price', 'staria_price', 'porterbox_price', 'evlist', '짐칸이 닫힌 차만 비교했다. 숫자는 저온 주행거리. 포터는 지금 배터리(60.4kWh)로 등록된 특장차 값이다') }),
  r.table({ title: '짐과 주차장으로 고르는 법', head: ['한 번에 싣는 짐', '지나야 하는 주차장', '살 차', '이유'], widths: [22, 22, 20, 36], align: 'llll', emphasis: 0, rows: [
    ['600kg, 5㎥ 이하', '2.1m도 통과', 'PV5 롱레인지', `겨울에도 하루 운행거리의 ${num(316 / IN.km, 1)}배`], ['600~700kg', '2.1m도 통과', 'PV5 스탠다드', `국비를 빼면 ${won(pv5.net - std.net)}만 원 싸고 100kg 더 싣는다`], ['700kg~1톤', '2.3m만 통과', 'ST1 카고', '짐칸 8.3㎥, 겨울 214km'], ['1톤, 지금 포터를 쓰는 곳', '2.3m도 못 들어감', '포터 EV 탑차', `겨울 ${porter.cold}km라 하루 ${IN.km}km면 여유가 적다`]],
    source: r.from('pv5_price', 'st1_price', 'st1_cat', 'porterbox_spec', '지하주차장 높이 기준은 주차장법 시행규칙') + '[@parking]' }),

  r.h1('차값보다 짐칸 종류와 보증 거리를 먼저 본다'),
  r.p('포터 일렉트릭의 가장 싼 가격 4,390만 원은 짐칸이 열린 차의 값입니다. 비를 막는 탑차로 맞추면 5,103만 원이 되고, 국비 보조금은 968만 원에서 780만 원으로 줄어듭니다[@porterev_price][@porterbox_price][@evlist].'),
  r.compare({ title: '네 차종 비교', unit: '만 원, 부가세 포함', pick: 1, head: ['항목', ...cars.map((c) => c.short)], align: 'lrrrr', widths: [27, 19, 18, 18, 18], rows: [
    ['차량 가격', ...cars.map((c) => ({ text: `${won(c.price)}${c.src}` }))], ['2026년 국비 보조금', ...cars.map((c) => won(c.aid))], ['국비를 뺀 가격', ...cars.map((c) => won(c.net))],
    ['적재량', ...cars.map((c) => `${won(c.load)}kg`)], ['짐칸 부피', ...cars.map((c) => `${c.vol}㎥`)], ['저온 주행거리', ...cars.map((c) => `${c.cold}km`)], ['차 높이', ...cars.map((c) => `${won(c.high)}mm`)], ['급속 충전 10→80%', ...cars.map((c) => c.fast)], ['배터리 보증', ...cars.map((c) => c.cover)],
    [`연 전기요금(계산)`, ...cars.map((c) => won(c.fuel))], [`${IN.years}년 비용(계산)`, ...cars.map((c) => won(c.sum))]], total: true,
    source: r.from('evlist', 'charge', 'kia_warranty', 'porter_cat', `연 ${won(yearKm)}km, 공공 급속 ${IN.kwh}원/kWh. 포터 탑차 전비는 공표값이 없어 카고에서 추정했고, ST1 전비는 회사 시험치다. 6대를 사면 국비만 나온다`) + '[@guide26]' }),
  r.figure({ title: `PV5는 LPG 포터보다도 5년 비용이 적다`, unit: `만 원, ${IN.years}년`, chart: () => r.bar({ cats: rank.map((c) => c.short), values: rank.map((c) => Math.round(c.sum)), highlight: rank.indexOf(pv5), alt: rank.map((c) => `${c.short} ${won(c.sum)}만 원`).join(', ') }),
    aside: { big: `${won(porter.sum - lpg.sum)}만 원`, text: ['전기 포터 탑차가 LPG 포터 탑차보다 5년 동안 더 드는 돈.', '**“전기차라서 싸다”는 PV5에서만 맞습니다.**'] },
    source: r.from('porterlpgbox_price', 'lpg', `비용 = 가격 − 국비 + ${IN.years}년 연료비. 보험·정비·세금·중고값은 뺐다. LPG 탑차 연비는 공표값이 없어 카고 7.0km/ℓ를 썼고, 실제는 이보다 낮을 수 있다`) }),
  r.p(`보증도 거리로 끝납니다. 연 ${won(yearKm)}km를 달리면 12만km 보증은 ${num(120000 / yearKm, 1)}년, 20만km 보증은 ${num(200000 / yearKm, 1)}년에 끝납니다.`),

  r.h1('확실한 것, 엇갈리는 것, 모르는 것'),
  r.certainty({
    sure: ['가격, 적재량, 차 높이는 제조사 가격표와 제원표 값입니다.', '배송용 경유차는 새로 쓸 수 없어 내연 비교 대상은 LPG입니다[@airlaw].'],
    split: [['PV5 배터리 보증', '보증 안내 표에는 조건이 없는데 제품 페이지에는 “개인 최초 고객 기준”이라고 적혀 있습니다. 법인에 20만km가 적용되는지 서면으로 받아야 합니다[@kia_warranty][@pv5_page].']],
    unknown: [['2027년 보조금', '지침이 아직 나오지 않았습니다. 국비가 20% 줄면 PV5 롱레인지는 230만 원, ST1은 240만 원 더 듭니다.'], ['스타리아 카고 짐칸 크기', '900kg까지 싣고 ST1보다 154만 원 싸지만 짐칸 치수를 찾지 못했습니다. 견적 때 함께 물어야 합니다.']] }),
  r.steps([{ what: '2주 동안 배송 1회의 무게와 부피를 재고, 자주 가는 주차장 높이를 적는다', when: '1월 첫째 주부터' }, { what: '기아에 법인 배터리 보증 범위를 서면으로 요청하고 PV5를 하루 시승한다', when: '1월 셋째 주' }, { what: '2027년 보조금 지침이 나오면 엑셀의 국비 칸을 바꿔 다시 계산한다', when: '지침 발표 즉시' }], { title: '계약 전에 할 일' }),
  r.sources(),
], { xlsx: [{ name: '비용 비교', title: '전기 화물차 5년 비용 비교', note: '만 원, 부가세 포함. 보험·정비·세금·중고값은 들어 있지 않습니다',
  inputs: [['하루 주행거리', IN.km, 'km_day', 'km'], ['연 운행일', IN.days, 'days', '일'], ['사용 연수', IN.years, 'years', '년'], ['충전 요금', IN.kwh, 'won_kwh', '원/kWh, 공공 급속(2026. 8. 1.부터) [@charge]', '#,##0.0'], ['LPG 가격', IN.lpg, 'won_lpg', '원/ℓ [@lpg]', '#,##0.0'], ['2027년 국비 비율', 1, 'aid_rate', '2026년 대비. 20% 줄면 80%로 바꿉니다', '0%']],
  head: ['차종', '가격', '2026년 국비', '국비 뺀 가격', '전비·연비', '연 연료비', '5년 비용', 'PV5 롱레인지와 차이', '적재량(kg)', '저온 거리(km)', '차 높이(mm)', '배터리 보증'], formats: ['', '#,##0', '#,##0', '#,##0', '0.0', '#,##0', '#,##0', '+#,##0;-#,##0;0', '#,##0', '#,##0', '#,##0', ''], pick: 0,
  rows: [...cars.map((c) => [c.name, c.price, c.aid, '=C{r}-D{r}*aid_rate', c.eff, '=km_day*days/F{r}*won_kwh/10000', '=E{r}+G{r}*years', '=H{r}-H{first}', c.load, c.cold, c.high, c.cover]), ['포터 II LPG 내장탑차(수동)', lpg.price, 0, '=C{r}-D{r}*aid_rate', lpg.eff, '=km_day*days/F{r}*won_lpg/10000', '=E{r}+G{r}*years', '=H{r}-H{first}', '–', '–', '–', '–']],
  source: '포터 EV 탑차 전비 2.5km/kWh는 추정값(카고 3.1 × 175 ÷ 217). LPG 탑차 연비 7.0km/ℓ는 카고의 값이며 탑차는 이보다 낮을 수 있음' }] });
