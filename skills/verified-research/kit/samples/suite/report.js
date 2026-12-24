// 기술·공급사 검토 보고서 견본(5쪽 + 3년 비용 엑셀): 답이 조건 하나(PC 오피스가 필요한 사람 수)로 갈리는 경우.   node report.js [out 폴더]
const path = require('path'), out = path.resolve(process.argv[2] || 'out');
const r = require('../../report.js')({ notes: path.join(__dirname, 'notes.md'), theme: 'wine', title: '협업 서비스 통합 검토', org: '한울정밀 경영지원실' });
const { num } = r;

const N = 80, M = 36, FX = 1338.9;                                                              // 인원, 개월, 원/달러
const fee = { nw: 7000, nwPlus: 11000, basic: 9500, std: 18900, prem: 29700, apps: 13200, gStart: 7 * FX, gStd: 14 * FX, gPlus: 22 * FX };   // 1인 월, 연간 약정, 세금 별도
const man = (v) => num(v / 10000), all = (f) => f * N * M;
const ms = (k) => (fee.std * k + fee.basic * (N - k)) * M, nw = (k) => (fee.nw * N + fee.apps * k) * M;
const even = Math.ceil((fee.nw * N - fee.basic * N) / (fee.std - fee.basic - fee.apps));         // 이 인원부터 Microsoft 365만 쓰는 쪽이 싸다
const at = [0, 20, 40, 60, 80];

