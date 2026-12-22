// 분기 실적 보고 (테마 report, 12장, 숫자 중심). 실행: node quarterly_report.js
// 흐름: 요약 → 매출 → 사업부 → 이익 → 채널 → 제품·거래처 → 비용 → 재고·현금 → 전망 → 과제 → 부록
const { createDeck, num, pct } = require('../kit/deck.js');
const d = createDeck({ theme: 'report', title: '2026년 3분기 경영실적', org: '다온리빙 경영기획팀', date: '2026. 10. 22.' });
const rate = (a, b) => pct(a / b * 100), yoy = (a, b) => (a >= b ? '+' : '△') + Math.abs((a / b - 1) * 100).toFixed(1) + '%';

// 원자료: 표와 차트가 모두 여기서 계산됩니다. (억 원)
const Q = ['25년 3분기', '25년 4분기', '26년 1분기', '26년 2분기', '26년 3분기'];
const pl = { sales: [1187, 1205, 1145, 1236, 1284], cogs: [713, 725, 693, 745, 764], sga: [388, 392, 374, 400, 424] };
const gross = pl.sales.map((v, i) => v - pl.cogs[i]), op = gross.map((v, i) => v - pl.sga[i]);
const units = [['주방가전', 420, 452, 414, 41, 36], ['생활가전', 510, 498, 479, 28, 31], ['렌탈·서비스', 330, 334, 294, 27, 19]]; // 이름, 계획, 실적, 전년, 영업이익, 전년 영업이익
const month = { actual: [378, 365, 402, 398, 411, 427, 418, 425, 441], plan: [380, 370, 395, 400, 405, 420, 415, 415, 430] };
const S = (a, f = (x) => x) => a.reduce((x, y) => x + f(y), 0);

d.cover({
  tag: '10월 경영회의 보고 자료', title: '2026년 3분기 경영실적', subtitle: '매출과 이익은 계획을 넘었고, 재고 47일은 4분기의 숙제입니다',
  figures: [{ label: '매출', value: '1,284억 원', note: '전년 동기 대비 +8.2%' }, { label: '영업이익', value: '96억 원', note: '전년 동기 대비 +11.6%' }, { label: '영업이익률', value: '7.5%', note: '전년 동기 대비 +0.2%p' }, { label: '재고일수', value: '47일', note: '목표 42일보다 5일 많음' }],
  notes: '숫자 네 개로 시작합니다. 앞의 세 개는 좋고, 마지막 하나가 오늘 논의할 주제입니다.',
});

let p = d.slide({ title: '매출과 이익은 계획을 넘었지만 재고가 목표보다 5일 많습니다', section: '요약', source: '출처: 재무회계시스템, 2026년 7~9월 연결 기준. 막대는 최근 5개 분기', notes: '이익이 는 만큼 현금이 들어오지 않았습니다. 재고가 원인이고, 뒤에서 자세히 보겠습니다.' });
let [a, b] = p.body.rows([7, 4], 0.4);
const spark = (v) => ({ cats: ['3Q', '4Q', '1Q', '2Q', '3Q'], values: v });
p.kpis(a, [
  { label: '매출', value: '1,284', unit: '억 원', delta: '▲ 8.2%  계획 대비 101.9%', good: true, spark: spark(pl.sales) },
  { label: '영업이익', value: '96', unit: '억 원', delta: '▲ 11.6%  계획 대비 104.3%', good: true, spark: spark(op) },
  { label: '영업현금흐름', value: '71', unit: '억 원', delta: '▼ 26.0%  전 분기 96억 원', good: false, spark: spark([102, 121, 84, 96, 71]) },
  { label: '재고일수', value: '47', unit: '일', delta: '▲ 3일  목표 42일', good: false, spark: spark([39, 40, 41, 44, 47]) },
]);
p.columns(b, [
  { t: '주방가전이 끌었습니다', d: '음식물처리기가 계획보다 32억 원 더 팔려 사업부 매출이 9.2% 늘었습니다.' },
  { t: '생활가전은 계획에 못 미쳤습니다', d: '제습기 수요가 짧은 장마로 줄어 12억 원이 모자랐고, 남은 물량이 재고가 됐습니다.' },
  { t: '4분기는 재고부터 줄입니다', d: '제습기 할인 판매와 발주 조정으로 연말까지 43일로 낮춥니다.' },
], { size: 16 });

