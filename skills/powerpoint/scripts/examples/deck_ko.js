// Verified Korean example deck (pptxgenjs). Run: node deck_ko.js deck.pptx
// Deliver font: Malgun Gothic everywhere. Preview with a font-replaced copy (see SKILL.md "Korean decks").
const pptxgen = require('pptxgenjs');
const React = require('react');
const ReactDOMServer = require('react-dom/server');
const sharp = require('sharp');
const { FaHeadset, FaRobot, FaChartLine } = require('react-icons/fa');

const F = 'Malgun Gothic';
const C = { navy: '0B3C5D', teal: '028090', mint: '02C39A', light: 'EAF4F4', text: '1F2937', muted: '6B7280', white: 'FFFFFF' };
const SRC = '출처: 고객지원센터 CTI·챗봇 로그, 2026년 7~11월';

async function icon(Comp, color) {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Comp, { color: '#' + color, size: 256 }));
  return 'image/png;base64,' + (await sharp(Buffer.from(svg)).png().toBuffer()).toString('base64');
}

(async () => {
  const pres = new pptxgen();
  pres.layout = 'LAYOUT_16x9'; // 10 x 5.625 in
  const title = (s, t) => s.addText(t, { x: 0.5, y: 0.35, w: 9, h: 0.7, fontFace: F, fontSize: 28, bold: true, color: C.navy, margin: 0 });
  const source = (s, t) => s.addText(t, { x: 0.5, y: 5.1, w: 9, h: 0.3, fontFace: F, fontSize: 11, color: C.muted, margin: 0 });

  // 1. Title: the conclusion, not the topic
  let s = pres.addSlide(); s.background = { color: C.navy };
  s.addText('AI 고객상담 플랫폼을 도입해 대기시간을 절반으로 줄이겠습니다', { x: 0.6, y: 1.3, w: 8.8, h: 1.4, fontFace: F, fontSize: 32, bold: true, color: C.white, margin: 0, valign: 'top' });
  s.addText('2027년 실행안: 예산 12.7억 원, 연간 운영비 18억 원 절감(추정)', { x: 0.6, y: 2.9, w: 8.8, h: 0.5, fontFace: F, fontSize: 18, color: 'CADCFC', margin: 0 });
  s.addText('고객경험본부 · 2026. 12. 17.', { x: 0.6, y: 4.6, w: 6, h: 0.4, fontFace: F, fontSize: 14, color: 'CADCFC', margin: 0 });
  s.addNotes('결론(대기시간 절반, 예산 12.7억 원)을 먼저 말합니다.');

  // 2. Agenda
  s = pres.addSlide(); title(s, '목차');
  ['현황: 문의 증가와 대기 지연', '해결 방안: AI 상담 플랫폼', '기대 효과', '추진 일정과 예산', '의사결정 요청'].forEach((t, i) => {
    s.addShape(pres.shapes.OVAL, { x: 0.8, y: 1.3 + i * 0.75, w: 0.5, h: 0.5, fill: { color: C.teal } });
    s.addText(String(i + 1), { x: 0.8, y: 1.3 + i * 0.75, w: 0.5, h: 0.5, align: 'center', valign: 'middle', fontFace: F, fontSize: 16, bold: true, color: C.white, margin: 0 });
    s.addText(t, { x: 1.5, y: 1.3 + i * 0.75, w: 7, h: 0.5, valign: 'middle', fontFace: F, fontSize: 20, color: C.text, margin: 0 });
  });

  // 3. Big numbers, each with its period
  s = pres.addSlide(); title(s, '문의는 12.4% 늘었고 장애 때 대기가 3분을 넘었다');
  [['48,200건', '월평균 문의량\n(전년 동기 대비 +12.4%)'], ['3분 12초', '10월 결제 장애일\n최대 대기시간'], ['78.6%', '첫 통화 해결률\n(목표 80%)']].forEach(([n, l], i) => {
    const x = 0.5 + i * 3.1;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.4, w: 2.8, h: 2.8, fill: { color: C.light } });
    s.addText(n, { x, y: 1.7, w: 2.8, h: 1.0, align: 'center', fontFace: F, fontSize: 36, bold: true, color: C.teal, margin: 0 });
    s.addText(l, { x: x + 0.15, y: 2.9, w: 2.5, h: 1.0, align: 'center', valign: 'top', fontFace: F, fontSize: 14, color: C.text, margin: 0 });
  });
  source(s, SRC);

  // 4. Chart: title as slide text, thousands separators. Legend on the right: chart text has no East Asian
  // font slot, so a previewer may measure Korean legend entries too narrow and overlap them in a bottom row.
  s = pres.addSlide(); title(s, '챗봇 처리 비중은 53%로 올랐지만 아직 절반 수준');
  s.addText('월별 전체 문의와 챗봇 처리 (단위: 건)', { x: 0.5, y: 1.1, w: 5.8, h: 0.35, fontFace: F, fontSize: 14, bold: true, color: C.text, margin: 0 });
  s.addChart(pres.charts.BAR, [
    { name: '전체 문의', labels: ['7월', '8월', '9월', '10월', '11월'], values: [45120, 47890, 46300, 49750, 50210] },
    { name: '챗봇 처리', labels: ['7월', '8월', '9월', '10월', '11월'], values: [18050, 21550, 22690, 25370, 26610] },
  ], { x: 0.4, y: 1.5, w: 6.0, h: 3.5, barDir: 'col', chartColors: [C.navy, C.mint],
    showTitle: false, showLegend: true, legendPos: 'r', legendFontFace: F, legendFontSize: 12,
    catAxisLabelFontFace: F, valAxisLabelFontFace: F, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
    catAxisLabelColor: C.muted, valAxisLabelColor: C.muted, valAxisLabelFormatCode: '#,##0',
    valGridLine: { color: 'E5E7EB', size: 0.5 }, catGridLine: { style: 'none' } });
  s.addText([
    { text: '챗봇 처리율 40% → 53%', options: { bold: true, breakLine: true } },
    { text: '단순 조회는 자동화됐으나 환불·교환은 여전히 상담사 연결', options: { breakLine: true } },
    { text: '복합 문의 자동화가 다음 단계의 핵심', options: {} },
  ], { x: 6.7, y: 1.5, w: 2.9, h: 3.0, fontFace: F, fontSize: 14, color: C.text, paraSpaceAfter: 10, margin: 0, valign: 'top' });
  source(s, SRC);

  // 5. Icon rows
  s = pres.addSlide(); title(s, '세 가지 AI 기능으로 복합 문의까지 자동화한다');
  const rows = [[FaRobot, '생성형 AI 상담봇', '환불·교환·배송 등 복합 시나리오 120종을 자동 처리'], [FaHeadset, '상담사 코파일럿', '실시간 답변 추천과 통화 요약으로 후처리 시간 단축'], [FaChartLine, '품질 분석 대시보드', '모든 상담을 자동 분류해 반복 이슈를 주 단위로 보고']];
  for (let i = 0; i < rows.length; i++) {
    const [I, h, d] = rows[i]; const y = 1.3 + i * 1.2;
    s.addShape(pres.shapes.OVAL, { x: 0.6, y, w: 0.8, h: 0.8, fill: { color: C.teal } });
    s.addImage({ data: await icon(I, C.white), x: 0.78, y: y + 0.18, w: 0.44, h: 0.44 });
    s.addText(h, { x: 1.7, y, w: 7.8, h: 0.4, fontFace: F, fontSize: 18, bold: true, color: C.navy, margin: 0 });
    s.addText(d, { x: 1.7, y: y + 0.42, w: 7.8, h: 0.4, fontFace: F, fontSize: 14, color: C.text, margin: 0 });
  }

  // 6. Before / after
  s = pres.addSlide(); title(s, '도입 후 상담사 24명을 줄이고 24시간 응답한다');
  [['현재 (2026년 11월)', ['상담사 142명, 3교대', '평균 대기 29초', '첫 통화 해결률 78.6%', '야간 문의 익일 처리'], 'F3F4F6', C.text], ['도입 후 (2027년 말 목표)', ['상담사 118명 + AI', '평균 대기 15초 이하', '첫 통화 해결률 85% 이상', '24시간 즉시 응답'], C.teal, C.white]].forEach(([h, items, fill, col], i) => {
    const x = 0.5 + i * 4.6;
    s.addShape(pres.shapes.RECTANGLE, { x, y: 1.3, w: 4.4, h: 3.5, fill: { color: fill } });
    s.addText(h, { x: x + 0.3, y: 1.5, w: 3.8, h: 0.5, fontFace: F, fontSize: 20, bold: true, color: col, margin: 0 });
    s.addText(items.map((t, j) => ({ text: t, options: { bullet: true, breakLine: j < items.length - 1 } })), { x: x + 0.3, y: 2.2, w: 3.8, h: 2.4, fontFace: F, fontSize: 16, color: col, paraSpaceAfter: 8, margin: 0, valign: 'top' });
  });
  source(s, '현재: 인사 시스템·CTI(2026년 11월). 도입 후: 업체 제안서 기준 목표치');

  // 7. KPI cards, estimates marked as such
  s = pres.addSlide(); title(s, '연간 18억 원을 절감하고 대기시간을 절반으로 줄인다');
  [['18억 원', '연간 운영비 절감 (추정)'], ['-50%', '평균 대기시간 (목표)'], ['+6.4%p', '첫 통화 해결률 (목표)'], ['4.6점', 'CSAT (목표)']].forEach(([n, l], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.2 + Math.floor(i / 2) * 1.85;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.4, h: 1.65, fill: { color: C.light }, rectRadius: 0.1 });
    s.addText(n, { x: x + 0.3, y: y + 0.2, w: 3.8, h: 0.8, fontFace: F, fontSize: 36, bold: true, color: C.teal, margin: 0 });
    s.addText(l, { x: x + 0.3, y: y + 1.05, w: 3.8, h: 0.4, fontFace: F, fontSize: 14, color: C.text, margin: 0 });
  });
  source(s, '추정 근거: 상담사 24명 인건비(2026년 평균 7,500만 원/인) 기준. 목표치는 업체 제안서 기준');

  // 8. Timeline
  s = pres.addSlide(); title(s, '1년 안에 PoC부터 전 채널 확대까지 마친다');
  const ph = [['1분기', '요구사항 정의·업체 선정'], ['2분기', 'PoC (환불 시나리오)'], ['3분기', '전 채널 확대 적용'], ['4분기', '안정화·성과 측정']];
  s.addShape(pres.shapes.LINE, { x: 0.8, y: 2.6, w: 6.6, h: 0, line: { color: C.teal, width: 2 } });
  ph.forEach(([q, d], i) => {
    const x = 0.8 + i * 2.2; // last label ends at 9.35", inside the 0.5" margin
    s.addShape(pres.shapes.OVAL, { x: x - 0.15, y: 2.45, w: 0.3, h: 0.3, fill: { color: C.navy } });
    s.addText(q, { x: x - 0.15, y: 1.8, w: 1.9, h: 0.5, fontFace: F, fontSize: 18, bold: true, color: C.navy, margin: 0 });
    s.addText(d, { x: x - 0.15, y: 3.0, w: 1.9, h: 1.0, fontFace: F, fontSize: 14, color: C.text, margin: 0, valign: 'top' });
  });

  // 9. Budget table: text left, numbers right, unit once in the title
  s = pres.addSlide(); title(s, '2027년 예산 12.7억 원, 8.5개월이면 회수한다');
  const hdr = (t, align = 'right') => ({ text: t, options: { bold: true, color: C.white, fill: { color: C.navy }, align } });
  const row = (cells, bold = false) => cells.map((t, i) => ({ text: t, options: { align: i ? 'right' : 'left', bold } }));
  s.addText('(단위: 백만 원)', { x: 0.5, y: 1.05, w: 9, h: 0.3, fontFace: F, fontSize: 12, color: C.muted, align: 'right', margin: 0 });
  s.addTable([
    [hdr('항목', 'left'), hdr('1분기'), hdr('2분기'), hdr('3분기'), hdr('4분기'), hdr('합계')],
    row(['플랫폼 라이선스', '120', '120', '180', '180', '600']),
    row(['구축·연동', '250', '180', '90', '30', '550']),
    row(['교육·변화관리', '20', '40', '40', '20', '120']),
    row(['합계', '390', '340', '310', '230', '1,270'], true),
  ], { x: 0.5, y: 1.4, w: 9, colW: [2.6, 1.28, 1.28, 1.28, 1.28, 1.28], fontFace: F, fontSize: 14, color: C.text, border: { type: 'solid', pt: 0.5, color: 'D1D5DB' }, valign: 'middle', rowH: 0.5, margin: [0, 0.1, 0, 0.1] }); // table margins are inches; [0, 8, 0, 8] would squeeze each cell to one character
  s.addText('투자 회수 기간: 약 8.5개월 (연간 절감액 18억 원 추정 기준)', { x: 0.5, y: 4.2, w: 9, h: 0.4, fontFace: F, fontSize: 16, bold: true, color: C.teal, margin: 0 });
  source(s, '출처: 업체 견적(2026년 12월), 재무팀 검토 전');

  // 10. Decision request
  s = pres.addSlide(); s.background = { color: C.navy };
  s.addText('오늘 결정해 주실 사항', { x: 0.6, y: 0.9, w: 8.8, h: 0.8, fontFace: F, fontSize: 32, bold: true, color: C.white, margin: 0 });
  s.addText([
    { text: '2027년 예산 12.7억 원 승인', options: { bullet: true, breakLine: true } },
    { text: '1분기 업체 선정 TF 구성 (CX·IT·법무)', options: { bullet: true, breakLine: true } },
    { text: '2분기 PoC 결과에 따른 확대 여부 재승인 일정 확정', options: { bullet: true } },
  ], { x: 0.6, y: 2.0, w: 8.8, h: 2.2, fontFace: F, fontSize: 20, color: C.white, paraSpaceAfter: 12, margin: 0, valign: 'top' });

  await pres.writeFile({ fileName: process.argv[2] || 'deck.pptx' });
  console.log('written');
})();
