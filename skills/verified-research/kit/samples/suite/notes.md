# 직원 80명 회사의 메일·문서·메신저를 하나로 합치려면 Microsoft 365, Google Workspace, 네이버웍스 중 무엇을 골라야 하나?
- 결정: 80명 제조업체(가상)의 경영지원 이사가 2027년부터 3년 동안 쓸 구독 한 가지와 등급을 정한다
- 독자: 경영지원 이사, 전산 담당자 (IT 전문 용어는 풀어 써야 함)
- 기준일: 2026-12-24

## 하위 질문
- [x] 1인당 월 요금(연간 약정) → 네이버웍스 Standard 7,000원·Standard Plus 11,000원, M365 Business Basic 9,500원·Standard 18,900원·Premium 29,700원(원화는 파트너 3곳이 적은 정가), Google Starter $7·Standard $14·Plus $22. 모두 세금 별도 [@nwprice] [@msusd] [@mskrw1] [@mskrw2] [@mskrw3] [@gwprice]
- [x] 월간 약정이면 → 네이버웍스 8,500원·13,000원, M365 11,400원·22,680원·35,600원(파트너 표시 정가), Google $8.40·$16.80·$26.40 [@nwprice] [@mskrw3]
- [x] 2026년에 값이 바뀌었나 → M365는 2026-07-01에 Basic $6→$7, Standard $12.50→$14로 올랐고 Premium $22는 그대로. 네이버웍스 AI 스튜디오는 2026년 12월에 1인당 9,000원에서 회사당 정액으로 바뀜 [@msusd]
- [x] 저장 공간 → 네이버웍스 Standard 메일 100GB+공용 100GB/인, Standard Plus 메일 3TB+공용 1TB/인. M365 메일 100GB(50+50)+OneDrive 1TB/인+SharePoint 회사 1TB+10GB/인. Google은 메일·파일 합산 30GB/2TB/5TB/인 [@nwprice] [@msplan] [@gwprice]
- [x] 인원 상한 → M365 Business와 Google Business는 300명, 네이버웍스 유료 플랜은 제한 없음. 80명이면 세 곳 모두 문제없음 [@msplan] [@gwprice] [@nwprice]
- [x] 화상회의 → M365 300명(녹화 포함), Google 100/150/500명(녹화는 Standard부터), 네이버웍스 200명. 네이버웍스는 화면 녹화 기능을 공식 표에서 못 찾았고, 녹음·요약은 별도 상품 클로바노트 [@msplan] [@gwprice] [@nwprice]
- [x] 오피스 프로그램 → PC 설치형은 M365 Standard·Premium에만 포함. Google은 웹 편집기. 네이버웍스 Standard는 보기만 되고 공동 편집은 1인 월 2,500원 옵션 또는 Standard Plus [@msplan] [@nwprice]
- [x] 한글(HWP) 보기 → 네이버웍스만 HWP·HWPX를 지원 목록에 적음. Google Drive와 OneDrive의 미리보기 목록에는 HWP가 없음(안 된다고 적힌 것은 아님) [@nwhwp] [@gwhwp] [@mshwp]
- [x] 관리·보안 → 아래 등급별 표. 핵심: 파일 유출 방지(DLP)는 M365는 Premium부터, Google은 Enterprise부터. 감사 기록 기본 보관은 세 곳 모두 약 6개월(180일) [@msplan] [@gwdlp] [@nwprice]
- [x] 데이터 위치 → M365: 한국에 테넌트를 만들면 메일함 내용은 한국 안에 저장한다고 적음. Google: 고를 수 있는 곳이 미국·유럽뿐. 네이버웍스: 드라이브는 춘천·세종이라고 명시, 메일·메시지는 "네이버의 자체 데이터 센터"까지만 적힘 [@msloc] [@gwregion] [@nwdata]
- [x] 인증 → 네이버웍스: ISO 27001 범위에 이름이 있고, ISMS-P는 '네이버클라우드 서비스'로 2027-10-15까지, CSAP도 표시. Microsoft K-ISMS 인증 문서는 Azure 데이터센터 기준. Google은 서울 데이터센터를 포함한 Google Cloud K-ISMS
- [x] 가동률 약속(SLA) → 네이버웍스 99.9%, Google 99.9%. M365 99.9%는 2차 자료로만 확인. M365 실측은 2026년 1분기 99.526%로 99.9%에 못 미침 [@nwsla] [@gwsla] [@msup] [@msout]
- [x] AI → Google은 Standard부터 문서·회의 앱까지 Gemini 포함, M365는 Copilot Chat만 포함하고 앱 안 Copilot은 별도($21/인, 파트너 표시 정가 28,400원), 네이버웍스는 회사당 월 98,000~998,000원(연간) [@gwprice] [@msplan] [@mskrw3]
- [x] 한국어 지원 → 네이버웍스 유료 플랜은 웹·채팅·유선. Google은 지원 언어를 고르는 채팅·이메일. M365는 전화 지원이 있으나 한국어 시간대는 확인 못 함 [@nwprice]
- [x] 옮겨 오기 → 세 곳 모두 IMAP으로 메일 이전 가능. Google은 Exchange Online도 직접 가져옴
- [x] 떠날 때 → 해지 후 데이터 유예: M365 90일(관리자만 접근, 관리자가 구독을 직접 삭제하면 유예 없음), 네이버웍스 7일, Google은 취소하면 삭제·복원 불가. Google은 전체 내보내기 도구가 모든 등급에 있음 [@msend] [@nwterms] [@gwcancel]
- [x] 독립 통계 → 10인 이상 기업의 클라우드 이용률 77.7%(2024-12-31 기준), 50~249명 제조업은 93.0%. 이용 기업 중 이메일 82.9%, 오피스 소프트웨어 48.3% [@nia]
- [ ] Microsoft 한국 공식 페이지에 적힌 원화 정가와 부가세 문구 (자동 접속 차단, 아래 못 찾은 것)
- [ ] KISA 사이트에서 직접 본 CSAP·ISMS-P 인증서 목록 (접속 안 됨)

