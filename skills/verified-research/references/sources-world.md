# 해외 자료와 나라끼리 견주는 값

모두 2026-12-24에 키 없이 열어 본 주소다. 나라 이름이 들어간 주장("세계 1위", "OECD 최고")은 순위표 기사 말고 여기서 직접 센다. **몇 나라 가운데인지, 1인당인지, 어느 해인지**를 함께 적는다.

| 무엇 | 먼저 볼 곳 |
|---|---|
| 소득·인구·물가·교육·보건 | World Bank, OECD |
| 노동시간·세금·연금·회원국 순위 | OECD |
| 식품·농산물 소비와 생산 | FAOSTAT |
| 수출입, 나라별·품목별 | UN Comtrade |
| 경제 전망 | IMF |
| 유럽 | Eurostat, EUR-Lex |
| 미국 기업·금리·환율 | SEC EDGAR, FRED |

## World Bank
- `https://api.worldbank.org/v2/country/KOR;JPN;USA/indicator/NY.GDP.PCAP.CD?format=json&date=2023:2025&per_page=50` → 일본 2025년 35,951달러. 모든 나라는 `country/all`과 `per_page=400`(지역 묶음도 섞여 오니 뺀다).
- 지표 찾기: `curl -s https://data360api.worldbank.org/data360/searchv2 -H 'Content-Type: application/json' -d '{"search":"GDP per capita (current US$)","top":5,"filter":"series_description/database_id eq '"'WB_WDI'"'","select":"series_description/idno,series_description/name"}'` → `WB_WDI_NY_GDP_PCAP_CD`. 앞의 `WB_WDI_`를 떼고 `_`를 `.`으로 바꾼 것이 지표 번호다. 인구는 `SP.POP.TOTL`.

## OECD
- 통계 찾기(영어 낱말로, 값 주소에 넣을 이름이 그대로 나온다):
```bash
curl -s 'https://sdmx.oecd.org/public/rest/dataflow/all?detail=allstubs' | tr '\n' ' ' | sed 's/<structure:Dataflow /\n/g' | grep -i 'annual hours' | sed 's/id="\([^"]*\)" agencyID="\([^"]*\)" version="\([^"]*\)".*xml:lang="en">\([^<]*\).*/\2,\1,\3  \4/'
```
- 값: `https://sdmx.oecd.org/public/rest/data/OECD.ELS.SAE,DSD_HW@DF_AVG_ANN_HRS_WKD,1.0/.HW.H_Y_PS._Z._Z.EMP.A.ACTUAL._T._Z.MEAN._Z._T?startPeriod=2025&dimensionAtObservation=AllDimensions&format=csv` → `KOR … 2025,1833`. 가운데 점 묶음은 차원 순서다. 모르면 `/all?`로 전부 받거나, data-explorer.oecd.org 화면의 "Developer API"가 주소를 준다.
- 분기 성장률: `…/data/OECD.SDD.NAD,DSD_NAMAIN1@DF_QNA_EXPENDITURE_GROWTH_OECD,1.1/Q..KOR.S1..B1GQ......G1.?startPeriod=2026-Q1&format=csv` → 2026-Q3 1.06%.
- 함정: 비회원국과 평균이 함께 온다. 값이 빈 나라는 순위에서 빼고 몇 나라 중인지 적는다.

## FAOSTAT (식품·농업)
- API는 로그인이 필요하다(401). 전체 파일을 저장하지 말고 흘려 거른다. 60MB 파일이 5초쯤 걸린다.
```bash
curl -s 'https://bulks-faostat.fao.org/production/FoodBalanceSheets_E_All_Data_(Normalized).zip' | funzip 2>/dev/null | iconv -f latin1 -t utf8 | grep '"Coffee and products"' | grep 'kg/capita/yr' | grep '"2024","2024"' > coffee.csv
grep 'Republic of Korea' coffee.csv        # 2.43 (kg/1인/년)
```
- 다른 자료의 파일 이름: `https://bulks-faostat.fao.org/production/datasets_E.json`(생산 `Production_Crops_Livestock…`, 물가 `ConsumerPriceIndices…`). 아시아만 필요하면 이름의 `E_All_Data_(Normalized)`를 `E_Asia`로 바꾼다(식품수급표 5MB, 연도가 열로 간다).
- 함정: 나라 목록에 세계·대륙 합계와 `China`(본토+홍콩+대만)가 섞여 있다(지역 코드 5000 이상은 합계). 가공품 환산 때문에 작은 나라의 값이 크게 흔들린다.

## UN Comtrade (수출입)
- `https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=410,246&period=2024&partnerCode=0&cmdCode=0901&flowCode=M,X` → `netWgt`(kg), `primaryValue`(달러). 한국 2024년 커피(0901) 수입 201,924,363kg.
- `reporterCode`는 신고한 나라(410 한국, 842 미국, 156 중국, 392 일본, 전체 표 `https://comtradeapi.un.org/files/v1/app/reference/Reporters.json`), `partnerCode=0`은 세계 전체. 월별은 `C/M/HS`와 `period=202411`. 미리보기라 한 번에 500행까지이고, 신고가 늦은 나라는 값이 없다.
- 1인당 값은 인구로 나눠 직접 계산하고 식을 보인다: 순수입량 ÷ 인구.

## 그 밖
| 곳 | 주소와 함정 |
|---|---|
| IMF | `curl -s -A 'curl/8.5' https://www.imf.org/external/datamapper/api/v1/NGDP_RPCH/KOR` → 2026 3.3. 전 국가가 온다. 뒤쪽 해는 전망치 |
| Eurostat | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_gdp?geo=DE&unit=CP_MEUR&na_item=B1GQ&lastTimePeriod=2&format=JSON` |
| EU 법 | `https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32024R1689` → 전문. 빈 응답(202)이 오면 `curl -sL -H 'Accept: application/xhtml+xml' -H 'Accept-Language: eng' https://publications.europa.eu/resource/celex/32024R1689` |
| FRED | `curl -s -A 'curl/8.5' 'https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXKOUS&cosd=2026-12-01'` |
| SEC EDGAR | `https://data.sec.gov/submissions/CIK0001834584.json`, 전문검색 `https://efts.sec.gov/LATEST/search-index?q=…&forms=10-K`. www.sec.gov는 403: 연락처를 밝힌 이름을 요구하니 사용자에게 묻는다 |
| US Census | 키 필수 |
| WIPO PATENTSCOPE | 자동 접속 확인 화면. 우회하지 않는다 |

**죽은 링크**: `https://archive.org/wayback/available?url=…&timestamp=20240101` 또는 `https://web.archive.org/cdx/search/cdx?url=…&output=json&limit=3&filter=statuscode:200` → `https://web.archive.org/web/<시각>id_/<주소>`(원본 그대로).
