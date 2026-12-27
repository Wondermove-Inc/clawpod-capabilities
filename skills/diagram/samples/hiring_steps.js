// 네 단계로 묶은 25개 할 일. node hiring_steps.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'process', title: '채용 요청에서 첫 출근까지 25가지 일', subtitle: '평균 47일. 가장 오래 걸리는 곳은 면접 일정 조율입니다',
  phases: `
모집 | 2주
  채용 요청
  직무 기술서 작성
  예산 확인
  공고 문안 작성
  공고 게시
  지원서 접수
전형 | 3주
  서류 심사
  서류 결과 안내
  과제 발송
  과제 평가
  *1차 면접 일정 조율
  1차 면접
  면접 결과 정리
결정 | 1주
  2차 면접 일정 조율
  2차 면접
  평판 조회
  최종 후보 결정
  처우 협의
  합격 통보
입사 | 1주
  입사 서류 요청
  건강 검진
  계약서 작성
  장비 준비
  입사일 안내
  온보딩 시작`,
};
if (require.main === module) draw(process.argv[2] || 'hiring_steps', module.exports);
