# 도메인 연결

회사 주소(`notice@example.com`)로 누구에게나 보내려면 도메인을 한 번 인증한다. 사용자가 할 일은 도메인을 산 곳(가비아, 후이즈, 카페24, Cloudflare 등)에서 값 서너 개를 넣는 것뿐이다. 나머지는 대신 한다.

1. **어떤 이름으로 등록할지.** 보통 회사 도메인 그대로(`example.com`). 광고를 많이 보내면 `news.example.com`처럼 나누면 회사 메일의 평판과 섞이지 않는다. 지금 쓰는 회사 메일(구글, 네이버웍스)은 그대로 된다.
2. `domains.add {"domain":"example.com"}` → `records`에 넣을 값이 나온다. 보내는 지역은 도쿄(`ap-northeast-1`)로 등록되고 나중에 바꿀 수 없다. 이미 등록돼 있으면 그 값을 보여 준다.
3. 답에 `connect_link`가 있으면 그 주소를 준다. 도메인 업체에 로그인해 승인만 누르면 끝난다.
4. 없으면 표로 정리해 준다. 값은 줄이지 않고 그대로, 복사할 수 있게 하나씩:

   | 종류 | 호스트 | 값 | 우선순위 |
   |---|---|---|---|
   | TXT | `resend._domainkey` | `p=MIG…` | |
   | MX | `send` | `feedback-smtp.….amazonses.com` | 10 |
   | TXT | `send` | `v=spf1 include:amazonses.com ~all` | |

   - 호스트 칸에는 도메인을 뺀 앞부분만 넣는 곳이 많다. 값 끝에 점(`.`)이 필요한 업체도 있다(MX가 계속 실패하면 붙여 본다).
   - Cloudflare는 프록시(주황 구름)를 끄고 DNS만으로 둔다.
   - 있던 MX와 SPF는 지우지 않는다. 여기 값은 `send` 아래에 따로 들어간다.
   - `_dmarc` TXT가 없으면 `advice`의 값도 함께 넣으면 좋다. 지메일과 야후가 많이 보내는 곳에 요구한다.
5. 넣었다고 하면 `domains.verify {"domain":"example.com"}`. `missing`에 아직 확인되지 않은 것이 남는다. 몇 분에서 길면 하루 걸린다. 한 시간 뒤에도 그대로면 `missing`의 호스트와 값을 사용자가 넣은 것과 대조한다(`example.com.example.com`처럼 도메인이 두 번 붙는 실수가 가장 많다).
6. `ready`가 되면 `onboarding.test`로 사용자 본인에게 시험 메일을 보내고, 스팸함에 들어갔는지도 물어본다.

도메인이 없으면 하나 사는 것이 먼저다(1년에 1~2만 원쯤). `gmail.com`이나 `naver.com` 주소로는 Resend에서 보낼 수 없다. 개인 지메일로 몇 통 보내는 일이면 `google-workspace`를 쓴다.
