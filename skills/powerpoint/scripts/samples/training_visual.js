// 사내 교육·제품 소개 (테마 campus, 10장, 글은 적고 그림은 크게). 실행: node training_visual.js
// 흐름: 질문으로 시작 → 정답 풀이 → 우리 회사의 현실 → 언제 위험한가 → 기억할 규칙 → 눌렀을 때 → 습관 → 점검 → 마무리
const { createDeck, Area } = require('../kit/deck.js');
const d = createDeck({ theme: 'campus', title: '피싱 메일 대응 교육', org: '누리상사 정보보호팀', date: '2026년 12월 전 직원 교육' });

/** 메일 화면을 도형으로 그립니다. 글자는 모두 파워포인트에서 고칠 수 있습니다. marks가 있으면 의심할 곳에 번호를 붙입니다. */
function mail(p, a, m, marks) {
  p.rect(a, 'paper', { line: 'mute', lw: 1.25, name: '메일 창' });
  p.rect(new Area(a.x, a.y, a.w, 0.42), 'deep');
  p.text(new Area(a.x + 0.25, a.y, a.w - 0.5, 0.42), '받은 편지함', { size: 12, bold: true, color: 'paper', valign: 'middle' });
  const x = a.x + 0.3, w = a.w - 0.6, air = Math.max(0, a.h - 4.3) / 3; let y = a.y + 0.6 + air / 2;
  const pos = {};
  p.text(new Area(x, y, w, 0.4), m.subject, { size: 17, bold: true, valign: 'middle' }); pos.subject = y + 0.2; y += 0.5 + air / 2;
  p.text(new Area(x, y, w, 0.3), [{ t: m.name + '  ', bold: true, size: 13 }, { t: m.addr, size: 13, color: 'sub' }], { valign: 'middle' }); pos.addr = y + 0.15; y += 0.42 + air / 2;
  p.hline(x, y, w); y += 0.18;
  p.text(new Area(x, y, w, 1.45), m.body, { size: 14, after: 6, lh: 1.1 }); pos.body = y + 0.95; y += 1.5 + air / 2;
  p.rect(new Area(x, y, 2.6, 0.5), 'accent', { name: '메일 단추' });
  p.text(new Area(x, y, 2.6, 0.5), m.button, { size: 14, bold: true, align: 'center', valign: 'middle' }); pos.button = y + 0.25;
  p.text(new Area(x, y + 0.6, w, 0.3), m.link, { size: 12, color: 'sub' }); pos.link = y + 0.75;
  (marks || []).forEach((k, i) => { const cy = pos[k]; p.rect(new Area(a.x + a.w - 0.21, cy - 0.21, 0.42, 0.42), 'deep', { shape: 'ellipse', name: `표시 ${i + 1}` }); p.text(new Area(a.x + a.w - 0.21, cy - 0.21, 0.42, 0.42), String(i + 1), { size: 16, bold: true, color: 'pop', align: 'center', valign: 'middle' }); });
}
const real = { subject: '12월 급여명세서가 등록되었습니다', name: '인사팀', addr: 'hr@nuri-corp.example', body: '안녕하세요, 인사팀입니다.\n12월 급여명세서를 사내 포털에 올렸습니다.\n포털에 접속해 확인하시기 바랍니다.', button: '사내 포털 열기', link: 'https://portal.nuri-corp.example' };
const fake = { subject: '[긴급] 급여 계좌 확인 필요, 오늘 18시 마감', name: '인사팀', addr: 'hr@nuri-c0rp-pay.example', body: '계좌 정보가 확인되지 않아 급여가 보류되었습니다.\n오늘 18시까지 확인하지 않으면 다음 달에 지급됩니다.\n아래에서 비밀번호를 입력해 주세요.', button: '지금 확인하기', link: 'http://nuri-pay.login-check.example' };

d.cover({ tag: '전 직원 정보보호 교육', title: '5초만 멈추면\n막을 수 있습니다', subtitle: '피싱 메일을 알아보고, 신고하고, 대처하는 법', notes: '15분 교육입니다. 휴대전화는 넣어 두고, 다음 장의 문제부터 함께 풀어 보겠습니다.' });

