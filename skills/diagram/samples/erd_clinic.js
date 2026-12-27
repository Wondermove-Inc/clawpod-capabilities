// 15개 표 ERD, 한국어 컬럼. node erd_clinic.js out/이름
const { draw } = require('../kit');
module.exports = {
  kind: 'erd',
  title: '병원 예약 시스템 ERD',
  subtitle: '예약에서 접수, 진료, 처방과 검사, 수납까지 15개 표',
  tables: `
기준 정보
  진료과
    *진료과ID int
    진료과명 varchar(40)
    위치 varchar(60)
    대표전화 varchar(20)
  의사
    *의사ID int
    진료과ID int > 진료과
    의사명 varchar(40)
    면허번호 varchar(20)
    연락처 varchar(20)
  진료실
    *진료실ID int
    진료과ID int > 진료과
    호실 varchar(10)
    층 int
  진료일정
    *일정ID bigint
    의사ID int > 의사
    진료실ID int > 진료실
    진료일 date
    시작시각 time
    종료시각 time
    예약정원 int
  약품
    *약품ID int
    약품명 varchar(100)
    성분명 varchar(100)
    단위 varchar(10)
    단가 int
환자와 예약
  환자
    *환자ID bigint
    환자명 varchar(40)
    생년월일 date
    성별 char(1)
    연락처 varchar(20)
    주소 varchar(200)
  보험
    *보험ID bigint
    환자ID bigint > 환자
    보험종류 varchar(20)
    보험사 varchar(40)
    증권번호 varchar(30)
    유효시작일 date
    유효종료일 date
  예약
    *예약ID bigint
    환자ID bigint > 환자
    일정ID bigint > 진료일정
    예약일시 datetime
    상태 varchar(10)
    방문사유 varchar(200)
  접수
    *접수ID bigint
    환자ID bigint > 환자
    예약ID bigint > 예약 {1:1}
    접수일시 datetime
    대기번호 int
    상태 varchar(10)
진료
  진료기록
    *진료기록ID bigint
    접수ID bigint > 접수 {1:1}
    의사ID int > 의사
    진단코드 varchar(10)
    소견 text
    진료일시 datetime
  처방
    *처방ID bigint
    진료기록ID bigint > 진료기록
    처방일시 datetime
    메모 varchar(200)
  처방약
    *처방약ID bigint
    처방ID bigint > 처방
    약품ID int > 약품
    1회투여량 decimal(6,2)
    1일횟수 int
    투약일수 int
  검사
    *검사ID bigint
    진료기록ID bigint > 진료기록
    검사종류 varchar(40)
    의뢰일시 datetime
    상태 varchar(10)
  검사결과
    *결과ID bigint
    검사ID bigint > 검사
    항목명 varchar(60)
    결과값 varchar(40)
    참고범위 varchar(40)
    판정일시 datetime
수납
  수납
    *수납ID bigint
    접수ID bigint > 접수 {1:1}
    보험ID bigint > 보험
    총진료비 int
    본인부담금 int
    결제수단 varchar(10)
    수납일시 datetime`,
};
if (require.main === module) draw(process.argv[2] || 'erd_clinic', module.exports);
