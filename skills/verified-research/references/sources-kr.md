# 한국 1차 자료 찾는 곳

모두 2026-12-24에 로그인과 키 없이 `curl -sL -A 'Mozilla/5.0'`로 열어 본 주소다. "확인"은 받은 원문에 있던 글자다. 주소가 바뀌었으면 첫 화면에서 다시 찾는다.
**A** 본문·수치까지 바로 / **B** 일부만 / **K** 키 필요 / **W** 브라우저 필요.

나라 밖 통계와 법, 나라끼리 견주는 값은 [sources-world.md](sources-world.md).

## 질문 종류 → 먼저 볼 곳
- 인구·고용·물가·소비 → KOSIS / 금리·환율·GDP → ECOS / 수출입 → tradedata, 나라 비교는 Comtrade·OECD
- 지킬 법·과태료 → 법령 → 시행령·별표 → 행정규칙 → 해석·판례 / 바뀔 법 → 열린국회정보, 정부안은 국민참여입법센터
- 상장사 → DART / 온라인 판매자 → 공정위 / 공공기관 → ALIO / 특허 → KIPRIS
- 상권·점포 → data.go.kr 15083033 / 아파트값 → 실거래가 CSV / 공공 입찰 → 나라장터 API
- 정부 발표·지원사업 → 정책브리핑, 없으면 부처 게시판 / 인허가·민원 → 정부24
- 논문 → KCI·OpenAlex / 전망 → 한국은행·KDI·예산정책처·IMF

## 먼저 알 함정
1. **HTTP 200이 성공이 아니다.** 오류 화면·첫 화면·봇 확인 화면도 200으로 온다. 찾는 글자를 grep한다.
2. **User-Agent가 결과를 바꾼다.** `Mozilla/5.0`이면 입법예고(opinion.lawmaking.go.kr)는 "404 페이지 없음"(상태는 200), IMF는 403, FRED는 연결 끊김. `-A 'curl/8.5'`로 바꾸면 셋 다 된다.
3. **쿠키가 없으면 무한 이동**: 국토교통부·세움터 → `-c jar -b jar`. DART PDF도 쿠키와 `-e`(직전 화면 주소)를 주니 받아졌고, 없으면 0바이트.
4. 법령·KOSIS·생활법령·ALIO는 겉 주소에 본문이 없다. 아래 안쪽 주소를 쓴다.
5. 표의 `p)`는 잠정치. 나중에 바뀌므로 조회일을 적는다.
6. 2026년 자료에 `전남광주통합특별시`가 나온다. 광주·전남은 합쳐서 비교한다.
7. **주소의 한글은 URL 인코딩한다.** 그대로 넣으면 400이나 0건이 오는 곳이 있다: `curl -G 주소 --data-urlencode '이름=한글'`.
8. 인코딩: 정부24, 실거래가 CSV, data.go.kr CSV, 공정위 CSV는 CP949.

## 통계
### KOSIS 국가통계포털 — 국가데이터처(옛 통계청) · A
- **숫자**: `https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=…`에는 표의 틀만 있다(출처 링크로는 이것을 쓴다). 값은 스크립트로 받는다.
  `python3 <이 스킬>/kit/kosis.py 온라인쇼핑`(표 찾기) → `python3 <이 스킬>/kit/kosis.py 101 DT_1KE10071 Y,2025,2024`(값). 분류는 화면의 기본 선택만 나온다.
- 확인: 주민등록인구 `전국 | 2026.11 51,064,455`; 온라인쇼핑 DT_1KE10051 `2026.10 p) 24,674,474`백만원; 고용 DT_1DA7002S; 한국은행 표 `301 DT_200Y101`도 됨.
- 함정: 갱신이 끝난 옛 표도 열린다(DT_1L9U001은 2024.4/4에서 멈춤). 마지막 시점을 본다. 없는 표 번호는 스크립트 오류.
- 공식 API `kosis.kr/openapi/Param/statisticsParameterData.do`는 K(가입 후 활용신청).

