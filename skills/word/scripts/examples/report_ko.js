// Korean report house style for docx-js: copy, then replace the content block.
// Run: node scripts/examples/report_ko.js report.docx   (needs `docx`: node -e "require('docx')" 2>/dev/null || npm install -g docx)
const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, Table, TableRow, TableCell, WidthType, ShadingType,
  AlignmentType, LevelFormat, Footer, PageNumber, TableOfContents, PageBreak, BorderStyle, Tab,
} = require('docx');

const FONT = 'Malgun Gothic';            // delivered font; preview copies swap it (see SKILL.md)
const MARGIN = 1134;                     // 20 mm in DXA
const W = 11906 - 2 * MARGIN;            // A4 text width = 9638 DXA
const NAVY = '1F3864', GRAY = '595959', RULE = 'BFBFBF';

// --- house style: Normal 10.5pt / 1.5 lines, Title, Heading 1-2 (keep with next), Caption, Source
const styles = {
  default: { document: { run: { font: FONT, size: 21 }, paragraph: { spacing: { after: 120, line: 360 } } } },
  paragraphStyles: [
    { id: 'Title', name: 'Title', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { size: 48, bold: true, color: NAVY }, paragraph: { alignment: AlignmentType.CENTER, spacing: { after: 240, line: 300 } } },
    { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { size: 30, bold: true, color: NAVY }, paragraph: { keepNext: true, keepLines: true, spacing: { before: 360, after: 160, line: 300 }, outlineLevel: 0 } },
    { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { size: 24, bold: true, color: NAVY }, paragraph: { keepNext: true, keepLines: true, spacing: { before: 240, after: 120, line: 300 }, outlineLevel: 1 } },
    { id: 'Caption', name: 'Caption', basedOn: 'Normal', next: 'Normal', quickFormat: true,
      run: { size: 20, bold: true }, paragraph: { keepNext: true, spacing: { before: 120, after: 60, line: 276 } } },
    { id: 'Source', name: 'Source', basedOn: 'Normal', next: 'Normal',
      run: { size: 18, color: GRAY }, paragraph: { spacing: { before: 60, after: 200, line: 276 } } },
  ],
};
// 개조식 bullets: □ level 0, ○ level 1, - level 2 (never type the symbol into the text)
const numbering = { config: [{ reference: 'gaejo', levels: ['□', '○', '-'].map((text, level) => ({
  level, format: LevelFormat.BULLET, text, alignment: AlignmentType.LEFT,
  style: { paragraph: { indent: { left: 400 + level * 400, hanging: 300 } } } })) }] };

const p = (text) => new Paragraph({ children: [new TextRun(text)] });
const li = (text, level = 0) => new Paragraph({ numbering: { reference: 'gaejo', level }, spacing: { after: 60 }, children: [new TextRun(text)] });
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const caption = (t, unit) => new Paragraph({ style: 'Caption', tabStops: [{ type: 'right', position: W }],
  children: [new TextRun(t), ...(unit ? [new TextRun({ children: [new Tab(), `(단위: ${unit})`], bold: false, size: 18, color: GRAY })] : [])] });
const source = (t) => new Paragraph({ style: 'Source', children: [new TextRun(t)] });

// Table: header row repeats on each page, rows never split, text left / numbers right, unit in caption or header.
const isNum = (v) => /^[-+]?[\d,.]+(%|%p)?$/.test(v);
const cell = (text, w, { head = false, fill } = {}) => new TableCell({
  width: { size: w, type: WidthType.DXA },
  shading: fill ? { type: ShadingType.CLEAR, fill, color: 'auto' } : undefined,
  margins: { top: 60, bottom: 60, left: 100, right: 100 },
  borders: { top: { style: BorderStyle.NONE }, left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
    bottom: { style: BorderStyle.SINGLE, size: head ? 8 : 4, color: head ? '000000' : RULE } },
  children: [new Paragraph({ spacing: { after: 0, line: 276 }, keepNext: head,
    alignment: head ? AlignmentType.CENTER : isNum(text) ? AlignmentType.RIGHT : AlignmentType.LEFT,
    children: [new TextRun({ text, bold: head, size: 20 })] })],
});
function table(headers, rows, widths) {
  const sum = widths.reduce((a, b) => a + b, 0);
  if (sum !== W) { // scale to the text width instead of refusing
    widths = widths.map((w) => Math.round((w * W) / sum));
    widths[widths.length - 1] += W - widths.reduce((a, b) => a + b, 0);
  }
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: widths,
    borders: { top: { style: BorderStyle.SINGLE, size: 8, color: '000000' } },
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true, children: headers.map((h, i) => cell(h, widths[i], { head: true, fill: 'E8EDF5' })) }),
      ...rows.map((r) => new TableRow({ cantSplit: true, children: r.map((v, i) => cell(v, widths[i])) })),
    ],
  });
}