## 출처
### nwprice
- 기관: 네이버클라우드
- 제목: 네이버웍스 코어 이용요금
- 날짜: 표시 없음(열람일 기준 현재 요금)
- 링크: https://naver.worksmobile.com/pricing/
- 열람: 2026-12-24
- 등급: 1차
- 위치: 플랜 카드, 상품 상세 비교 표, 옵션상품, FAQ
> 요금은 1인 기준이며 구성원 추가 시 즉시 과금됩니다. (세금 별도)
> Standard는 구성원 1명 당 100GB, Standard Plus는 3TB 용량으로 메일 이용이 가능합니다.
> 180일/다운로드 가능
> 사내 구성원의 메시지 데이터를 최장 10년 보관합니다.
> 단, 계약기간 중 서비스를 해지할 경우 위약금이 발생합니다.

### msusd
- 기관: Microsoft
- 제목: Microsoft 365 pricing and packaging updates (effective July 2026)
- 날짜: 2026-02-16
- 링크: https://www.microsoft.com/en-us/licensing/news/2026-m365-packaging-pricing-updates
- 열람: 2026-12-24
- 등급: 1차
- 위치: Business suites with Microsoft Teams 표 (Basic $6.00→$7.00, Standard $12.50→$14.00, Premium $22.00)
- 확인: 일반 브라우저 형식의 curl로 한 번 200을 받아 원문을 저장했고(raw/suite/ms_lic.html), 그 뒤 'Mozilla/5.0'만 쓴 요청은 403. 자동 재확인이 실패할 수 있음
> Current subscribers keep existing rates until their next renewal.
> This pricelist pricing is subject to change and may vary by country and currency.
> +50GB email, URL time-of-click protection, Copilot Chat enhancements

### mskrw1
- 기관: 글로벌소프트(Microsoft 판매사)
- 제목: Microsoft 365 비즈니스 요금제 가격 비교: Basic vs Standard vs Premium
- 날짜: 2026-10-12
- 링크: https://www.globalsoft.co.kr/board/board.php?bbsid=guide&idx=15
- 열람: 2026-12-24
- 등급: 2차
- 위치: 한눈에 보는 3가지 요금제 (₩9,500 / ₩18,900 / ₩29,700)
> 사용자 1명당 월 요금 · 연간 약정 · VAT 별도 · Microsoft 공식 정가