### 국가데이터처 보도자료 — mods.go.kr (kostat.go.kr은 자동 이동) · A
- 목록 `https://mods.go.kr/board.es?mid=a10301010000&bid=205&act=list` · 글 `…&bid=205&list_no=448438&act=view` · 첨부 `https://mods.go.kr/boardDownload.es?bid=205&list_no=448438&seq=1`(PDF, `seq=2`는 hwpx)
- 확인: "2026년 11월 국내인구이동통계". `bid`는 주제마다 다르니(인구이동 205, 인구동향 204) 첫 화면 링크에서 얻는다.

### 지표누리 index.go.kr — e-나라지표·국가발전지표 · A
- 설명 `/unity/potal/main/EachDtlPageDetail.do?idx_cd=1009`, 국가발전지표 `/unity/potal/indicator/IndexInfo.do?idxCd=4207`
- **수치** `https://www.index.go.kr/unity/potal/eNara/sub/showStblGams3.do?stts_cd=100901&idx_cd=1009&freq=Y&period=N` (stts_cd = idx_cd + 01, 02…). 확인: 총인구 2020 `51,836`천명

### 한국은행 · A
- ECOS 키 없이: `https://ecos.bok.or.kr/api/StatisticSearch/sample/json/kr/1/10/722Y001/D/20261201/20261224/0101000` → 기준금리 `3.25`. `sample` 키는 1회 10행이지만 `/11/20/`처럼 넘기면 이어서 받는다. 코드 찾기 `StatisticTableList/sample/json/kr/1/10/`, `StatisticItemList/sample/json/kr/1/10/722Y001`.
- 보도자료 목록 `https://www.bok.or.kr/portal/singl/newsData/listCont.do?targetDepth=3&menuNo=201263&pageIndex=1` → 글 `/portal/bbs/B0000501/view.do?nttId=11068078&menuNo=201264` → 본문 속 `/fileSrc/portal/…pdf`. 확인: 12월 소비자심리지수 102.0.

### 관세청 수출입무역통계 — tradedata.go.kr (unipass /ets도 여기로 이동) · A
- POST `https://tradedata.go.kr/cts/hmpg/retrieveTrade.do` `--data 'tradeKind=ETS_MNK_1020000A&priodKind=MON&priodFr=202611&priodTo=202611&statsBase=acptDd&ttwgTpcd=1000&showPagingLine=50&hsSgnGrpCol=HS4_SGN&hsSgnWhrCol=HS4_SGN&hsSgn=8542'`
- 확인: `전자집적회로`, 2026.11 expUsdAmt 45,768,872 / impUsdAmt 12,143,302(단위 천 달러, UN Comtrade 2024년 11월 값과 일치). 품목별 값이다. 나라별은 sources-world.md의 Comtrade나 브라우저.


