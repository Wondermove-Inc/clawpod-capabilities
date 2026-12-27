// 사내 로그인: 이미 로그인했으면 건너뛰는 부분을 opt로. node sequence_login.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'sequence',
  title: '사내 로그인(SSO) 순서',
  subtitle: '이미 로그인했으면 가운데를 건너뛰고 바로 토큰을 받는다',
  actors: `
U = 사용자 브라우저 {icon:browser}
G = 그룹웨어 {icon:briefcase}
A = 인증 서버 {icon:shield-lock}
AD = 사내 AD {icon:users-group}
O = OTP 서버 {icon:device-mobile}`,
  steps: `
U => G: 그룹웨어 접속
G ..> U: 인증 서버로 이동
U => A: 로그인 상태 확인
opt 로그인하지 않았을 때만
loop 비밀번호가 맞을 때까지, 최대 5회
A ..> U: 로그인 화면
U => A: 아이디, 비밀번호
A => AD: 계정 확인
AD ..> A: 확인 결과
end
opt 5회 틀리면
A > AD: 계정 잠금
A ..> U: 잠금 안내, 종료
end
A ..> U: OTP 입력 요청
U => A: OTP 번호
A => O: OTP 확인
O ..> A: 확인 결과
end
A ..> U: 토큰 발급, 그룹웨어로 이동
U => G: 토큰 전달
G => A: 토큰 검증
A ..> G: 유효함, 사용자 정보
G ..> U: 접속 완료`,
};
if (require.main === module) draw(process.argv[2] || 'sequence_login', module.exports);