### mskrw2
- 기관: 코레이즈(Microsoft 파트너)
- 제목: Microsoft 365 라이선스 비교 2026
- 날짜: 2026-10-02
- 링크: https://coraise.kr/microsoft-365-license-guide/
- 열람: 2026-12-24
- 등급: 2차
- 위치: Microsoft 365 라이선스 가격표 (Apps for business ₩13,200 포함)
> Microsoft 365 라이선스 가격표 (2026년 10월 기준)

### mskrw3
- 기관: 다이렉트클라우드(판매사)
- 제목: Microsoft 365 비즈니스 요금제·기능
- 날짜: 표시 없음
- 링크: https://directcloud.co.kr/M365/Business
- 열람: 2026-12-24
- 등급: 2차
- 위치: 서비스 가격 (연납 정가 9,500 / 18,900 / 29,700원, 월납 정가 11,400 / 22,680 / 35,600원, Copilot Business 28,400원). 할인가 7,700 / 15,600 / 24,800원은 신규 첫해 특가
> 사용자당 월간 가격(1개월), VAT 별도
> 계약 기간은 1년이며, 1년 후 연장 시 일반 할인가 적용 / 신규고객 연납 신청 시, 프로모션 특가 적용

### msplan
- 기관: Microsoft
- 제목: Microsoft 365 User Subscription Suites for Small and Medium-sized Businesses (비교표 PDF)
- 날짜: 2026-12-01
- 링크: https://cdn-dynmedia-1.microsoft.com/is/content/microsoftcorp/microsoft/bade/documents/products-and-services/en-us/education/Modern-Work-Plan-Comparison-SMB.pdf
- 열람: 2026-12-24
- 등급: 1차
- 위치: 1~7쪽. 점(●)의 열 위치로 등급을 읽어야 함. 같은 주소에서 내용이 갱신되는 문서
> Microsoft 365 Business base per user plans are designed for organizations with up to 300 users only.
> Publish date: December 1, 2026

### msloc
- 기관: Microsoft
- 제목: Data Residency for Exchange Online
- 날짜: 표시 확인 안 함
- 링크: https://learn.microsoft.com/ko-kr/microsoft-365/data-residency/m365-dr-service-exo?view=o365-worldwide
- 열람: 2026-12-24
- 등급: 1차
- 위치: 제품 사용 약관의 약속. 메일함에 대한 문구이며 Teams·SharePoint는 각 문서와 제품 약관을 따로 봐야 함
> Microsoft는 해당 지역 내에서만 다음 미사용 고객 데이터를 저장합니다. Exchange Online 사서함 콘텐츠(이메일 본문, 일정 항목 및 이메일 첨부 파일 콘텐츠)

### msup
- 기관: Microsoft
- 제목: Service health and continuity (분기별 실제 가동률)
- 날짜: 2026년 3분기까지 실림
- 링크: https://learn.microsoft.com/en-us/office365/servicedescriptions/office-365-platform-service-description/service-health-and-continuity
- 열람: 2026-12-24
- 등급: 1차
- 위치: Recent worldwide uptimes 표, 2026년 행
> The following tables show recent worldwide uptime data.
> 99.526%

### msout
- 기관: DeployFlow
- 제목: Microsoft 365 Outage: What Failed in November and December 2026 and How to Keep Working
- 날짜: 2026-12-15
- 링크: https://deployflow.co/blog/microsoft-outage/
- 열람: 2026-12-24
- 등급: 2차
- 위치: 첫머리와 보상 절
> Microsoft 365 went down on 12 November 2026 and stayed down for almost 24 hours.
> Microsoft commits to 99.9% monthly uptime for Exchange Online, Teams and SharePoint