let p = d.slide({ title: '둘 중 하나는 가짜입니다. 어느 쪽일까요?', notes: '30초 동안 손을 들어 답하게 합니다. 정답은 다음 장에 있습니다. 작년 모의훈련에서 실제로 쓴 메일입니다.' });
let [l, r] = p.body.cols([1, 1], 0.5);
const box = (a, k) => { p.text(new Area(a.x, a.y, 0.7, 0.55), k, { size: 30, bold: true, valign: 'middle' }); return new Area(a.x, a.y + 0.65, a.w, a.h - 0.65); };
mail(p, box(l, 'A'), real); mail(p, box(r, 'B'), fake);

p = d.slide({ title: '정답은 B입니다. 네 곳만 보면 알 수 있습니다', notes: '번호 순서대로 짚어 줍니다. 네 가지를 모두 외울 필요는 없고, 하나라도 걸리면 멈추면 됩니다.' });
[l, r] = p.body.cols([6, 5], 0.75);
mail(p, l, fake, ['subject', 'addr', 'body', 'link']);
const clue = [['재촉합니다', '"긴급", "오늘 마감"으로 생각할 시간을 빼앗습니다.'], ['주소가 다릅니다', 'nuri-corp의 알파벳 o가 숫자 0입니다. 이름은 누구나 꾸밀 수 있습니다.'], ['비밀번호를 묻습니다', '회사는 메일로 비밀번호를 묻지 않습니다.'], ['링크가 낯섭니다', '단추에 마우스를 올리면 실제 주소가 보입니다.']];
clue.forEach(([t, x], i) => { const h = r.h / 4, y = r.y + i * h; p.hline(r.x, y, r.w, i ? 'line' : 'ink', i ? 0.75 : 1.25); p.text(new Area(r.x, y, 0.7, h), String(i + 1), { size: 34, bold: true, valign: 'middle' }); p.text(new Area(r.x + 0.8, y, r.w - 0.8, h), [{ t, bold: true, size: 18, br: true }, { t: x, size: 14, color: 'sub' }], { valign: 'middle', after: 3 }); });

p = d.slide({ title: '지난 모의훈련에서 일곱 명 중 한 명이 눌렀습니다', dark: true, source: '출처: 정보보호팀 모의훈련, 2026년 9월, 전 직원 1,480명', notes: '누른 분을 탓하려는 숫자가 아닙니다. 신고가 22%뿐이라는 점이 더 중요합니다. 한 명이 신고하면 나머지 모두를 지킬 수 있습니다.' });
p.stat(p.body, { value: '14.2', unit: '%', claim: '1,480명 가운데 210명이 가짜 링크를 눌렀습니다', detail: '2025년 훈련의 19.6%보다 줄었지만, 공격자에게는 한 명이면 충분합니다.', facts: [{ v: '96명', t: '비밀번호까지 입력한 사람' }, { v: '22%', t: '정보보호팀에 신고한 비율 (326명)' }, { v: '3분 40초', t: '첫 클릭까지 걸린 시간' }] });

p = d.slide({ title: '퇴근 직전, 마음이 급할 때 가장 많이 누릅니다', source: '출처: 정보보호팀 모의훈련, 2026년 9월. 시간대마다 같은 수의 메일을 발송', notes: '17시대 클릭률은 9시대의 세 배입니다. 이때 온 급한 메일은 내일 아침에 다시 봐도 늦지 않습니다.' });
[l, r] = p.body.cols([9, 4], 0.6);
p.chart(l, { type: 'column', title: '메일을 받은 시간대별 클릭률', unit: '%', fmt: '0.0', cats: ['9시', '10시', '11시', '13시', '14시', '15시', '16시', '17시'], series: [{ name: '클릭률', values: [8.1, 8.8, 10.3, 14.6, 12.9, 13.4, 20.8, 24.7] }], highlight: [6, 7], callout: { at: 7, text: '9시의 3배' } });
p.insight(r, { size: 18, points: [{ t: '점심 직후', d: '밀린 메일을 빠르게 넘기다 누릅니다.' }, { t: '오후 4시 이후', d: '마감 업무와 겹쳐 확인을 건너뜁니다.' }, { t: '휴대전화로 볼 때', d: '보낸 사람 주소가 가려져 두 배 더 누릅니다.' }] });