## 법·국회
### 국가법령정보센터 law.go.kr — 법제처 · A
- **법령 본문**: `/법령/이름` 화면은 빈 틀이다. 제목의 `[시행 2026. 11. 20.]`이 시행일(efYd)이고, 본문은 안쪽 주소에 있다. 그대로 붙여 쓴다.
```bash
law() { p=$(curl -sL -A 'Mozilla/5.0' "https://www.law.go.kr/법령/$1"); s=$(grep -om1 'id="lsiSeq" value="[0-9]*"' <<<"$p" | grep -o '[0-9]*')
  d=$(grep -om1 '시행 [0-9]*\. *[0-9]*\. *[0-9]*' <<<"$p" | awk -F'[ .]+' '{printf "%d%02d%02d",$2,$3,$4}'); u="https://www.law.go.kr/LSW/lsInfoR.do?lsiSeq=$s&efYd=$d"; echo "$u" >&2; curl -sL -A 'Mozilla/5.0' "$u"; }
law 영유아보육법시행령 > law.html; sed 's/<[^>]*>/ /g' law.html | grep -A3 '제25조의3('          # 조문
grep -o '\[별표 1의3\][^<]*\|flDownload.do[^"]*' law.html | grep -A2 '^\[별표 1의3'               # 별표: 첫 파일은 HWP, 둘째는 PDF
curl -sL -A 'Mozilla/5.0' 'https://www.law.go.kr/LSW/flDownload.do?gubun=&flSeq=171553811&bylClsCd=110201' -o t.pdf && pdftotext -layout t.pdf -
```
- **별표**(과태료·이행강제금 계산식, 인원 기준)는 본문에 없고 위의 파일에만 있다. `pdftotext`가 빈 글을 내면 그림 PDF다: `pdftoppm -r 130 -png t.pdf t`로 띄워 읽는다. 출처 링크로는 `flDownload.do` 주소를 쓴다.
- 함정: `efYd`가 없거나 틀리면 본문이 "Error"이고 상태는 200이다. 시행 전 개정이 따로 있을 수 있으니 시행일을 함께 적는다. 노트의 링크는 사람이 읽을 `/법령/이름`이면 된다(`check.py`가 안쪽 주소를 따라간다).
- 행정규칙(고시·지침): `/행정규칙/전자상거래등에서의소비자보호지침` → `admRulSeq` → `/LSW/admRulInfoR.do?admRulSeq=2100000265912`
- 자치법규: `/자치법규/서울특별시주차장설치및관리조례` → `ordinSeq` → `/LSW/ordinInfoR.do?ordinSeq=2171833&chrClsCd=010202`
- 판례: `/판례/(2020다247190)` 한 번에 본문. 검색 `curl -sL -G https://www.law.go.kr/precScListR.do --data-urlencode 'q=통상임금' -d outmax=5 -d pg=1 -d section=evtNm` → `/precInfoP.do?precSeq=`
- 법령해석: 검색은 `/expcScListR.do`에 같은 방식으로 `q=근로기준법`, `section=lawNm` → `/LSW/expcInfoP.do?expcSeq=329819`
- DRF API(`/DRF/lawSearch.do?OC=…`) · K: open.law.go.kr에서 신청하고 서버 IP·도메인을 등록해야 한다. `OC=test`는 거부된다.

### 찾기쉬운 생활법령정보 easylaw.go.kr — 법제처 · A
- 웹 검색에 나오는 옛 `CnpClsMain.laf` 주소는 첫 화면으로 떨어진다. 새 주소: `https://www.easylaw.go.kr/CSP/csp1/lifeLawDetail/getLifeLawDetail.do?csmfldSeq=629&itrfldNo=4&itritmNo=1&itrrlNo=2`(csmSeq→csmfldSeq, ccfNo→itrfldNo, cciNo→itritmNo, cnpClsNo→itrrlNo). Q&A는 여기에, 해설은 그 안의 iframe `/CSA/template/hwp/csm/…/content.view.html`에 있다. 확인: "차임 또는 보증금의 증액".

### 만들어지는 법
- **열린국회정보** · A: `https://open.assembly.go.kr/portal/openapi/nzmimeepazxkubdpn?Type=json&pIndex=1&pSize=5&AGE=22&BILL_NAME=근로기준법` → 총 181건. 키가 없으면 pSize와 관계없이 5건씩만.
- **의안정보시스템** likms · B: 번호→ID `https://likms.assembly.go.kr/bill/bi/common/findBillDetail.do?billNo=2224347`, 상세 `/bill/bi/billDetailPage.do?billId=PRC_…`는 제안자·날짜·위원회만. 제안이유 전문은 **국회입법예고**(A) `https://pal.assembly.go.kr/napal/lgsltpa/lgsltpaOngoing/view.do?lgsltPaId=PRC_…`(진행 중 목록은 `list.do`).
- **국민참여입법센터**(정부 입법예고) · A, 단 `-A 'curl/8.5'`: `https://opinion.lawmaking.go.kr/gcom/ogLmPp` → `/gcom/ogLmPp/90142`

### 국회 기관
- **예산정책처** · A: `https://www.nabo.go.kr/ko/report/analysisView.do?key=2509250001&idx=9205` → `/board/file/down.do?fid=33319174`(PDF 20MB)
- **입법조사처** · A: `https://www.nars.go.kr/report/view.do?cmsCode=CM0018&brdSeq=50143` → `/fileDownload2.do?doc_id=…&fileName=a.pdf`(PDF 받음)