### mshwp
- 기관: Microsoft
- 제목: OneDrive, SharePoint, Teams에서 파일 미리 보기를 지원하는 파일 형식
- 날짜: 표시 없음
- 링크: https://support.microsoft.com/ko-kr/onedrive/file-types-supported-for-previewing-files-in-onedrive-sharepoint-and-teams
- 열람: 2026-12-24
- 등급: 1차
- 위치: 형식 목록 전체. HWP·HWPX가 목록에 없음
> Microsoft Office(Word, PowerPoint, Excel): CSV, DIC, DOC, DOCM, DOCX

### msend
- 기관: Microsoft
- 제목: 비즈니스용 Microsoft 365 구독이 종료되면 내 데이터 및 액세스는 어떻게 되나요?
- 날짜: 표시 확인 안 함
- 링크: https://learn.microsoft.com/ko-kr/microsoft-365/commerce/what-if-my-subscription-expires?view=o365-worldwide
- 열람: 2026-12-24
- 등급: 1차
- 위치: 사용 안 함 상태 설명과 계약별 기간 표(월간·연간 모두 만료 30일, 사용 안 함 90일)
> 사용 안 함 기간 동안 사용자는 Microsoft 365 서비스에 액세스할 수 없으며 관리자만 데이터에 액세스하고 백업할 수 있습니다.
> 구독을 명시적으로 삭제하면 만료됨 및 사용 안 함 상태를 건너뛰고

### gwprice
- 기관: Google
- 제목: Google Workspace 요금제 비교(한국어)
- 날짜: 표시 없음(열람일 기준 현재 요금)
- 링크: https://workspace.google.com/pricing?hl=ko
- 열람: 2026-12-24
- 등급: 1차
- 위치: 요금 카드(연간 $7 / $14 / $22), 기능 비교 표
> 모든 가격은 $USD 기준입니다.
> 가격은 사용자당 월별 요금이며 세금이 포함되어 있지 않습니다.
> Starter, Standard, Plus 요금제는 최대 사용자 수 300명까지 구매할 수 있습니다.
> 이 신규 할인 가격은 처음 추가하는 20명의 사용자에게만 12개월 동안 적용됩니다.

### gwdlp
- 기관: Google
- 제목: Drive용 DLP 정보
- 날짜: 표시 확인 안 함
- 링크: https://knowledge.workspace.google.com/admin/security/about-dlp-for-drive?hl=ko
- 열람: 2026-12-24
- 등급: 1차
- 위치: 지원 버전 안내. Business 등급이 목록에 없음
> 이 기능이 지원되는 버전: Frontline Standard 및 Frontline Plus, Enterprise Standard 및 Enterprise Plus

### gwregion
- 기관: Google
- 제목: 데이터를 저장할 지리적 위치 선택하기
- 날짜: 표시 확인 안 함
- 링크: https://knowledge.workspace.google.com/admin/compliance/choose-a-geographic-location-for-your-data?hl=ko
- 열람: 2026-12-24
- 등급: 1차
- 위치: 첫 단락
> 위치는 미국, 유럽연합(Google 관리 콘솔에서는 '유럽'으로 표시됨) 또는 선호하는 리전 없음 중에서 선택할 수 있습니다.

### gwsla
- 기관: Google
- 제목: Google Workspace Service Level Agreement
- 날짜: 2026-08-31
- 링크: https://workspace.google.com/intl/ko/terms/sla/
- 열람: 2026-12-24
- 등급: 1차
- 위치: 첫 조항
> the Monthly Uptime Percentage will be at least 99.9% in any calendar month

### gwhwp
- 기관: Google
- 제목: Google Drive에 저장할 수 있는 파일
- 날짜: 표시 없음
- 링크: https://support.google.com/drive/answer/37603?hl=ko
- 열람: 2026-12-24
- 등급: 1차
- 위치: 지원되는 파일 형식 목록 전체. HWP가 목록에 없음(목록은 "가장 일반적인" 형식이라고 적음)
> 다음은 Google Drive에서 미리볼 수 있는 가장 일반적인 파일 형식입니다.