// --- content (conclusion first, every number with source and period, assertion headings)
const body = [
  h1('1. 요약: 문의는 12.4% 늘었지만 대기시간은 29.3% 줄었다'),
  p('2026년 하반기(7~11월 실적, 12월 예상) 고객지원센터는 월평균 48,200건의 문의를 처리했다. 문의량은 전년 동기 대비 12.4% 늘었지만 평균 응대 대기시간은 41초에서 29초로 29.3% 줄었다. 챗봇 1차 해결률이 38%에서 52%로 오른 것이 가장 큰 요인이다.'),
  li('고객만족도(CSAT) 4.42점(5점 만점), 목표 4.30점 대비 0.12점 초과 달성'),
  li('첫 통화 해결률(FCR) 78.6%, 목표 80.0% 대비 1.4%p 미달'),
  li('상담사 이직률 연환산 21.3%, 전년 34.0% 대비 12.7%p 개선'),
  h1('2. 핵심 성과 지표: 챗봇 처리량이 다섯 달 새 47% 늘었다'),
  h2('2.1 월별 처리 실적'),
  caption('표 1. 월별 처리 실적', '건, 초, 점'),
  table(['구분', '7월', '8월', '9월', '10월', '11월', '12월(예상)'],
    [['총 문의(건)', '45,120', '47,890', '46,300', '49,750', '50,210', '49,900'],
     ['챗봇 처리(건)', '18,050', '21,550', '22,690', '25,370', '26,610', '26,450'],
     ['평균 대기(초)', '36', '33', '31', '28', '26', '25'],
     ['CSAT(점)', '4.31', '4.36', '4.40', '4.45', '4.49', '4.50']],
    [1880, 1260, 1260, 1260, 1260, 1260, 1458]),
  source('출처: 고객지원센터 CTI·챗봇 로그, 2026. 12. 15. 추출. 12월은 예상치.'),
  h2('2.2 채널별 비중'),
  p('전화 채널 비중은 7월 46%에서 11월 33%로 낮아졌고, 같은 기간 챗봇과 카카오톡 상담이 각각 9%p, 4%p 늘었다. 이메일은 8% 안팎으로 변화가 없었다.'),
  caption('표 2. 채널별 문의 비중', '%'),
  table(['채널', '7월', '11월', '증감(%p)'],
    [['전화', '46', '33', '-13'], ['챗봇', '40', '49', '+9'], ['카카오톡', '6', '10', '+4'], ['이메일', '8', '8', '0']],
    [3638, 2000, 2000, 2000]),
  source('출처: 고객지원센터 채널별 접수 로그, 2026년 7월·11월.'),
  h1('3. 주요 이슈: 장애 공지 지연이 문의 급증을 불렀다'),
  p('10월 둘째 주 결제 시스템 장애 당일 문의가 4,800건 몰리며 최대 대기시간이 3분 12초까지 늘었다. 장애 공지가 앱 푸시보다 40분 늦게 게시된 것이 직접 원인이다.'),
  li('장애 공지 SLA 없음'),
  li('개발·운영·CS 간 공지 책임 주체가 정해져 있지 않음', 1),
  li('첫 통화 해결률 미달'),
  li('환불·교환 문의의 31%가 물류팀 확인을 거쳐 재문의로 이어짐', 1),
  h1('4. 2027년 상반기 실행 계획'),
  caption('표 3. 실행 과제'),
  table(['과제', '담당', '완료 시점', '기대 효과'],
    [['장애 공지 SLA 15분 수립', 'CX운영팀', '2027. 1.', '장애 시 문의 30% 감소'],
     ['물류 조회 권한 상담사 부여', 'CX시스템팀', '2027. 2.', 'FCR 3%p 상승'],
     ['챗봇 환불 시나리오 확장', 'AI상담팀', '2027. 3.', '챗봇 해결률 60%']],
    [3438, 1800, 1600, 2800]),
  source('기대 효과는 CX운영팀 추정치(2026. 12.).'),
];

const doc = new Document({
  creator: 'ClawPod Agent', title: '2026년 하반기 고객지원센터 운영 성과 보고서', styles, numbering,
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: MARGIN, bottom: MARGIN, left: MARGIN, right: MARGIN } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: ['- ', PageNumber.CURRENT, ' -'], size: 18, color: GRAY })] })] }) },
    children: [
      new Paragraph({ spacing: { before: 3600 }, alignment: AlignmentType.CENTER, children: [new TextRun({ text: '2026년 하반기', size: 32, color: GRAY })] }),
      new Paragraph({ style: 'Title', border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: NAVY, space: 12 } },
        children: [new TextRun('고객지원센터 운영 성과 보고서')] }),
      new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 480 }, children: [new TextRun({ text: '고객경험본부 · 2026. 12. 17.', size: 24 })] }),
      new Paragraph({ children: [new PageBreak()] }),
      new Paragraph({ spacing: { after: 240 }, children: [new TextRun({ text: '목차', size: 30, bold: true, color: NAVY })] }), // not a heading, so it stays out of the TOC
      new TableOfContents('목차', { hyperlink: true, headingStyleRange: '1-2' }),
      new Paragraph({ children: [new PageBreak()] }),
      ...body,
    ],
  }],
});

Packer.toBuffer(doc).then((b) => { fs.writeFileSync(process.argv[2] || 'report.docx', b); console.log('wrote', process.argv[2] || 'report.docx'); });
