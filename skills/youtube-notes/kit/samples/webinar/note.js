// 외국어 세미나를 한국어로 정리한 견본: 화면의 표를 우리말 표로 다시 그리고, 문답·할 일·원어 용어를 붙인다.   node note.js [out 폴더]
const path = require('path'), out = path.resolve(process.argv[2] || 'out');
const v = require('../../video.js')({ video: path.join(__dirname, 'yt/5sjO327UrhE'), theme: 'cobalt', brief: true, title: '위험도 기준 패치: CISA 웨비나 정리', org: '세움정공 정보보안팀',
  sources: { cisa: { org: '미국 CISA', title: 'CISA Releases Binding Operational Directive 26-04 on Prioritizing Security Updates Based on Risk', date: '2026-06-10', url: 'https://content.govdelivery.com/accounts/USDHSCISA/bulletins/41b445a', seen: '2026-12-24' } } });

// 화면의 표(13:40)를 옮긴 값. 행: 인터넷 노출, 실제 공격 확인(KEV)   열: 자동 공격 가능·불가 × 전체 장악·일부 장악
const now = (text) => ({ text, fill: v.T.accent, color: 'FFFFFF', bold: true, align: 'c' }), soon = (text) => ({ text, fill: v.T.pale, bold: true, align: 'c' }), later = (text) => ({ text, align: 'c' });
const [d3f, d3, d14, d60, up] = [now('3일 + 흔적 확인'), now('3일'), soon('14일'), later('60일'), later('업그레이드 때')];