### gwcancel
- 기관: Google
- 제목: Google Workspace 취소하기
- 날짜: 표시 확인 안 함
- 링크: https://knowledge.workspace.google.com/admin/billing/cancel-google-workspace?hl=ko
- 열람: 2026-12-24
- 등급: 1차
- 위치: 1단계 데이터 저장하기, 결제가 중지되는 시점
> Google Workspace 구독을 취소하면 사용자의 Google Workspace 데이터가 삭제되며 복원할 수 없습니다.
> 를 사용 중인 경우 잔여 계약 금액이 청구됩니다.

### nwhwp
- 기관: 네이버클라우드
- 제목: 문서 뷰어 사용하기(헬프센터)
- 날짜: 표시 없음
- 링크: https://help.worksmobile.com/ko/use-guides/general/docviewer/basic/
- 열람: 2026-12-24
- 등급: 1차
- 위치: 문서 뷰어 지원 파일
> 한글 파일(HWP, HWPX)
> 문서 뷰어는 네이버웍스 내 모든 서비스에서 사용할 수 있습니다.

### nwdata
- 기관: 네이버클라우드
- 제목: 웍스 드라이브 데이터는 모두 국내에 저장되나요?
- 날짜: 2024-11-13
- 링크: https://naver.worksmobile.com/blog/drive_faq_data/
- 열람: 2026-12-24
- 등급: 1차
- 위치: 본문 첫 답변. 드라이브에 대한 글이며 메일·메시지는 언급하지 않음
> 네이버에서 운영하는 국내 데이터센터에 저장

### nwsla
- 기관: 네이버클라우드
- 제목: 네이버웍스 코어 서비스 수준 협약
- 날짜: 표시 확인 안 함
- 링크: https://naver.worksmobile.com/terms/works-core-sla/
- 열람: 2026-12-24
- 등급: 1차
- 위치: 서비스 책임, 서비스 크레딧(10% / 25% / 50%)
> 최소 99.9%의 월 가용률을 보장하기 위해 노력하며

### nwterms
- 기관: 네이버클라우드
- 제목: 네이버 클라우드 플랫폼 서비스 이용약관(네이버웍스)
- 날짜: 표시 확인 안 함
- 링크: https://naver.worksmobile.com/terms/naver-cloud-platform/
- 열람: 2026-12-24
- 등급: 1차
- 위치: 제7조 (청약 철회, 계약 해지 등)
> 고객 데이터를 보관하며 7 일이 지난 후에는 회사 정책에 따라 삭제합니다.
> ③ 위약금 = ① + ②

### nia
- 기관: 과학기술정보통신부·한국지능정보사회진흥원(NIA)
- 제목: 2025년 기업정보화통계집
- 날짜: 2025-12-30
- 링크: https://www.nia.or.kr/common/board/Download.do?bcIdx=28926&cbIdx=62156&fileNo=1
- 열람: 2026-12-24
- 등급: 1차
- 위치: 인쇄면 100·102쪽(분석편), 232쪽(통계편 업종x규모별 표). 56MB PDF
> 클라우드 컴퓨팅 서비스 이용률은 77.7% 수준으로 조사됨
> 50~249명       8,833       8,216          93.0            617          7.0
> 기업체 : 전국의 종사자수 10인 이상 민간 부문 기업체(통계청, 2024년 12월 기준 기업통계등록부)

### fx
- 기관: 아시아경제
- 제목: 원·달러 환율, 0.4원 내린 1338.9원 (오후 3시30분)
- 날짜: 2026-12-23
- 링크: https://view.asiae.co.kr/article/2026122315334885756
- 열람: 2026-12-24
- 등급: 2차
- 위치: 본문 첫 문장
> 원·달러 환율은 전 거래일 주간종가 대비 0.4원 내린 1338.9원을 기록했다.

## 자료