p = d.slide({ title: '7월부터 석 달 연속 계획을 넘어 누적 달성률이 101.0%가 됐습니다', section: '매출', source: '출처: 재무회계시스템, 2026년 1~9월 연결 기준', notes: '상반기에는 1, 2, 4월이 계획에 못 미쳤습니다. 3분기는 세 달 모두 넘었습니다.' });
let [l, r] = p.body.cols([8, 4]);
p.chart(l, { type: 'combo', title: '월별 매출과 계획 달성률', unit: '억 원, %', cats: month.actual.map((_, i) => `${i + 1}월`), highlight: [6, 7, 8], series: [{ name: '매출', values: month.actual }, { name: '계획 달성률', values: month.actual.map((v, i) => Math.round(v / month.plan[i] * 1000) / 10), fmt: '0.0"%"' }] });
const cum = (k, i, j) => S(month[k].slice(i, j));
p.table(r, { title: '분기 누계', unit: '억 원', note: { t: '9월은 월 매출 최고 기록입니다', d: '추석 선물 수요가 앞당겨진 영향이 약 15억 원입니다. 10월에는 그만큼 줄 수 있습니다.' }, head: ['기간', '계획', '실적', '달성률'], widths: [1.2, 1, 1, 1.1], hlCol: 3, total: true,
  rows: [...[0, 3, 6].map((i) => [`${i / 3 + 1}분기`, cum('plan', i, i + 3), cum('actual', i, i + 3), rate(cum('actual', i, i + 3), cum('plan', i, i + 3))]), ['누계', cum('plan', 0, 9), cum('actual', 0, 9), rate(cum('actual', 0, 9), cum('plan', 0, 9))]] });

p = d.slide({ title: '주방가전이 초과분을 만들고 생활가전의 부족분을 메웠습니다', section: '사업부', source: '출처: 관리회계, 2026년 3분기. 사업부 간 내부 거래 제거 후', notes: '생활가전은 매출이 4.0% 늘었는데도 이익이 3억 원 줄었습니다. 할인 판매 비중이 커졌기 때문입니다.' });
[a, b] = p.body.rows([5, 4], 0.35);
const U = (n, pl_, ac, py, o, oy, st) => [n, pl_, ac, rate(ac, pl_), yoy(ac, py), o, (o >= oy ? '+' : '△') + Math.abs(o - oy), pct(o / ac * 100), st];
p.table(a, { title: '사업부별 실적', unit: '억 원', size: 14, total: true, hlCol: 3, head: ['사업부', '계획', '매출', '달성률', '전년비', '영업이익', '전년 차이', '이익률', '판정'], widths: [1.5, 1, 1, 1, 1, 1, 1.1, 1, 1.3], align: ['left', 'right', 'right', 'right', 'right', 'right', 'right', 'right', 'left'],
  rows: [...units.map((u, i) => U(...u, [{ t: '계획 초과', tone: 'pos', bold: true }, { t: '계획 미달', tone: 'neg', bold: true }, { t: '계획 달성', tone: 'pos', bold: true }][i])), U('합계', S(units, (u) => u[1]), S(units, (u) => u[2]), S(units, (u) => u[3]), S(units, (u) => u[4]), S(units, (u) => u[5]), '')] });
