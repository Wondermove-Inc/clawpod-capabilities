# Writing Jira issues and Confluence pages

Jira text fields take Atlassian Document Format (ADF) JSON. Confluence pages take storage format (XHTML with `ac:`/`ri:` macros). Both are structure, not text: Markdown characters (`**`, `##`, `- `, `|---|`, backticks) are shown literally to readers. Build real headings, lists, tables, and code blocks with the nodes below.

## Content

- Title or summary states the subject and the result or ask: `결제 API 지연 장애(12/15 02:10~02:34 KST) 원인과 재발 방지`, not `장애 보고`.
- First paragraph: the conclusion or the decision needed, with an owner and a date.
- Numbers carry source and time. Times in KST. People as mentions only when you know their account ID.
- Issue description order: 배경 → 현상(재현 절차) → 기대 결과 → 완료 조건. Page order: 요약 → 상세 → 결정·후속 조치 표.

## Jira issue (ADF)

`jira.issues.create` body; the same `description` shape works in `jira.issues.update` (`{"fields":{"description":...}}`) and `content` in `jira.issues.comments.create` (`{"body":{"type":"doc",...}}`).

```json
{"fields":{
 "project":{"key":"OPS"},"issuetype":{"name":"Task"},
 "summary":"결제 API 지연 장애(12/15) 재발 방지: DB 커넥션 풀 상향과 지연 경보 추가",
 "labels":["incident-followup"],
 "description":{"type":"doc","version":1,"content":[
  {"type":"heading","attrs":{"level":3},"content":[{"type":"text","text":"배경"}]},
  {"type":"paragraph","content":[{"type":"text","text":"12/15 02:10~02:34 KST(24분) 결제 API p95 응답 시간이 4.8초까지 올랐습니다. 원인은 DB 커넥션 풀 고갈입니다(출처: 운영 대시보드)."}]},
  {"type":"heading","attrs":{"level":3},"content":[{"type":"text","text":"할 일"}]},
  {"type":"bulletList","content":[
   {"type":"listItem","content":[{"type":"paragraph","content":[{"type":"text","text":"커넥션 풀 최대값 50 → 80 상향"}]}]},
   {"type":"listItem","content":[{"type":"paragraph","content":[{"type":"text","text":"p95 2초 초과 5분 지속 시 경보"}]}]}]},
  {"type":"heading","attrs":{"level":3},"content":[{"type":"text","text":"완료 조건"}]},
  {"type":"table","attrs":{"isNumberColumnEnabled":false,"layout":"default"},"content":[
   {"type":"tableRow","content":[
    {"type":"tableHeader","content":[{"type":"paragraph","content":[{"type":"text","text":"항목"}]}]},
    {"type":"tableHeader","content":[{"type":"paragraph","content":[{"type":"text","text":"기준"}]}]}]},
   {"type":"tableRow","content":[
    {"type":"tableCell","content":[{"type":"paragraph","content":[{"type":"text","text":"부하 시험 p95"}]}]},
    {"type":"tableCell","content":[{"type":"paragraph","content":[{"type":"text","text":"300ms 이하"}]}]}]}]},
  {"type":"paragraph","content":[{"type":"text","text":"설정 변경: "},{"type":"text","text":"db.pool.max=80","marks":[{"type":"code"}]},{"type":"text","text":" · 담당: 운영팀 · 기한: "},{"type":"text","text":"12/18(금)","marks":[{"type":"strong"}]}]}
 ]}}}
```

Rules ADF enforces: every `text` node is non-empty; list items and table cells wrap their text in a `paragraph`; marks are `strong`, `em`, `code`, `strike`, `underline`, `link` (`{"type":"link","attrs":{"href":"https://..."}}`); a code block is `{"type":"codeBlock","attrs":{"language":"bash"},"content":[{"type":"text","text":"..."}]}`.

## Confluence page (storage format)

`confluence.pages.create` body `{"spaceId":"<id>","status":"current","title":"...","body":{"representation":"storage","value":"<storage XHTML>"}}`. The value:

```html
<ac:structured-macro ac:name="info"><ac:rich-text-body><p><strong>요약:</strong> 12/15 결제 API 지연(24분)의 원인은 DB 커넥션 풀 고갈이며, 풀 상향과 경보 추가로 12/18까지 재발을 막습니다.</p></ac:rich-text-body></ac:structured-macro>
<ac:structured-macro ac:name="toc"><ac:parameter ac:name="maxLevel">2</ac:parameter></ac:structured-macro>
<h2>타임라인 (KST)</h2>
<table><colgroup><col style="width:140px"/><col/></colgroup><tbody>
<tr><th>시각</th><th>내용</th></tr>
<tr><td>02:10</td><td>p95 응답 시간 경보 없음, 고객 문의 접수</td></tr>
<tr><td>02:21</td><td>DB 커넥션 풀 고갈 확인</td></tr>
<tr><td>02:34</td><td>풀 재시작 후 정상화</td></tr>
</tbody></table>
<h2>원인</h2>
<p>배치 작업과 결제 트래픽이 겹쳐 커넥션 50개가 모두 사용 중이었습니다. 설정값은 <code>db.pool.max=50</code>입니다.</p>
<h2>후속 조치</h2>
<ul><li>커넥션 풀 50 → 80 상향 (OPS-123, 운영팀, 12/18)</li><li>p95 2초 초과 경보 추가 (OPS-124, 운영팀, 12/18)</li></ul>
<ac:structured-macro ac:name="code"><ac:parameter ac:name="language">bash</ac:parameter><ac:plain-text-body><![CDATA[kubectl -n pay rollout restart deploy/pay-api]]></ac:plain-text-body></ac:structured-macro>
<p>상태: <ac:structured-macro ac:name="status"><ac:parameter ac:name="colour">Green</ac:parameter><ac:parameter ac:name="title">조치 중</ac:parameter></ac:structured-macro></p>
```

It must be well-formed XML: close every tag, `<br/>` and `<col/>` self-closed, `&` written as `&amp;`. Check before sending: `python3 -c "import sys,xml.dom.minidom as m; m.parseString('<r xmlns:ac=\"a\" xmlns:ri=\"r\">'+open(sys.argv[1]).read()+'</r>')" page.xml`.

## Updating a page

`confluence.pages.update` replaces the whole body and needs the next version number:

1. `confluence.pages.get  {"site":"work","pageId":"<id>","params":"{\"body-format\":\"storage\"}"}` → read `version.number` (say 7) and the current `body.storage.value`.
2. Edit that value (keep everything you did not mean to change), then `confluence.pages.update  {"site":"work","pageId":"<id>","body":"<JSON string of the object below>","dryRun":true}` with body `{"id":"<id>","status":"current","title":"<title>","version":{"number":8,"message":"후속 조치 상태 갱신"},"body":{"representation":"storage","value":"..."}}`.
3. A version conflict (409) means someone edited it in between: get again, reapply your edit, use the new number + 1.

## Images and files

Confluence: attach first, then embed by file name, then update the page (re-read the version right before updating):

```text
confluence.attachments.add  {"site":"work","pageId":"<id>","transferRoot":"/workspace/out","inputPath":"/workspace/out/latency.png","dryRun":true}
```

```html
<ac:image ac:width="760" ac:alt="결제 API p95 응답 시간, 12/15 01:30~03:00 KST"><ri:attachment ri:filename="latency.png"/></ac:image>
```

Jira: `jira.issues.attachments.add` with `issueIdOrKey`, `transferRoot`, and an absolute `inputPath` inside it (the Gateway resolves relative paths against the harness folder). ADF media nodes need a Media Services ID that this call does not return, so name the attached file in the text ("첨부 latency.png 참조") instead of embedding it.

## Look at the result

After every create or update, read back the rendered form and look at it:

- Confluence: `mkdir -p /workspace/out`, then `confluence.pages.get` with `params` `{"body-format":"view"}`; save `body.view.value` into `/workspace/out/view.html` with `<!doctype html><html lang="ko"><meta charset="utf-8"><body style="max-width:900px;margin:24px auto;font-family:'Noto Sans KR','Noto Sans CJK KR',sans-serif;line-height:1.6;word-break:keep-all;overflow-wrap:anywhere">` around it, render `chromium --headless --no-sandbox --screenshot=/workspace/out/view.png --window-size=1000,1600 file:///workspace/out/view.html`, and open the PNG.
- Jira: `jira.issues.get` with `params` `{"expand":"renderedFields","fields":"summary,description"}`; render `renderedFields.description` the same way.

Check: headings and tables are real (no literal `**`, `#`, `|`), Korean shows without boxes, the summary is first, images appear. Fix and update again if not; report the page or issue link only after this.