### 표 1. 1인당 월 요금 (세금 별도, 요금 페이지를 읽은 날 2026-12-24) [@nwprice] [@msusd] [@mskrw1] [@mskrw2] [@mskrw3] [@gwprice]
| 서비스 | 등급 | 통화 | 연간 약정 | 월간 약정 | 비고 |
|---|---|---|---|---|---|
| 네이버웍스 | Lite | 원 | 3,000 | 4,000 | 메일 없음 |
| 네이버웍스 | Standard | 원 | 7,000 | 8,500 | 메일·드라이브, 공동 편집은 옵션 2,500 |
| 네이버웍스 | Standard Plus | 원 | 11,000 | 13,000 | 공동 편집·CAD 보기 포함 |
| Microsoft 365 | Business Basic | 원 | 9,500 | 11,400 | 미국 정가 $7, 설치형 오피스 없음 |
| Microsoft 365 | Business Standard | 원 | 18,900 | 22,680 | 미국 정가 $14, 설치형 오피스 |
| Microsoft 365 | Business Premium | 원 | 29,700 | 35,600 | 미국 정가 $22, 보안·기기 관리 |
| Google Workspace | Business Starter | 달러 | 7.00 | 8.40 | 회의 녹화 없음 |
| Google Workspace | Business Standard | 달러 | 14.00 | 16.80 | |
| Google Workspace | Business Plus | 달러 | 22.00 | 26.40 | Vault(보관·검색) |

- Microsoft 원화 값은 파트너가 "Microsoft 공식 정가"로 적은 값이다. Microsoft 한국 페이지에서 직접 읽은 값이 아니다.
- Microsoft는 연간 약정을 매달 나눠 내면 5%가 붙는다고 공지했다. Standard라면 18,900 × 1.05 = 19,845원(계산).
- Google 신규 고객 10% 할인은 처음 20명, 12개월만이다. Standard 기준 20 × $1.40 × 12 = $336(계산). 표 2에는 넣지 않았다.

### 표 2. 80명 3년 비용 (전부 계산, 연간 약정, 값이 3년 동안 안 바뀐다고 가정)
공식: 3년 비용(세금 별도) = 1인 월 요금 × 80명 × 36개월. 달러 요금은 × 환율 1,338.9원/달러 [@fx]. 부가세 포함 = × 1.1

| 구성 | 1인 월 요금 | 3년, 세금 별도(원) | 3년, 부가세 10% 포함(원) |
|---|---|---|---|
| 네이버웍스 Standard | 7,000원 | 20,160,000 | 22,176,000 |
| 네이버웍스 Standard + 공동 편집 옵션 | 9,500원 | 27,360,000 | 30,096,000 |
| 네이버웍스 Standard Plus | 11,000원 | 31,680,000 | 34,848,000 |
| 네이버웍스 Standard + 메시지·메일 아카이빙 | 12,000원 | 34,560,000 | 38,016,000 |
| 네이버웍스 Standard + Microsoft 365 Apps for business 80명 | 20,200원 | 58,176,000 | 63,993,600 |
| Microsoft 365 Business Basic | 9,500원 | 27,360,000 | 30,096,000 |
| Microsoft 365 Business Standard | 18,900원 | 54,432,000 | 59,875,200 |
| Microsoft 365 Business Premium | 29,700원 | 85,536,000 | 94,089,600 |
| Google Business Starter | $7 | 26,992,224 ($20,160) | 29,691,446 |
| Google Business Standard | $14 | 53,984,448 ($40,320) | 59,382,893 |
| Google Business Plus | $22 | 84,832,704 ($63,360) | 93,315,974 |

- 월간 약정으로 3년(세금 별도): 네이버웍스 Standard 24,480,000, Standard Plus 37,440,000, M365 Basic 32,832,000, Standard 65,318,400, Premium 102,528,000, Google Starter 32,390,669, Standard 64,781,338, Plus 101,799,245원.
- 환율이 10% 움직이면 Google Standard 3년 비용은 48,586,003~59,382,893원(세금 별도).
- 해마다 5% 오른다고 가정하면 × (1 + 1.05 + 1.05²) ÷ 3 = × 1.05083. 네이버웍스 Standard 21,184,800, M365 Standard 57,198,960원. 5%는 가정이며 출처가 없다.
- 도입·이전 작업비, 교육비, 백업 비용은 들어 있지 않다.

### 표 3. PC용 오피스가 필요한 사람 수(k)에 따른 3년 비용 (전부 계산, 원, 세금 별도, 연간 약정)
가: M365만 쓰기 = (18,900 × k + 9,500 × (80 − k)) × 36
나: 네이버웍스 Standard 80명 + Apps for business k명 = (7,000 × 80 + 13,200 × k) × 36 [@mskrw2] [@nwprice]