## 기업·시장
### DART — 금융감독원 · A
- 보고서 찾기(POST): `https://dart.fss.or.kr/dsab007/detailSearch.ax` `--data 'currentPage=1&maxResults=15&maxLinks=10&sort=date&series=desc&textCrpNm=삼성전자&startDate=20260101&endDate=20261224&publicType=A001'`(A001=사업보고서). 오늘 공시 `/api/todayRSS.xml`.
- 본문: `/dsaf001/main.do?rcpNo=20260310002820` 원문 목차에서 dcmNo·eleId·offset·length를 읽어 → `/report/viewer.do?rcpNo=…&dcmNo=11104488&eleId=1&offset=957&length=4524&dtd=dart4.xsd`.
- 전체 PDF: `/pdf/download/pdf.do?rcp_no=…&dcm_no=…`(쿠키와 `-e` 필요). 정정 보고서가 있으면 최신본.
- OpenDART API · K: opendart.fss.or.kr > 인증키 신청(회원가입).

### 공정거래위원회 · A
- **통신판매사업자**: `https://www.ftc.go.kr/www/selectBizCommList.do?key=253&searchCnd=BRNO&searchKrwd=2208162517`(사업자번호 10자리) → 상세 `selectBizCommView.do?…&opnSn=`. 확인: "네이버 주식회사", 신고일 2006-05-01.
- 지역 전체 CSV: `curl -sL -A 'Mozilla/5.0' -G https://www.ftc.go.kr/www/downloadBizComm.do -d atchFileUrl=dataopen --data-urlencode 'atchFileNm=통신판매사업자_서울특별시_종로구.csv'`(CP949). 개인정보가 있으니 필요한 줄만.
- 보도자료 `/www/selectBbsNttList.do?bordCd=3&key=12` → `selectBbsNttView.do?key=12&bordCd=3&nttSn=48382`. 옛 주소는 404.
- **기업집단포털** egroup.go.kr · B: `/egps/wi/comm/selectKmbntList.do`에 POST `sch_othbcYm=202605` → 집단 이름·ID JSON. 지분·재무 표는 W(정보공개 > 기업집단).

### 공공데이터포털 data.go.kr · 파일 A / API K
- 검색 `curl -sL -A 'Mozilla/5.0' -G https://www.data.go.kr/tcs/dss/selectDataSetList.do -d dType=FILE --data-urlencode 'keyword=상가'` → `/data/15067631/fileData.do`에서 `uddi:…` → `/tcs/dss/selectFileDataDownload.do?recommendDataYn=Y&publicDataPk=15067631&publicDataDetailPk=uddi:…`(JSON의 atchFileId) → `/cmm/cmm/fileDownload.do?atchFileId=FILE_…&fileDetailSn=1&insertDataPrcus=N`. **로그인 없이 받아짐**(업종코드 CSV 확인).
- API는 가입 후 활용신청.

### 그 밖
- **소상공인시장진흥공단 상권정보** · 화면(소상공인365, bigdata.sbiz.or.kr) W, 원자료 A: data.go.kr 15083033, 2026-09-30 기준 zip.
- **국토부 실거래가** rt.molit.go.kr · A: `/pt/xls/xls.do`로 쿠키를 받고 POST `/pt/xls/ptXlsCSVDown.do` `srhThingNo=A&srhDelngSecd=1&srhAddrGbn=1&srhLfstsSecd=1&sidoNm=서울특별시&sggNm=종로구&emdNm=전체&loadNm=전체&areaNm=전체&hsmpNm=전체&srhFromDt=2026-11-01&srhToDt=2026-11-30&srhSidoCd=11000&srhSggCd=11110`. 확인: 창신동 두산 84.9㎡ 120,500만원. 계약일 기준, 신고·해제로 바뀐다.
- **ALIO 공공기관** alio.go.kr(재정경제부) · A: JSON POST `/item/itemReportListSusi.json` `{"pageNo":1,"apbaId":"C0247","reportFormRootNo":"20305","apbaType":""}` → disclosureNo → `/item/itemReportRight.do?disclosureNo=…`. 확인: 한국전력공사 임원 현황. 기관 ID는 `/item/itemOrganListSusi.json`.
- **KIPRIS**(지식재산처, 옛 특허청) · 특허 A: POST `https://www.kipris.or.kr/kpat/resulta.do` `queryText=자율주행&expression=자율주행&numPerPage=5&numPageLinks=10&currentPage=1&sortField=RANK&sortState=DESC&searchInTrans=N&piSearchYN=N` → 56,081건, 출원번호·출원인·IPC·초록. queryText만 보내면 0건. 상표·디자인은 주소를 못 찾아 W(첫 화면 > 상표). KIPRIS Plus API · K.