r.save(path.join(out, '협업서비스_검토'), [
  r.cover.number({ kind: '공급사 검토 보고서', question: '메일·문서·메신저를 하나로 합치려면 무엇을 골라야 하는가', value: String(even), unit: '명', answer: `PC용 엑셀·워드를 새로 사야 하는 직원이\n${even}명 이상이면 Microsoft 365,\n그보다 적으면 네이버웍스가 싸다`, meta: [['보고', '경영지원 이사'], ['기준일', '2026. 12. 24.'], ['조건', `직원 ${N}명, 3년, 연간 약정`]] }),

  r.summary({ message: '사무직 40명이 PC용 오피스를 쓴다면 Microsoft 365 혼합 구성을 권한다. 이미 산 오피스가 있다면 네이버웍스로 충분하다.', points: [
    ['비용', `사무직 40명 기준 3년 ${man(ms(40))}만 원. 네이버웍스에 오피스를 더한 구성보다 ${man(ms(40) - nw(40))}만 원 비싸지만 공급사가 하나다.`],
    ['최저가', `네이버웍스 Standard만 쓰면 3년 ${man(all(fee.nw))}만 원. PC용 오피스는 들어 있지 않다.`],
    ['제외', 'Google Workspace는 달러 결제이고 저장 위치로 한국을 고를 수 없어 3순위로 두었다.']], ask: 'PC용 오피스가 필요한 인원을 1월 15일까지 세고, 두 회사에 3년 견적을 요청하도록 승인해 주십시오.' }),
  r.h1('답을 가르는 것은 오피스가 필요한 사람 수다'),
  r.lead('네이버웍스에는 PC에 설치하는 엑셀과 워드가 없다. 필요한 사람만큼 오피스를 따로 사야 하므로, 그 수가 늘수록 Microsoft 365가 유리해진다.'),
  r.figure({ title: `${even}명부터 Microsoft 365가 싸진다`, unit: `3년 비용, 만 원, 세금 별도`, chart: () => r.column({ cats: at.map((k) => `${k}명`), series: [{ name: 'Microsoft 365 혼합', values: at.map((k) => Math.round(ms(k) / 10000)) }, { name: '네이버웍스+오피스', values: at.map((k) => Math.round(nw(k) / 10000)) }], height: 74, alt: at.map((k) => `${k}명: Microsoft ${man(ms(k))}, 네이버웍스 ${man(nw(k))}`).join('; ') }),
    source: r.from('mskrw1', 'mskrw2', 'nwprice', `가로축은 ${N}명 가운데 PC용 오피스가 필요한 인원. Microsoft 원화 값은 판매사 세 곳이 정가로 적은 값이다`) }),
  r.p(`40명일 때 두 구성의 차이는 3년에 ${man(ms(40) - nw(40))}만 원, 한 달에 ${num((ms(40) - nw(40)) / M / 10000, 1)}만 원이다. 이 정도 차이라면 비용보다 관리할 공급사 수와 기능으로 정하는 편이 낫다.`),

  r.h1('모두 같은 등급으로 사면 값이 네 배 넘게 벌어진다'),
  r.figure({ title: `${N}명 전원이 한 등급을 쓸 때의 3년 비용`, unit: '만 원, 세금 별도', chart: () => { const x = [['네이버웍스 Standard', fee.nw], ['Google Starter', fee.gStart], ['MS Basic', fee.basic], ['네이버웍스 Plus', fee.nwPlus], ['Google Standard', fee.gStd], ['MS Standard', fee.std], ['Google Plus', fee.gPlus], ['MS Premium', fee.prem]].sort((a, b) => a[1] - b[1]); return r.bar({ cats: x.map((v) => v[0]), values: x.map((v) => Math.round(all(v[1]) / 10000)), highlight: [x.findIndex((v) => v[0] === '네이버웍스 Standard'), x.findIndex((v) => v[0] === 'MS Standard')], height: 62, alt: x.map((v) => `${v[0]} ${man(all(v[1]))}만 원`).join(', ') }); },
    source: r.from('nwprice', 'mskrw1', 'gwprice', 'fx', `계산식: 1인 월 요금 × ${N}명 × ${M}개월. 달러는 ${num(FX, 1)}원으로 바꿨다. 이전 작업비와 교육비는 넣지 않았다`) }),
  r.p(`Google Standard는 환율이 10% 움직이면 3년 비용이 ${man(all(fee.gStd) * 0.9)}만 원에서 ${man(all(fee.gStd) * 1.1)}만 원 사이로 바뀐다. Microsoft는 2026년 7월에 Basic과 Standard의 달러 정가를 올렸으므로[@msusd], 3년 고정 단가를 계약 조건으로 요구한다.`),

  r.h1('기능에서 갈리는 곳은 여섯 가지다'),
  r.lead('메일, 메신저, 화상회의, 2단계 인증은 세 회사 모두 갖췄다. 우리 업무에서 차이가 나는 항목만 비교했다.'),
  r.compare({ title: '우리에게 중요한 차이', pick: 1, head: ['항목', 'Microsoft 365\nStandard', '네이버웍스\nStandard', 'Google\nStandard'], widths: [19, 28, 28, 25], align: 'llll', rows: [
    ['PC용 엑셀·워드', '포함[@msplan]', '없음. 문서 공동 편집은 월 2,500원 추가[@nwprice]', '없음. 웹 편집기만[@gwprice]'],
    ['한글 파일 보기', '지원 목록에 없음[@mshwp]', '지원한다고 명시[@nwhwp]', '지원 목록에 없음[@gwhwp]'],
    ['저장 공간', '메일 100GB, 파일 1인 1TB[@msplan]', '메일 100GB, 파일 1인 100GB[@nwprice]', '메일·파일 합쳐 1인 2TB[@gwprice]'],
    ['도면 유출 방지(DLP)', 'Premium부터[@msplan]', '등급별 범위 확인 필요', 'Enterprise부터[@gwdlp]'],
    ['저장 위치', '한국 테넌트의 메일함은 한국[@msloc]', '드라이브는 춘천·세종[@nwdata]', '미국·유럽 중 선택[@gwregion]'],
    ['해지 뒤 자료 보관', '90일[@msend]', '7일[@nwterms]', '취소하면 삭제[@gwcancel]']] }),
  r.callout('도면이 걱정이면', `Microsoft 365도 Standard까지는 유출 방지 기능이 없다. ${N}명 전원을 Premium으로 올리면 3년에 **${man(all(fee.prem) - all(fee.std))}만 원**이 더 든다. 도면을 다루는 사람만 Premium으로 사는 방법을 견적에 넣는다.`),

  r.h1('떠날 때의 조건까지 보고 계약한다'),
  r.p('해지한 뒤 자료를 꺼낼 수 있는 기간이 회사마다 크게 다르다. 네이버웍스는 7일이다. 어느 쪽을 고르든 계약 전에 메일 한 사람분을 내보내 다시 열어 보는 시험을 한다.'),
  r.p('가동률 약속은 세 곳 모두 99.9%로 알려져 있다[@nwsla][@gwsla][@msout]. 다만 Microsoft 365의 2026년 1분기 실적은 99.526%로 그보다 낮았다[@msup]. 전 세계 평균이라 계약 위반이라고 단정할 수는 없지만, 장애 때 쓸 비상 연락 수단은 따로 정해 둔다.'),
  r.timeline([{ date: '1월 15일', text: 'PC용 오피스가 필요한 인원과 보유 라이선스 집계', on: true }, { date: '1월 말', text: '판매사 2곳과 네이버웍스에서 3년 견적', on: true }, { date: '2월', text: '10명이 30일 시험: 한글 파일, 도면, 메일 이전', on: true }, { date: '3월', text: '계약, 부서별 이전 시작' }], { title: '결정까지의 순서' }),

  r.h1('확실한 것, 엇갈리는 것, 모르는 것', { number: false }),
  r.certainty({
    sure: ['네이버웍스와 Google의 요금은 공식 요금 페이지에서 확인했다[@nwprice][@gwprice].', '직원 50~249명 제조업체의 93.0%가 이미 클라우드를 쓴다. 도입 자체는 드문 선택이 아니다[@nia].'],
    split: [['같은 Microsoft 365 Standard의 값', '18,900원과 15,600원이 함께 보인다. 뒤의 값은 판매사의 신규 첫해 특가라 3년 계산에는 정가를 썼다[@mskrw1][@mskrw3].']],
    unknown: [['Microsoft의 공식 원화 정가', '한국 공식 페이지를 열지 못했다. 판매사 세 곳의 값이 서로 같다는 점까지만 확인했다.'], ['네이버웍스 메일의 저장 위치와 회의 녹화', '공식 문서에서 찾지 못했다. 견적 때 서면으로 묻는다.']] }),
  r.sources({ note: '1차는 공급사와 정부의 원문, 2차는 판매사와 언론 자료다.' }),
], { footer: '사내용', xlsx: [
  { name: '갈리는 인원', title: 'PC용 오피스가 필요한 인원에 따른 3년 비용', note: '원, 세금 별도, 연간 약정. 요금이 3년 동안 같다고 가정합니다',
    inputs: [['전체 직원', N, 'staff', '명'], ['계약 기간', M, 'months', '개월'], ['Microsoft 365 Basic', fee.basic, 'ms_basic', '원/월 [@mskrw1]', '#,##0'], ['Microsoft 365 Standard', fee.std, 'ms_std', '원/월 [@mskrw1]', '#,##0'], ['네이버웍스 Standard', fee.nw, 'nw_std', '원/월 [@nwprice]', '#,##0'], ['Microsoft 365 Apps(오피스만)', fee.apps, 'apps', '원/월 [@mskrw2]', '#,##0']],
    head: ['PC 오피스 필요 인원', 'Microsoft 365 혼합', '네이버웍스+오피스', '차이', '싼 쪽'], widths: [32, 22, 22, 18, 20],
    rows: [0, 10, 20, 30, 40, 50, even, 60, 70, 80].map((k) => [k, '=(ms_std*B{r}+ms_basic*(staff-B{r}))*months', '=(nw_std*staff+apps*B{r})*months', '=C{r}-D{r}', '=IF(E{r}<0,"Microsoft 365","네이버웍스")']), formats: ['0"명"', '#,##0', '#,##0', '+#,##0;-#,##0;0', ''], pick: 4 },
  { name: '등급별 비용', title: '전원이 한 등급을 쓸 때의 3년 비용', note: '세금 별도, 연간 약정', inputs: [['환율', FX, 'fx', '원/달러 [@fx]', '#,##0.0'], ['해마다 요금 인상률', 0, 'raise', '가정. 5%를 넣으면 2·3년 차에 반영됩니다', '0%']],
    head: ['서비스', '등급', '1인 월 요금', '통화', '원화 월 요금', '3년 비용', '부가세 포함'], widths: [22, 20, 14, 10, 16, 18, 18], formats: ['', '', '#,##0', '', '#,##0', '#,##0', '#,##0'],
    rows: [['네이버웍스', 'Standard', 7000, '원'], ['네이버웍스', 'Standard Plus', 11000, '원'], ['Microsoft 365', 'Business Basic', 9500, '원'], ['Microsoft 365', 'Business Standard', 18900, '원'], ['Microsoft 365', 'Business Premium', 29700, '원'], ['Google Workspace', 'Business Starter', 7, '달러'], ['Google Workspace', 'Business Standard', 14, '달러'], ['Google Workspace', 'Business Plus', 22, '달러']].map((x) => [...x, '=IF(E{r}="달러",D{r}*fx,D{r})', '=F{r}*staff*12*(1+(1+raise)+(1+raise)^2)', '=G{r}*1.1']), source: '자료: 네이버클라우드[@nwprice], Google[@gwprice], Microsoft 판매사[@mskrw1]. 3년 = 36개월' }] });