| k(명) | 가. M365 Basic+Standard 혼합 | 나. 네이버웍스+오피스 앱 | 가 − 나 |
|---|---|---|---|
| 0 | 27,360,000 | 20,160,000 | 7,200,000 |
| 20 | 34,128,000 | 29,664,000 | 4,464,000 |
| 40 | 40,896,000 | 39,168,000 | 1,728,000 |
| 52 | 44,956,800 | 44,870,400 | 86,400 |
| 53 | 45,295,200 | 45,345,600 | −50,400 |
| 60 | 47,664,000 | 48,672,000 | −1,008,000 |
| 80 | 54,432,000 | 58,176,000 | −3,744,000 |

갈리는 점: 200,000 ÷ 3,800 = 52.6명. 53명부터 M365만 쓰는 쪽이 싸다.

### 표 4. 등급별 기능 [@msplan] [@gwprice] [@gwdlp] [@nwprice]
| 항목 | 네이버웍스 Standard | 네이버웍스 Standard Plus | M365 Basic | M365 Standard | M365 Premium | Google Standard | Google Plus |
|---|---|---|---|---|---|---|---|
| 메일 용량/인 | 100GB | 3TB | 100GB | 100GB | 100GB | 파일과 합쳐 2TB | 파일과 합쳐 5TB |
| 파일 용량/인 | 공용 100GB | 공용 1TB | 1TB+10GB | 1TB+10GB | 1TB+10GB | 위와 합산 | 위와 합산 |
| 회의 인원 | 200 | 200 | 300 | 300 | 300 | 150 | 500 |
| 회의 녹화 | 확인 못 함 | 확인 못 함 | 있음 | 있음 | 있음 | 있음 | 있음 |
| PC 설치형 오피스 | 없음 | 없음 | 없음 | 있음 | 있음 | 없음 | 없음 |
| 웹 공동 편집 | 옵션 | 있음 | 있음 | 있음 | 있음 | 있음 | 있음 |
| 2단계 인증 | 있음 | 있음 | 있음 | 있음 | 있음 | 있음 | 있음 |
| SSO | 있음(플랜 제한 미확인) | 있음(플랜 제한 미확인) | 있음 | 있음 | 있음 | 있음(등급 제한 미확인) | 있음(등급 제한 미확인) |
| 접속 조건 제어(조건부 액세스) | 확인 못 함 | 확인 못 함 | 없음 | 없음 | 있음 | 없음(Enterprise) | 없음(Enterprise) |
| 감사 기록 | 180일 | 180일 | 180일 | 180일 | 180일 | 약 6개월 | 약 6개월 |
| 장기 보관·검색 | 옵션(최장 10년) | 옵션(최장 10년) | Teams 메시지 정책만 | Teams 메시지 정책만 | 있음 | 없음 | Vault |
| 유출 방지(DLP) | 소개 문구만 있고 등급별 범위 미확인 | 같음 | 없음 | 없음 | 메일·파일 | 없음(Enterprise) | 없음(Enterprise) |

## 엇갈림
- 네이버웍스 요금: 판매사 아이네트는 라이트 3,000·베이직 6,000·프리미엄 10,000원, 공식은 Lite 3,000·Standard 7,000·Standard Plus 11,000원 → 판매사 페이지가 옛 플랜 이름과 요금으로 보임 → 공식을 쓴다 [@nwprice]
- M365 원화: 같은 Standard가 18,900원과 15,600원으로 나옴 → 앞은 정가, 뒤는 판매사의 신규 첫해 특가 → 3년 계산에는 정가를 쓰고 할인은 협상 몫으로 둔다 [@mskrw1] [@mskrw3]
- 월간 납부와 월간 약정: 연간 약정을 매달 내면 +5%, 약정 자체가 1개월이면 약 +20% → 다른 조건이므로 섞지 않는다 [@mskrw3]
- AI 스튜디오: 같은 네이버웍스의 추천 패키지 페이지에는 아직 1인 9,000원 구성이 남아 있음 → 2026-12-14 공지와 요금 페이지의 회사당 정액을 쓴다
- 클라우드 이용률: 2024년 통계집 74.2%, 2025년 통계집 77.7% → 조사 연도 차이. 보고서 안에서도 +3.5%p로 설명 → 77.7%를 쓰고 기준 시점이 2024년 말임을 적는다 [@nia]
- M365 가동률: 약속은 99.9%인데 2026년 1분기 실적은 99.526% → 앞은 고객별 월 단위 약속, 뒤는 전 세계 분기 평균이라 바로 위반이라고 쓸 수 없음 [@msup] [@msout]