p.columns(b, [{ t: '주방가전: 신제품 효과', d: '음식물처리기 2세대가 8월 출시 후 두 달 동안 61억 원 팔렸습니다. 이익률은 9.1%로 가장 높습니다.' }, { t: '생활가전: 할인과 재고', d: '제습기 할인율이 평균 18%로 올라 이익률이 전년 6.5%에서 5.6%로 내려갔습니다.' }, { t: '렌탈·서비스: 꾸준한 성장', d: '정수기 렌탈 계정이 11만 4천 개로 늘었습니다. 해지율은 월 0.9%로 유지됐습니다.' }], { size: 15 });

p = d.slide({ title: '많이 팔아 번 46억 원 가운데 36억 원이 물류비와 광고비 등으로 나갔습니다', section: '이익', source: '출처: 관리회계, 2025년 3분기와 2026년 3분기 비교', notes: '이익이 10억 원 늘었지만 판매관리비가 매출보다 빨리 늘고 있습니다. 물류비와 광고비를 따로 보겠습니다.' });
[l, r] = p.body.bottom(1.3, 0.4);
p.chart(l, { type: 'waterfall', title: '영업이익 증감 요인', unit: '억 원', min: 40, items: [{ name: '25년 3분기', value: 86, total: true }, { name: '판매량', value: 39 }, { name: '단가·구성', value: 15 }, { name: '원재료', value: -8 }, { name: '물류비', value: -14 }, { name: '광고비', value: -12 }, { name: '기타 판관비', value: -10 }, { name: '26년 3분기', value: 96, total: true }] });
p.columns(r, [{ t: '판매량이 이익 증가의 중심입니다', d: '주방가전 신제품과 렌탈 계정 증가가 39억 원을 만들었습니다.' }, { t: '물류비가 매출보다 빨리 늘었습니다', d: '매출은 8.2%, 물류비는 17.1% 늘었습니다. 제습기 장기 보관이 원인입니다.' }, { t: '광고비는 4분기에 줄어듭니다', d: '신제품 출시 광고가 9월에 끝나 4분기에는 9억 원 줄 예정입니다.' }], { size: 16 });

const ch = [['온라인', [427, 446, 438, 487, 533]], ['할인점', [356, 352, 322, 340, 334]], ['대리점', [261, 259, 244, 251, 245]], ['수출', [143, 148, 141, 158, 172]]];
p = d.slide({ title: '온라인 비중이 41.5%까지 올라 할인점과의 격차가 커졌습니다', section: '채널', source: '출처: 영업관리시스템, 채널별 순매출', notes: '온라인이 1년 새 24.8% 늘었습니다. 할인점은 6.2% 줄었고, 대형 유통사 재계약 조건 협의가 11월에 시작됩니다.' });
[l, r] = p.body.cols([8, 5]);
p.chart(l, { type: 'stacked', title: '채널별 매출', unit: '억 원', cats: Q, series: ch.map(([name, values]) => ({ name, values })), totals: true });
p.table(r, { title: '3분기 채널 성과', unit: '억 원', head: ['채널', '매출', '비중', '전년비'], widths: [1.2, 1, 1, 1], hlRow: 0, total: true, size: 14, rows: [...ch.map(([n, v]) => [n, v[4], rate(v[4], 1284), yoy(v[4], v[0])]), ['합계', 1284, '100.0%', yoy(1284, 1187)]] });

p = d.slide({ title: '상위 5개 제품이 매출의 46%를 차지하고, 그중 하나만 뒷걸음쳤습니다', section: '제품과 거래처', source: '출처: 영업관리시스템, 2026년 7~9월. 거래처명은 약칭', notes: '제습기 하나가 줄었지만 재고에 미친 영향은 가장 큽니다. 오른쪽 거래처 표에서는 한빛몰 의존도를 봐 주세요.' });
[r, l] = p.body.cols([1, 1], 0.7);
p.chart(l, { type: 'bar', title: '제품별 매출 상위 5와 전년비', unit: '억 원', cats: ['음식물처리기 +23.5%', '공기청정기 +6.0%', '정수기 렌탈 +14.2%', '무선청소기 +2.1%', '제습기 △17.3%'], series: [{ name: '매출', values: [168, 142, 121, 98, 62] }], highlight: -1 });
p.table(r, { title: '거래처별 매출 상위 5', unit: '억 원', size: 14, head: ['거래처', '채널', '매출', '비중', '전년비'], widths: [1.4, 1, 0.9, 0.9, 1], align: ['left', 'left', 'right', 'right', 'right'], rows: [['한빛몰', '온라인', 214, 178], ['다모아마트', '할인점', 131, 139], ['새봄닷컴', '온라인', 127, 98], ['우리홈플라자', '할인점', 88, 92], ['코스모 상사', '수출', 64, 51]].map(([n, c, v, o]) => [n, c, v, rate(v, 1284), { t: yoy(v, o), tone: v < o ? 'neg' : 'ink' }]) });

