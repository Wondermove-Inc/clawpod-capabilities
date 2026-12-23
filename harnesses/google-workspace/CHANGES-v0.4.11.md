# 0.4.11 — large bodies, drafts, calendar and vacation fields

- `inputPath` on a command that takes a JSON body now supplies that body from a file (an array runs the command once per item). A generated Docs, Sheets or Slides `batchUpdate` is 60-200 KB; one argv entry on Linux ends at 128 KB. Keys given in `body` win over the file. Upload commands keep `inputPath` as the media file.
- `outputPath` on a command that returns JSON saves the result to that file and returns its top-level scalars. A failed save only warns: the call already happened.
- `gmail.drafts.create|update` wrap the message as the Draft resource requires, and `gmail.drafts.send` posts `{"id": draftId}` to `/drafts/send`. Before this, all three sent requests Gmail does not accept.
- `gmail.messages.insert` posts to `/messages`; `drive.files.empty-trash` deletes `/files/trash`.
- `drive.files.move|trash|untrash` no longer demand an empty `body`.
- Calendar events accept `colorId`, `reminders`, `attachments` (with `supportsAttachments`), `eventType` with focus time, out of office and working location, guest permissions and `responseStatus`.
- `gmail.settings.update` uses Google's names: `enableAutoReply`, `restrictToDomain`, `displayLanguage`, `autoExpunge`, `maxFolderSize`.
- Google's own error sentence is returned in `error.details.providerMessage`.
- The process limit is 60 s instead of 10 s (Drive conversions and large updates were killed after Google had accepted them), and `batchUpdate` has no local cap on the number of requests.
- Nothing is done twice. A mutating POST is no longer retried after a 5xx or a lost connection (it reports `AMBIGUOUS_COMMIT`; only a 429 or a refused connection is repeated), except an event with its own `id`, which Google creates at most once. An event that already exists comes back with an `ALREADY_EXISTS` warning instead of an error.
- Running the same list file again within 24 hours skips the items that succeeded (`ALREADY_DONE`, counted as `skipped`, with one `LIST_ITEMS_SKIPPED` warning at the top) and does not repeat the ones without a clear answer. A new `idempotencyKey` on the list repeats it on purpose.
- A timeout or dropped connection is reported as `TIMEOUT`, `NETWORK_ERROR` or `AMBIGUOUS_COMMIT`, not `INVALID_ARGUMENT`, and no longer ends a list halfway.
- When Google refuses one request of a `batchUpdate`, `error.details.request` shows it and `tryNext` names the option of the skill's scripts that avoids it.
- `recurrence` accepts parameters, e.g. `EXDATE;TZID=Asia/Seoul:20270208T100000`.