## 못 찾은 것
- Microsoft 한국 공식 페이지의 원화 정가: curl은 차단 페이지, 웹페치는 응답 없음. 파트너 3곳의 값이 일치하고 미국 정가 × 환율($14 × 1,338.9 = 18,745원)과도 가깝다. 계약 전 공식 견적으로 확인할 것
- Microsoft SLA 원문: 문서 링크가 403. 99.9%는 2차 자료 근거
- KISA 인증 목록(isms.kisa.or.kr): 이 환경에서 주소를 찾지 못함. 검색 결과에는 NAVER WORKS 공공용 CSAP가 2025-11-29에 끝난다고 나오나 직접 열지 못했고 갱신 여부도 모른다. 민간 회사에는 필수 인증이 아니다
- M365의 CSAP: 2026년 1월 보도로는 추진 중이며 회사와 KISA가 확인하지 않음. 이후 결과는 못 찾음
- M365와 Google Workspace가 각각 K-ISMS 인증 범위에 드는지: 공식 글은 Azure, Google Cloud 기준으로만 적음
- 네이버웍스 메일·메시지의 국내 저장을 명시한 문장: 드라이브 글만 있음
- 네이버웍스 화상회의 화면 녹화 여부, SSO의 플랜별 제한, DLP의 등급별 범위
- Google Business 등급별 SSO 제한 여부, Google Enterprise 요금(영업 문의)
- M365 한국어 지원 시간, 3년 약정 할인 조건
- 세 서비스의 국내 점유율에 대한 1차 통계

## 쓸거리
- 결론: PC용 엑셀·워드를 새로 사야 하는 사람이 절반 안팎이거나 그보다 많으면 M365 혼합(사무직 Standard, 현장직 Basic)을 권한다. 40명씩이면 3년 40,896,000원(세금 별도)으로, 네이버웍스+오피스 앱보다 1,728,000원만 비싸고 공급사가 하나다.
- 이미 산 영구판 오피스를 계속 쓰거나 PC용 오피스가 20명 이하면 네이버웍스 Standard를 권한다. 80명 전원 3년 20,160,000원으로 메일이 들어간 구성 중 가장 싸고, 공식 문서에 한글 파일 보기가 적힌 유일한 후보다.
- Google은 Standard부터 AI가 앱 안에 들어 있는 것이 강점이다. 다만 달러 결제이고, 한국을 저장 위치로 고를 수 없으며, 파일 유출 방지는 Enterprise부터라 이 회사에는 3순위다.
- 뜻밖의 점 1: 네이버웍스가 언제나 싸지는 않다. 80명 모두 오피스 앱을 따로 사면 58,176,000원으로 M365 Standard 54,432,000원보다 비싸다.
- 뜻밖의 점 2: M365도 Standard까지는 파일 유출 방지가 없다. 도면이 걱정이면 전원 Premium이 필요하고 3년 31,104,000원이 더 든다.
- 나갈 때 차이가 크다. 해지 후 유예가 M365 90일, 네이버웍스 7일이고 Google은 취소하면 지워진다. 어느 쪽이든 계약 전에 내보내기를 한 번 시험한다.
- 다음 할 일: ① PC용 오피스가 필요한 사람 수와 보유 라이선스를 센다 ② M365 파트너 2곳과 네이버웍스에서 3년 견적을 받는다 ③ 10명으로 30일 시험하며 한글 파일, 도면, 메일 이전을 확인한다 ④ 인증서와 데이터 위치는 문서로 받는다.