const exp = [['인건비', 145, 142, '채용 7명을 4분기로 미룸'], ['물류비', 85, 96, '제습기 보관료 6억 원, 온라인 배송 증가 5억 원'], ['광고비', 80, 88, '음식물처리기 2세대 출시 광고'], ['연구개발비', 44, 41, '시제품 제작 일정 이월'], ['기타', 58, 57, '소모품비 절감']];
p = d.slide({ title: '판매관리비가 예산을 12억 원 넘었고, 초과분은 물류비와 광고비입니다', section: '비용', source: '출처: 관리회계, 2026년 3분기 예산 대비', notes: '물류비와 광고비 초과 19억 원을 다른 항목에서 7억 원 줄여 막았습니다. 광고비는 일회성이지만 물류비는 그대로 두면 이어집니다.' });
p.table(p.body, { title: '항목별 예산과 집행', unit: '억 원', size: 15, total: true, head: ['항목', '예산', '집행', '차이', '집행률', '매출 대비', '사유와 조치'], widths: [1.4, 0.9, 0.9, 0.9, 1, 1, 4], align: ['left', 'right', 'right', 'right', 'right', 'right', 'left'],
  rows: [...exp.map(([n, x, y, why]) => [{ t: n, bold: true }, x, y, { t: (y > x ? '+' : '△') + Math.abs(y - x), tone: y - x > 5 ? 'neg' : 'ink', bold: y - x > 5 }, rate(y, x), pct(y / 12.84), { t: why, color: 'sub' }]), ['합계', S(exp, (e) => e[1]), S(exp, (e) => e[2]), '+' + (S(exp, (e) => e[2]) - S(exp, (e) => e[1])), rate(424, 412), pct(424 / 12.84), '4분기 물류비 절감 과제로 관리']] });

p = d.slide({ title: '재고가 47일까지 쌓이면서 영업현금흐름이 25억 원 줄었습니다', section: '재고와 현금', source: '출처: 재무회계시스템, 분기 말 기준. 재고일수 = 분기 말 재고 ÷ 일평균 매출원가', notes: '두 그림을 함께 봐 주세요. 재고 하루는 매출원가로 약 8억 원입니다.' });
[l, r] = p.body.cols([1, 1], 0.8);
p.chart(l, { type: 'line', title: '재고일수', unit: '일', cats: Q, series: [{ name: '재고일수', values: [39, 40, 41, 44, 47] }], target: { value: 42, label: '목표' }, min: 30, max: 50, callout: { at: 3, text: '제습기 입고 후 급증' } });
p.chart(r, { type: 'column', title: '영업현금흐름', unit: '억 원', cats: Q, series: [{ name: '영업현금흐름', values: [102, 121, 84, 96, 71] }], highlight: -1 });

