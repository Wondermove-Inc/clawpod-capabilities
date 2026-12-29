# 코드와 개발 기록

```bash
python3 $K add 결제 /workspace/shop /workspace/자료/설계문서        # 저장소와 문서를 한 그래프에
python3 $K impact 결제 chargeCard                                  # 바꾸면 닿는 함수, 주소, 화면, 시험 파일
python3 $K impact 결제 orders --steps 5                            # 표를 바꾸면
python3 $K flow 결제 PayButton                                     # 화면에서 서버, 표까지 가는 길 (주소나 함수에서 시작해도 된다)
python3 $K path 결제 "POST /orders" payments                       # 둘 사이의 가장 짧은 길
python3 $K show 결제 OrderService.create                           # 이 함수가 부르는 것과 부르는 곳
python3 $K sql 결제 "select object, count(distinct subject) n from fact where relation='부름' and nature='' group by 1 order by n desc limit 20"
```

**모델 없이 뽑는 것**: 파일 `정의` 함수·클래스·표, `불러옴`(파일, 바깥 패키지), `부름`, `물려받음`, `쓰는 표`(SQL 문장), `가리키는 표`(외래 키), `받는 주소`(함수·파일이 답하는 `POST /orders/{}`), `부르는 주소`(그 주소를 부르는 화면이나 서비스). `git`이 무시하는 파일은 빼고, 설정 파일은 글 검색만 된다. 코드가 바뀌면 `add`를 다시 한다.

- **믿을 만한 정도.** TypeScript·JavaScript는 큰 저장소 하나에서 컴파일러와 견주니 뽑은 부름의 99%가 맞고, 있는 부름의 91%를 찾았다. Python은 문법을 그대로 읽는다. 다른 언어(Java, Kotlin, C#, Go, Rust, PHP, Ruby, Swift, C·C++, Dart, Scala)는 모양으로 읽으므로 빠지는 것이 더 있고, `추측`이 붙은 부름은 확인해야 한다.
- **못 보는 것**: 문법 오류가 있는 파일(`add`가 알려 준다), 이름을 글자로 만들어 부르는 곳, 의존성 주입으로 바뀌는 구현, ORM이 숨긴 표, 메시지 큐 너머. 그래서 "모두"라고 답하기 전에 언제나 `scan 결제 chargeCard "charge_card"`로 글자로도 훑고, `impact`에 없던 파일은 연다. 아무도 부르지 않는다고 나와도 마찬가지다.
- 이름이 같은 함수가 여럿이면 `impact`가 알려 준다. `T123`이나 `chargeCard (shop/src/pay.ts)`처럼 온전한 이름으로 고른다.
- 코드에서는 `find`가 주는 파일을 다 열지 않는다. `flow`나 `impact`로 줄을 세운 다음, 답을 정하는 함수가 있는 파일만 연다.
- 고치기 직전에는 언제나 파일을 연다. 그래프는 어디를 열지 알려 주고, 고칠 줄은 지금의 파일이 정한다.

## "왜 이렇게 되어 있지"에 답하게 하기

코드에는 이유가 거의 없다. 이유가 있는 자료를 글로 옮겨 함께 넣으면, 문서에 나온 함수, 파일, 표, 주소 이름이 코드와 저절로 이어진다. 다만 `chargeCard`, `order_items`, `src/pay.ts`처럼 보통 낱말일 수 없는 이름만 그렇다. `orders` 같은 이름은 읽을 때 사실로 적어 준다.

```bash
git -C /workspace/shop log --since=1.year --no-merges --date=short --format='## %ad %h %s%n%an%n%b' --name-only > /workspace/자료/커밋.md
gh pr list -R 회사/shop --state merged --limit 200 --json number,title,body,author,mergedAt,files > /workspace/자료/PR.json
gh issue list -R 회사/shop --state all --limit 300 --json number,title,body,labels,createdAt,closedAt > /workspace/자료/이슈.json
```

설계 문서, ADR, 장애 보고서, 회의록도 같다. 이 글들은 다른 문서처럼 `plan`과 `read`로 읽는다. 좋은 이름과 관계:

| 이름 | 관계 |
|---|---|
| 결정, 장애, 이슈, 서비스, 팀, 사람 | 이유, 대신한 것, 바꾼 것(결정·PR → 함수나 파일의 온전한 이름), 원인(장애 → 함수·표·설정), 고친 PR, 맡은 사람(서비스 → 사람) `[하나]`, 기대는 서비스 |

커밋이 많으면 `read --about "결제 재시도 이유"`로 질문에 닿는 것부터 읽는다.

## 처음 보는 저장소를 익힐 때

1. `themes`: 함께 움직이는 덩어리. 이름을 붙이면 구조 설명의 차례가 된다.
2. 위의 `sql`로 가장 많이 불리는 함수, `select object, count(*) from fact where relation='쓰는 표' group by 1 order by 2 desc`로 중심이 되는 표.
3. 중심 파일 몇 개와 README, 설계 문서를 `open`으로 읽고 설명한다. 그림은 `map --around 이름`, 다듬은 구성도는 `diagram`.
