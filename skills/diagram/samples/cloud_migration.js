// 현재에서 목표로: 클라우드 전환. node cloud_migration.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'infra',
  title: '기간계 클라우드 전환 (현재와 목표)',
  subtitle: '서버 여섯 대를 관리형 서비스로 옮기고 원장은 마지막에 바꾼다',
  icons: 'aws',
  mainLabel: '옮기는 길',
  parts: `
현재 = 현재 전산실 {type:site}
  웹 = 웹 서버 | 물리 2대 {icon:server-2}
  업무 = 업무 서버 | 물리 2대 {icon:server}
  파일 = 파일 서버 | NAS 8TB {icon:folder}
  원장 = Oracle DB | 11g, 1.2TB {icon:database}
전환 도구
  이미지 = Application Migration Service | 1차 {icon:aws:Application Migration Service}
  복사 = DataSync | 2차 {icon:aws:DataSync}
  이관 = Database Migration Service | 3차 {icon:aws:DMS}
목표 = 목표 AWS 서울 리전 {type:region}
  EC2 = EC2 Auto Scaling | 웹, 업무
  S3 | 수명 주기 보관
  Aurora = *Aurora PostgreSQL | 다중 AZ`,
  areas: `
  웹    이미지  EC2
  업무  이미지  EC2
  파일  복사    S3
  원장  이관    Aurora`,
  links: `
웹, 업무 => 이미지 => EC2
파일 => 복사 => S3
원장 => 이관 => Aurora`,
};
if (require.main === module) draw(process.argv[2] || 'cloud_migration', module.exports);
