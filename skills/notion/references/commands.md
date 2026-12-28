# Commands

| To | Command |
|---|---|
| Find | `search.query` (titles only; content of an entry with `page.retrieve_markdown`), `resolve.url` |
| Read a page | `page.retrieve_markdown`, properties with `page.retrieve` |
| Read a database | `database.retrieve` gives its `data_sources`; columns with `data_source.retrieve`; entries with `data_source.query` (`allPages`, filters and sorts in `body`) |
| Make | `markdown.page.create`, `database.create`, `view.create`, `api.run` for several things at once |
| Change text | `markdown.page.update` |
| Change an entry | `page.properties.update`; columns with `data_source.schema.update`; view with `view.update` |
| Move, remove, bring back | `page.move`, `page.archive`, `page.restore` |
| Talk | `comment.list` (`id`), `comment.create_page`, `comment.reply`, `comment.update`, `comment.delete` |
| Files | `api.run` with a step `{"name":"file","upload":"/abs/report.pdf"}`, then `{"type":"file_upload","file_upload":{"id":"${file.id}"}}` in a files column, cover, icon or picture block; as large as the workspace plan allows |
| Webhooks | `webhook.signature.verify`, `webhook.event.parse` |
| Anything else | `api.request {"method","path","query","body"}` |

## Change an entry the user names
`search.query` or `database.retrieve` → `data_source.query` with a filter on the title (`{"property":"품목","title":{"contains":"버터"}}`) → `page.properties.update`. When something is replaced (another supplier, another person) and old entries still belong to the former one, add a new entry and move only the open ones; rename only when it is the same thing under a new name.

## Many changes at once
Write a plan and hand it to `api.run` instead of one call for each entry:

```json
{"steps":[
 {"name":"a","method":"PATCH","path":"/pages/<id>","body":{"properties":{"상태":{"status":{"name":"완료"}}}}},
 {"name":"n","method":"POST","path":"/pages","body":{"parent":{"data_source_id":"<id>"},"properties":{"할 일":{"title":[{"text":{"content":"공지 올리기"}}]}}}},
 {"name":"c","method":"POST","path":"/comments","body":{"parent":{"page_id":"${n.id}"},"rich_text":[{"text":{"content":"회의에서 나온 일입니다"}}]}}
]}
```
`${step.path.0.id}` takes a value from an earlier answer, `$${…}` is the text itself. The progress is in `<plan>.state.json`.

## Filters
```json
{"and":[{"property":"마감","date":{"on_or_before":"2027-01-08"}},{"property":"상태","status":{"group_does_not_equal":"Complete"}}]}
```
`select`/`status` `equals` (also a list), `relation` `contains`, `people` `contains` (`"me"`), `rich_text` `contains`, `number` `greater_than`, `date` `this_week` `next_week` `past_month` `{}`. Status groups are `To-do`, `In progress`, `Complete`.

## Views
Names of columns are accepted in `properties`, filters and sorts; `group_by`, `date_property_id` and chart axes want the id from `data_source.retrieve` (the kit looks it up). A new database has one view, "Default view"; the last view cannot be removed.

## Good to know
- A connection sees only the pages it was given ("could not find" usually means that): the user adds it at the page, ••• → Connections, or in the developer portal under Content access.
- About three requests a second; the Harness waits when Notion asks for it.
- Dates with time carry the offset: `2027-01-04T14:00:00+09:00`.
