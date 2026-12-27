// 브랜치 운영. node git_branches.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'git',
  title: '브랜치 운영 규칙',
  subtitle: '개발은 develop에서 갈라 나와 합치고, 급한 수정은 main에서 바로 나온다',
  branches: `
main | 운영
hotfix | 급한 수정
release | 배포 준비
develop | 다음 버전
feature | 기능 개발`,
  steps: `
main: v1.0 {tag}
develop < main
develop: 새 버전 시작
feature < develop
feature: 결제 화면
feature: 시험 추가
hotfix < main
hotfix: 결제 오류 수정
main << hotfix: v1.0.1 {tag}
develop << hotfix: 수정 반영
develop << feature: 결제 합침
release < develop
release: 통합 시험
main << release: v1.1 {tag}
develop << release: 정리`,
};
if (require.main === module) draw(process.argv[2] || 'git_branches', module.exports);
