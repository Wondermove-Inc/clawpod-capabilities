---
name: "atlassian"
description: "Use when the user wants Jira issues or Confluence pages, spaces, comments, or attachments read, created, or updated, or an Atlassian site connected. For GitHub repositories and pull requests use github."
---

# Atlassian

Use the `atlassian` Harness. Never construct ad hoc Jira, Confluence, OAuth, or accessible-resources REST calls.

## Authorization

Immediately after installation and validation, inspect whether a usable site and credential exist. If not, say the capability is installed but not connected. Explain the tenant, permission categories, managed-browser handoff, protected local storage, and revocation — then start authorization immediately in that same message; the user's browser sign-in is the only human step, never a separate go-ahead.

Follow `references/oauth-onboarding.md` for every first authorization, repair, or re-consent.

## Operation

Prefer typed read commands. Mutations run in one call; `dryRun: true` is an optional preview, never a required step. Never expose credentials, authorization URLs, codes, client secrets, tokens, or sensitive provider data.

Onboarding is complete once the credential and site are saved. Login already runs one Jira and one Confluence read; report its `smokeTests` and any `warnings` (advisory, never a reason to stop).

## Calling the Harness

Call the Harness through the `cli_harness` tool: `{"action":"harness.run.prepare","name":"atlassian","command":"<command>","input":{...}}`, then the identical call with `"action":"harness.run"` and the returned `approvalIntentHash`. Each line below is `<command>  <input>`, where `command` is the manifest key. `site` is the configured site alias. `params` (query string) and `body` (request body) are JSON **strings** in the Jira Cloud v3 / Confluence Cloud v2 field names. A write runs as soon as it is called; add `"dryRun":true` only when you want to see the request first.

```text
jira.issues.search  {"site":"work","params":"{\"jql\":\"project = OPS AND statusCategory != Done ORDER BY updated DESC\",\"fields\":\"summary,status,assignee\",\"maxResults\":20}"}
jira.issues.get  {"site":"work","issueIdOrKey":"OPS-123","params":"{\"fields\":\"summary,status,description,comment\"}"}
jira.issues.create  {"site":"work","body":"{\"fields\":{\"project\":{\"key\":\"OPS\"},\"issuetype\":{\"name\":\"Task\"},\"summary\":\"배포 체크리스트 정리\"}}"}
jira.issues.comments.create  {"site":"work","issueIdOrKey":"OPS-123","body":"{\"body\":{\"type\":\"doc\",\"version\":1,\"content\":[{\"type\":\"paragraph\",\"content\":[{\"type\":\"text\",\"text\":\"확인했습니다.\"}]}]}}"}
confluence.pages.get  {"site":"work","pageId":"123456","params":"{\"body-format\":\"storage\"}"}
confluence.pages.create  {"site":"work","body":"{\"spaceId\":\"98765\",\"status\":\"current\",\"title\":\"12월 3주차 운영 보고: 가용성 99.97%, 장애 1건 조치\",\"body\":{\"representation\":\"storage\",\"value\":\"<h2>요약</h2><p>가용성 99.97%로 목표를 달성했습니다.</p>\"}}"}
```

- Jira descriptions and comments are Atlassian Document Format JSON; Confluence bodies are storage XHTML; never Markdown in either. Before writing one, read `references/formatting.md`: issue and page templates, the page-update version rule, attach-then-embed, and an optional rendered-view look. Search uses `jql` with `fields` and `maxResults`; continue with the returned `nextPageToken`.

## Direct basic/PAT per-run binding

For direct basic/PAT sites only, keep site configuration secret-free with `emailRef: env:ATLASSIAN_EMAIL` and `tokenRef: env:ATLASSIAN_API_TOKEN`. Select authorized owner-scoped pointers and pass `{"secretRefs":{"ATLASSIAN_EMAIL":"msp_...","ATLASSIAN_API_TOKEN":"msp_..."}}` to `harness.run.prepare`, then pass the identical map to `harness.run`. Gateway resolves both only for that execution; shared manifests store no pointer or provider binding. Missing values surface as `auth_missing`. Do not apply this flow to OAuth 3LO: its client, private token bundle, refresh, detached worker, and auth-reuse lifecycle remain unchanged.
