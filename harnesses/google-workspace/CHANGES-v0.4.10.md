# 0.4.10 — writes run in one call

- No write needs `dryRun` and `confirm` any more. `dryRun` stays as an optional preview. A `confirm` that is unknown, expired or no longer matches is a `CONFIRM_IGNORED` warning; one that already ran returns `ALREADY_RUN`, so a retried call does not send the same mail twice.
- `sendUpdates`, `sendNotifications` and `sendNotificationEmail` are optional: Google's default applies, with a `DEFAULT_USED` warning.
- Watch channels use the address or topic given in the call.
- `inputPath`, `outputPath` and attachments may be any readable or writable path; missing output folders are created.