## 정책·민원·보도
- **정책브리핑** korea.kr · A: 전 부처 보도자료. `curl -sL -A 'Mozilla/5.0' -G https://www.korea.kr/briefing/pressReleaseList.do --data-urlencode 'srchWord=최저임금' -d startDate=2026-01-01 -d endDate=2026-12-24` → `pressReleaseView.do?newsId=156795309` → `/common/download.do?fileId=198618072&tblKey=GMN`(PDF). 본문이 요약뿐이면 첨부를 연다.
- 부처 게시판(모두 A, 앞에 `https://www.`):
  - 산업통상부(옛 motie.go.kr은 이동) `motir.go.kr/kor/article/ATCL3f49a5a8c/172583/view`
  - 중소벤처기업부 `mss.go.kr/site/smba/ex/bbs/View.do?cbIdx=86&bcIdx=1073562`
  - 고용노동부 `moel.go.kr/news/enews/report/enewsView.do?news_seq=20469`
  - 국토교통부 `molit.go.kr/USR/NEWS/m_71/dtl.jsp?id=95092789`(쿠키 필요)
- **정부24 민원 안내** · A: `https://www.gov.kr/mw/AA020InfoCappView.do?CappBizCD=13100000015`. 확인: 등본 수수료 "1통(400원)".
- **식품안전나라**(식약처) · 표본 A, 전체 K: `http://openapi.foodsafetykorea.go.kr/api/sample/I0490/json/1/2`(회수·판매중지 397건 중 2건), C003=건강기능식품 품목.
- **KDI** · A: 경제정책자료 `https://eiec.kdi.re.kr/policy/materialView.do?num=291913`, 보고서 `https://www.kdi.re.kr/research/reportView?pub_no=19318`

## 논문·연구
| 곳 | 등급 | 주소(확인) |
|---|---|---|
| KCI | A | 검색 `kci.go.kr/kciportal/po/search/poArtiSearList.kci?poSearchBean.searType=thesis&poSearchBean.keyword1=최저임금` → `…/ciSereArtiView.kci?sereArticleSearchBean.artiId=ART003410787`(초록) |
| DBpia | B | `dbpia.co.kr/journal/articleDetail?nodeId=NODE09307826` 초록 있음, 원문 유료. 검색은 W |
| ScienceON | B | `scienceon.kisti.re.kr/srch/selectPORSrchArticle.do?cn=JAKO…` 서지. 검색 화면 원문에 cn 있음 |
| NTIS | B | `ntis.go.kr/ThSearchProjectList.do?searchWord=반도체` 과제 목록. 상세는 W |
| Crossref | A | `api.crossref.org/works?query=…&rows=2&select=DOI,title,issued` |
| OpenAlex | A | `api.openalex.org/works?search=…&per-page=2`. 키 없으면 IP당 하루 $0.10 한도, 무료 키는 이메일 확인 |
| arXiv | A | `https://export.arxiv.org/api/query?id_list=1706.03762`. 잦으면 429, 간격을 둔다 |

## curl로 안 되는 곳 (브라우저 또는 키)
- **나라장터** g2b.go.kr(조달청): "접근 가능 브라우저 안내"만 온다. 대신 data.go.kr API(K): 입찰공고 15129394(자동승인 표시), 낙찰 15129397, 계약 15129427
- **기상자료개방포털** data.kma.go.kr: 화면에서 조건 선택. API(K) 명세는 `https://apihub.kma.go.kr/llms.txt`
- **세움터** eais.go.kr, **한국관광 데이터랩** datalab.visitkorea.or.kr(국가별 분석 > 방한여행 현황), **국회도서관** nanet.go.kr, **빅카인즈** bigkinds.or.kr(검색 요청 400), **네이버 증권 리서치** stock.naver.com/research(제목만)
- **RISS, Google Scholar, WIPO PATENTSCOPE**: 자동 접속 확인 화면. 우회하지 않는다. **US Census**: 키 필수