p = d.slide({ title: '4분기 매출 1,340억 원이면 연간 계획을 25억 원 넘깁니다', section: '전망', source: '출처: 경영기획팀 추정(2026년 10월 15일). 연간 계획 매출 4,980억 원', notes: '기본 시나리오의 전제는 제습기 할인 판매로 재고를 43일까지 낮추는 것입니다.' });
[l, r] = p.body.cols([6, 7], 0.7);
p.chart(l, { type: 'column', title: '분기별 매출과 4분기 전망', unit: '억 원', cats: ['1분기', '2분기', '3분기', '4분기(전망)'], series: [{ name: '매출', values: [1145, 1236, 1284, 1340] }], highlight: 2, forecast: 3 });
p.options(r, { pick: 1, tag: '', options: [{ name: '보수' }, { name: '기본' }, { name: '낙관' }], rows: [['4분기 매출', '1,290억 원', '1,340억 원', '1,385억 원'], ['연간 매출', '4,955억 원', '5,005억 원', '5,050억 원'], ['계획 대비', '99.5%', '100.5%', '101.4%'], ['4분기 영업이익', '92억 원', '101억 원', '108억 원'], ['연말 재고일수', '46일', '43일', '42일'], ['전제', '추석 이후 소비 둔화', '제습기 재고 소진', '수출 물량 앞당김']] });

p = d.slide({ title: '4분기에는 재고, 물류비, 생활가전 이익률 세 가지를 관리합니다', section: '과제', source: '진행 상황은 매주 월요일 경영회의에서 점검합니다', notes: '재고 과제 두 건의 기한이 가장 빠릅니다. 늦어지면 물류비 목표도 함께 어긋납니다.' });
p.table(p.body, { head: ['과제', '목표', '현재', '담당', '기한', '상태'], widths: [4.4, 1.7, 1.2, 1.5, 1.1, 1.1], align: ['left', 'left', 'left', 'left', 'left', 'left'], size: 14, rows: [
  [['제습기 재고 할인 판매', '온라인 전용 묶음 상품, 최대 20% 할인'], '1만 2천 대 소진', '2천 대', '생활가전사업부', '11. 30.', ['진행', 'pos']],
  [['생활가전 발주량 조정', '4분기 입고분 30% 축소 협의'], '재고 43일', '47일', '구매팀', '10. 31.', ['지연', 'neg']],
  [['외부 창고 계약 축소', '3곳에서 1곳으로 통합'], '월 2억 원 절감', '협의 중', '물류팀', '12. 15.', ['진행', 'pos']],
  [['무료 배송 기준 조정', '3만 원에서 5만 원으로'], '배송비 △8%', '시험 운영', '온라인영업팀', '11. 15.', ['진행', 'pos']],
  [['제습기 부품 공용화', '2027년 모델 원가 6% 절감'], '이익률 +1.2%p', '설계 검토', '연구소', '12. 31.', ['시작 전', 'warn']],
].map(([[t, x], ...v]) => { const [st, tone] = v.pop(); return [{ runs: [{ t, bold: true, br: true }, { t: x, size: 12, color: 'sub' }] }, ...v, { t: st, tone, bold: true }]; }) });

p = d.slide({ title: '부록. 최근 5개 분기 요약 손익', section: '부록', source: '출처: 재무회계시스템, 연결 기준', notes: '참고 자료입니다.' });
p.table(p.body, { unit: '억 원', head: ['구분', ...Q, '전년비'], widths: [1.7, 1, 1, 1, 1, 1, 1], hlCol: 5, size: 14, group: [0, 2, 4], rows: [
  ['매출', ...pl.sales, yoy(1284, 1187)], ['  매출원가', ...pl.cogs, yoy(764, 713)], ['매출총이익', ...gross, yoy(gross[4], gross[0])], ['  판매관리비', ...pl.sga, yoy(424, 388)], ['영업이익', ...op, yoy(op[4], op[0])],
  ['  매출총이익률', ...gross.map((v, i) => rate(v, pl.sales[i])), '+0.6%p'], ['  영업이익률', ...op.map((v, i) => rate(v, pl.sales[i])), '+0.2%p']] });

d.save('quarterly_report.pptx', { preview: 'quarterly_report.preview.pptx' }); // preview: 확인·PDF용, 전달은 앞의 파일만
