# Tavily (선택)

없어도 조사는 된다. 검색 결과가 자주 얕거나 여러 페이지를 한 번에 뽑아야 할 때 도움이 된다.

1. `mcporter list tavily`에 도구가 보이면 이미 연결된 것이다.
2. 키가 없으면 사용자에게 https://app.tavily.com 의 API 키를 한 번 받아 `TAVILY_API_KEY`라는 비밀값(`memory_secret`)으로 보관하고, 실행할 때 `exec.useSecrets`로 `env:TAVILY_API_KEY`에 넣는다. 키를 대화에 되풀이하거나 파일에 적지 않는다.
3. 등록하고 확인한다. 설정에는 변수 이름만 들어간다.

```bash
mcporter config add tavily https://mcp.tavily.com/mcp/ --header 'Authorization=Bearer ${TAVILY_API_KEY}' --scope home
mcporter list tavily --schema
mcporter call tavily.tavily_search query="온라인쇼핑동향 2026년 10월" max_results=5
```

`tavily_search`는 찾기, `tavily_extract`는 아는 주소의 본문 뽑기에 쓴다. `tavily_research`는 오래 걸리고 비용이 크므로 넓은 주제의 첫 탐색에만 쓴다. 돌아온 요약은 단서일 뿐이니 원문을 연다. 실패하면 한 번만 다시 해 보고 `web_search`·`web_fetch`·`browser`로 계속한다. 연결을 끊을 때는 `mcporter config remove tavily`.