v.save(path.join(out, '웨비나정리_위험도_기준_패치'), [
  v.brief({ kind: '해외 웨비나 한국어 정리', question: '미국 정부의 새 패치 기준에서 우리가 가져올 것', answer: '모두 고치려 하지 말고\n인터넷에 열린 것부터 사흘 안에', date: '2026-12-24' }),
  v.card({ image: { at: '0:20' }, note: '진행 크리스틴 세라노 글래스너(CISA 대외협력) · 제이 개즐레이(CISA 취약점 관리) · 크리스 데이(보안업체 Tenable 공공부문 CTO)' }),
  v.points([
    { title: '무엇을 먼저 고칠지 네 가지만 묻는다', text: '인터넷에 열려 있는가, 이미 공격에 쓰였는가, 자동으로 뚫리는가, 뚫리면 다 넘어가는가.', at: '9:16' },
    { title: '급하지 않은 것은 미뤄도 된다고 문서로 못 박았다', text: '그 시간을 계정 관리, 감시, 백업 복구 연습에 쓰라는 뜻이다.', at: ['5:15', '20:58'] },
    { title: '고친 뒤에 “이미 들어왔는가”를 확인한다', text: '열려 있던 장비를 패치만 하고 기록을 보지 않아 생긴 사고가 여러 건이었다.', at: ['10:48', '31:36'] },
  ]),
  v.table({ title: '취약점마다 달력으로 며칠 안에 고쳐야 하나', head: ['', '자동 공격 가능\n전체 장악', '자동 공격 가능\n일부 장악', '자동 공격 불가\n전체 장악', '자동 공격 불가\n일부 장악'], widths: [28, 18, 18, 18, 18], align: 'lcccc', rows: [
    [{ text: '인터넷 노출 · 공격 확인', bold: true }, d3f, d3, d3f, d14],
    [{ text: '인터넷 노출 · 공격 없음', bold: true }, d3, d14, d14, d60],
    [{ text: '내부망 · 공격 확인', bold: true }, d3f, d14, d14, d14],
    [{ text: '내부망 · 공격 없음', bold: true }, d60, d60, up, up],
  ], source: '화면의 16줄 표를 다시 배열함 [13:40]. 공격 확인은 CISA의 KEV 목록에 올랐다는 뜻' }),

  v.h1('왜 바꿨나: “우리가 한 실수를 바로잡는다”'),
  v.p('개즐레이는 이전 지침이 기관에 비효율적인 일을 시켰다고 인정한다 [4:40]. “심각·높음”이라는 등급에는 정해진 뜻이 없었고 [12:37], 모든 패치를 쫓다 그 자신이 장관의 통신을 끊어 놓은 적도 있다 [8:26]. 이번 지침은 2026년 6월에 나왔고 미국 연방 민간기관에만 의무다. 기업에는 권고다[@cisa]. [4:21]'),
  v.quote({ at: '9:44', text: 'the most dangerous vulnerability on your network is the one that’s already been exploited on your neighbors, right?', ko: '우리 망에서 가장 위험한 취약점은 이웃에서 이미 뚫린 그 취약점이다.', by: '제이 개즐레이, CISA' }),

  v.h1('패치로 끝내지 않는다'),
  v.p('새로 생긴 말이 **흔적 확인**(forensic triage)이다. 시스템을 통째로 뜯어보는 정밀 조사가 아니다. 노출돼 있던 장비의 기록을 보고 이상이 없는지 가려내는 정도다 [11:38]. 실제 사고에서 나온 것은 정교한 악성코드가 아니라 파일 몇 개만 지우면 되는 웹셸이었다 [32:06].'),
  v.p('사흘도 넉넉한 기준이 아니다. 개즐레이는 자기 망이라면 로그인 없이 뚫리는 취약점은 **매일 밤** 고치겠다고 했다 [13:32].'),

  v.h1('작은 조직은 목록과 노출부터'),
  v.list(['**노출을 줄인다.** 네 조건 가운데 조직이 직접 바꿀 수 있는 것은 이것뿐이다. 인터넷에서 떼어 내면 기한도 함께 늘어난다 [14:21].', '**목록을 만든다.** 무엇이 어디에 있고 밖에서 보이는지 모르면 나머지를 판단할 수 없다 [35:31].', '**복구를 연습한다.** 지방정부에 가장 흔한 공격은 랜섬웨어다. 낮은 등급의 패치에 쓸 시간을 백업 복구에 쓴다 [25:42].']),

  v.h1('질문과 답'),
  v.qa([
    { at: '28:54', q: '“인터넷에 노출됐다”의 기준은', by: '개즐레이', a: '우리 집 컴퓨터에서 닿으면 노출이다. 방화벽 설정이 아니라 공격자 눈으로 본다 [29:09].' },
    { at: '29:47', q: 'AI가 사소한 취약점을 이어 붙여 공격한다는 걱정은', by: '개즐레이', a: 'CISA의 모의 침투팀이 최신 AI로 해 봤고 실제로 된다 [30:04]. 그래서 첫 관문인 “로그인 없이 뚫리는 것”을 가장 급하게 둔다.' },
    { at: '32:34', q: '취약점이 아니라 정상 계정을 훔쳐 쓰는 공격은', by: '개즐레이', a: '패치로 막을 수 없다. 덜 중요한 패치를 미루고 남긴 시간을 바로 여기에 쓰라는 것이 지침의 취지다 [33:05].' },
  ]),

  v.h1('그대로 믿기 전에'),
  v.list(['**숫자는 업체 자료다.** 취약점의 12% 정도만 패치된다 [6:46], 노출을 없애면 16만 4천여 건 가운데 91%가 가장 낮은 등급이 된다 [28:12]. 둘 다 Tenable이 자기 고객과 분석에서 낸 값이고, 이 회사는 취약점 관리 제품을 판다.', '**효과는 아직 모른다.** 시행 두 달째라 CISA도 내놓을 자료가 없다고 했다 [26:19].', '**화면이 말보다 자세하다.** 기한은 발언이 아니라 화면의 표에서 옮겼다. 발언자도 표를 보지 않고 말하고 있다고 했다 [12:50].']),
  v.steps([
    { what: '인터넷에 열린 장비 목록을 만들고, 닫아도 되는 것을 닫는다', who: '인프라 담당', when: '1월 첫째 주', at: '15:15' },
    { what: '위 표의 3일·14일 칸만 먼저 사내 기준으로 옮긴다', who: '정보보안팀', when: '1월 말', at: '13:40' },
    { what: '패치 절차에 “노출된 동안의 기록 확인”을 한 줄 넣는다', who: '정보보안팀', when: '1월 말', at: '11:38' },
    { what: '백업에서 업무 시스템 하나를 실제로 되살려 본다', who: '인프라 담당', when: '1분기', at: '25:42' },
  ], { title: '우리 회사에 옮기면(제안)' }),
  v.terms([
    { term: 'BOD', text: 'Binding Operational Directive. CISA가 미국 연방 민간기관에 내리는 의무 지침', at: '4:05' },
    { term: 'KEV', text: 'Known Exploited Vulnerabilities. 실제 공격에 쓰인 것이 확인된 취약점 목록', at: '7:22' },
    { term: '흔적 확인', text: 'forensic triage. 노출된 장비에 침입 흔적이 있는지 빠르게 가려내는 일', at: '11:12' },
    { term: 'CyHy', text: 'Cyber Hygiene Services. CISA가 외부에서 스캔해 주마다 보내 주는 무료 보고서', at: '16:46' },
  ]),
  v.about({ notes: '자동 자막은 CISA를 SIZA로, Tenable을 Teneal로, BOD를 baud로 적었습니다. 이름과 직함은 화면의 소개 자막을 따랐습니다.', credit: '화면 그림: 미국 CISA(미국 정부 저작물).' }),
]);