p = d.slide({ title: '세 단어만 기억하세요', notes: '다 같이 소리 내어 읽습니다. 멈춘다, 확인한다, 신고한다.' });
[['멈춘다', '급하다는 말이 보이면\n손을 떼고 다섯을 셉니다.', 'deep', 'pop', 'paper'], ['확인한다', '보낸 주소와 링크 주소를 봅니다. 모르겠으면 전화로 묻습니다.', 'pop', 'ink', 'ink'], ['신고한다', '메일 위쪽의 "피싱 신고" 단추를 누릅니다. 틀려도 괜찮습니다.', 'tint', 'ink', 'ink']].forEach(([t, x, fill, c1, c2], i) => {
  const a = p.body.cols([1, 1, 1], 0.2)[i]; p.rect(a, fill); const q = a.inset(0.4, 0.4);
  p.text(new Area(q.x, q.y, q.w, 1.6), String(i + 1), { size: 88, bold: true, color: c1, lh: 0.9 });
  p.text(new Area(q.x, q.y + 2.05, q.w, 0.8), t, { size: 34, bold: true, color: c2 });
  p.text(new Area(q.x, q.y + 2.85, q.w, 1.2), x, { size: 16, color: c2, lh: 1.15 });
});

p = d.slide({ title: '이미 눌렀다면, 30분 안에 네 가지를 하세요', source: '정보보호팀 24시간 신고 전화: 내선 1190', notes: '숨기지 않는 것이 가장 중요합니다. 스스로 신고한 사람에게는 인사상 불이익이 없습니다.' });
p.process(p.body, [
  { t: '연결 끊기', d: '랜선을 뽑거나 무선 인터넷을 끕니다.\n전원은 끄지 않습니다. 기록이 사라집니다.', meta: '바로' },
  { t: '전화하기', d: '내선 1190으로 전화합니다.\n받은 시각과 누른 링크를 말합니다.', meta: '5분 안에', focus: true },
  { t: '비밀번호 바꾸기', d: '다른 기기에서 회사 계정부터 바꿉니다.\n같은 비밀번호를 쓴 곳도 모두 바꿉니다.', meta: '10분 안에' },
  { t: '점검 받기', d: '정보보호팀이 원격으로 검사합니다.\n끝날 때까지 PC를 쓰지 않습니다.', meta: '30분 안에' },
], { metaLabel: '언제까지' });

p = d.slide({ title: '습관 네 개를 바꾸면 대부분 막을 수 있습니다', notes: '오늘 자리로 돌아가면 두 번째 줄부터 해 보세요. 비밀번호 관리 도구는 사내 포털에서 신청합니다.' });
p.beforeAfter(p.body, { before: '위험한 습관', after: '안전한 습관', rows: [
  { k: '링크', from: '메일 단추를 바로 누른다', to: '즐겨찾기로 직접 들어간다' }, { k: '비밀번호', from: '여러 곳에 같은 것을 쓴다', to: '관리 도구로 다르게 만든다' },
  { k: '송금 요청', from: '메일만 보고 처리한다', to: { t: '아는 번호로 전화해 확인한다', d: '메일에 적힌 번호는 쓰지 않습니다' } }, { k: '이상한 메일', from: '지우고 넘어간다', to: '신고 단추를 누른다' }] });

p = d.slide({ title: '이번 주 안에 할 일', picture: { w: 4.4, side: 'left', value: '12. 18.', label: '금요일까지\n점검표를 제출합니다' }, source: '확인: 사내 포털 > 정보보호 > 내 점검표', notes: '금요일까지 점검표를 내면 부서별 참여율을 다음 주 월요일에 공유합니다.' });
p.summary(p.body, [{ k: '월요일', t: '메일 화면에서 "피싱 신고" 단추 찾기', d: '없으면 내선 1190으로 설치를 요청합니다' }, { k: '화요일', t: '회사 계정에 2단계 인증 켜기', d: '휴대전화 인증 앱을 씁니다. 3분 걸립니다', focus: true }, { k: '수요일', t: '같은 비밀번호를 쓰는 곳 바꾸기', d: '메일, 금융, 쇼핑 순서로 바꿉니다' }, { k: '금요일', t: '점검표 제출', d: '사내 포털에서 네 문항에 답합니다' }]);

d.cover({ tag: '피싱 신고, 24시간', title: '의심되면\n내선 1190', subtitle: '틀린 신고는 없습니다. 늦은 신고만 있습니다.', seed: 9, notes: '질문을 받습니다. 모의훈련은 분기마다 예고 없이 진행합니다.' });

d.save('training_visual.pptx', { preview: 'training_visual.preview.pptx' }); // preview: 확인·PDF용, 전달은 앞의 파일만
