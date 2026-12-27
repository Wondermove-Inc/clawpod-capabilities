// 회원가입과 이메일 인증: 답, 만료, 다시 보내기, 기다리는 시간까지. node sequence_signup.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sequence',
  title: '회원가입과 이메일 인증 순서',
  subtitle: '인증 링크는 24시간 유효하고, 지나면 이용자가 새 메일을 청한다',
  actors: `
이용자 = 이용자 | 브라우저 {icon:browser}
웹 = 웹 서버 {icon:server}
DB = 회원 DB {icon:database}
메일 = 메일 서버 {icon:mail-forward}
메일함 = 이용자 메일함 {icon:inbox}`,
  steps: `
이용자 => 웹: 가입 정보 입력
웹 => DB: 이메일 중복 확인
DB ..> 웹: 조회 결과
alt 이미 가입된 이메일
웹 ..> 이용자: 중복 안내, 로그인 화면으로
else 새 이메일
웹 => DB: 임시 회원과 토큰 저장
웹 => 메일: 인증 메일 보내기
메일 > 메일함: 인증 메일, 24시간 유효
웹 ..> 이용자: "메일함을 확인하세요"
end
wait 24시간 안에 링크를 누를 때까지
이용자 => 웹: 메일의 인증 링크 클릭
웹 => DB: 토큰과 만료 시각 확인
DB ..> 웹: 토큰 상태
alt 토큰이 만료되면
웹 ..> 이용자: 만료 안내, 다시 받기 단추
이용자 => 웹: 인증 메일 다시 받기
웹 => DB: 옛 토큰 폐기, 새 토큰 저장
웹 => 메일: 인증 메일 다시 보내기
메일 > 메일함: 새 인증 메일
웹 ..> 이용자: 다시 보냈다는 안내
else 토큰이 유효하면
웹 => DB: 계정 활성화, 토큰 폐기
웹 => 메일: 환영 메일 보내기
메일 > 메일함: 환영 메일
웹 ..> 이용자: 가입 완료 화면
end`,
};
if (require.main === module) draw(process.argv[2] || 'sequence_signup', module.exports);
