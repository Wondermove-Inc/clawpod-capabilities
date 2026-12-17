# Writing issues and pull requests

The title and body are what reviewers read first; the dry run echoes both under `preview.content`, so read them there as the final text before confirming. `[REDACTED]` in the preview marks a secret-looking string that will be posted as written; remove real secrets before confirming. Write in the language of the repository's existing issues and PRs (check `issue.list` / `pr.list`); Korean teams usually write Korean with English code identifiers.

## Rules

- Title: what changes or what is broken, specific enough to find later. Issue: `로그인 실패 시 영어 오류 메시지가 노출됨`. PR: `로그인 오류 메시지를 한국어로 표시`. Use the repository's prefix convention (`fix:`, `[web]`) only if its history uses one.
- Body is GitHub Markdown: `##` sections, lists, task lists, fenced code with a language, tables for comparisons. Link issues as `#123` and use `Closes #123` in a PR so merging closes it.
- Facts only: exact versions, commands, error text in a code block, numbers with how they were measured. Write "확인하지 못함" for anything not checked; never claim tests passed that you did not run.
- Pass the body with real newlines (a JSON string with `\n`), not literal `\n` characters.

## Issue (bug)

```markdown
## 현상
로그인에 실패하면 한국어 UI에서도 `Invalid credentials` 영어 메시지가 나옵니다.

## 재현 절차
1. 브라우저 언어를 한국어로 설정
2. https://app.example.com/login 에서 틀린 비밀번호로 로그인

## 기대 결과
"아이디 또는 비밀번호가 올바르지 않습니다."가 표시됩니다.

## 환경
- 웹 2.14.0 (main@a1b2c3d), Chrome 131, macOS 15
- 로그: `auth/login 401 {"code":"INVALID_CREDENTIALS"}`

## 참고
번역 키 `auth.invalid_credentials`가 `ko.json`에 없습니다.
```

## Pull request

```markdown
## 요약
로그인 실패 메시지를 번역 키로 바꿔 한국어 UI에서 한국어로 표시합니다. Closes #412

## 변경 내용
- `LoginForm.tsx`: 서버 오류 코드를 번역 키로 매핑
- `ko.json`, `en.json`: `auth.invalid_credentials` 추가

## 확인한 것
- [x] `pnpm test auth` 통과 (23개)
- [x] 한국어·영어 UI에서 틀린 비밀번호로 로그인해 메시지 확인
- [ ] 일본어 번역은 이 PR 범위 밖

## 리뷰 포인트
오류 코드가 없는 응답은 기존 영어 메시지를 그대로 씁니다(`LoginForm.tsx` 48행).
```

## English example

```markdown
## Summary
Show login failure messages through translation keys so the Korean UI no longer shows English text. Closes #412

## Changes
- `LoginForm.tsx`: map server error codes to translation keys
- `ko.json`, `en.json`: add `auth.invalid_credentials`

## Testing
- [x] `pnpm test auth` passes (23 tests)
- [x] Checked the message in the Korean and English UI with a wrong password
```

## Comments and reviews

One point per comment, with the file and line, what is wrong, and the suggested fix. A review verdict (`--review approve|request-changes|comment`) states the reason in the first sentence.
