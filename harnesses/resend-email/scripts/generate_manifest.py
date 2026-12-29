#!/usr/bin/env python3
import json
from pathlib import Path

ROOT=Path(__file__).parents[1]
CALL=["baseUrl","timeout","retries"]; READS=['readOnly','secretUse','authReuse']; SENDS=['externalSideEffect','humanAccountAction','secretUse','authReuse']
COMMANDS={
 "onboarding":(["state"],['readOnly']),"status":(["state"],['readOnly']),
 "verify":(["baseUrl","timeout","retries"],['readOnly','secretUse','authReuse']),
 "domains.list":(["baseUrl","timeout","retries"],['readOnly','secretUse','authReuse']),"readiness":(["baseUrl","timeout","retries"],['readOnly','secretUse','authReuse']),
 "sender.readiness":(["baseUrl","timeout","retries","from"],['readOnly','secretUse','authReuse']),
 "onboarding.test":(["baseUrl","timeout","retries","from","to","state"],['externalSideEffect','humanAccountAction','secretUse','authReuse']),
 "preview":(["from","to","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers"],['readOnly']),
 "send":(["baseUrl","timeout","retries","from","to","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers","scheduledAt","timezone","dryRun","idempotencyKey"],['externalSideEffect','humanAccountAction','secretUse','authReuse']),
 "bulk.send":(["baseUrl","timeout","retries","from","to","recipientsFile","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers","dryRun","idempotencyKey","excludeFile","scheduledAt","timezone","batchSize","concurrency","ratePerSecond"],SENDS),
 "emails.report":([*CALL,"ids","idempotencyKey","limit","outFile"],READS),
 "emails.cancel":([*CALL,"ids","idempotencyKey"],SENDS),
 "emails.reschedule":([*CALL,"ids","idempotencyKey","scheduledAt","timezone"],SENDS),
 "domains.add":([*CALL,"domain","region","receiving"],SENDS),"domains.verify":([*CALL,"domain"],SENDS),
 "suppressions.list":([*CALL,"origin","limit","outFile"],READS),
 "suppressions.add":([*CALL,"to","recipientsFile"],SENDS),"suppressions.remove":([*CALL,"to","recipientsFile"],SENDS),
 "inbox.list":([*CALL,"to","limit"],READS),"inbox.get":([*CALL,"id","outDir"],READS),
 "inbox.reply":([*CALL,"id","from","to","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers","scheduledAt","timezone","dryRun","idempotencyKey"],SENDS),
 "api.request":([*CALL,"method","path","body","bodyFile","idempotencyKey","outFile"],SENDS)}
WHAT={"bulk.send":"Send one mail per person of a list, with merge fields; running it again reaches nobody twice.","send":"Send one mail, now or at scheduledAt.","preview":"Write preview.html of a mail without sending it.",
 "emails.report":"What became of sent mail: arrived, bounced, marked as spam. Of a mailing (idempotencyKey), of ids, or of the latest mails.","emails.cancel":"Take back scheduled mail that has not gone out yet.","emails.reschedule":"Move scheduled mail to another time.",
 "domains.add":"Register a sending domain (or look up a registered one) and list the DNS records to enter.","domains.verify":"Have Resend check the DNS records of a domain and list what is still missing.",
 "suppressions.list":"Addresses Resend no longer sends to because they bounced, complained or were added by hand.","suppressions.add":"Never send to these addresses again, from any mailing.","suppressions.remove":"Send to these addresses again.",
 "inbox.list":"Latest mail received at a Resend domain.","inbox.get":"Read one received mail; outDir saves its text and attachments.","inbox.reply":"Answer a received mail in the same thread.",
 "api.request":"Any other call of the Resend API: contacts, segments, topics, broadcasts, templates, automations, webhooks, metrics, usage."}
FLAGS={"baseUrl":"--base-url","timeout":"--timeout","retries":"--retries","from":"--from","to":"--to","subject":"--subject","text":"--text","html":"--html","textFile":"--text-file","htmlFile":"--html-file","previewDir":"--preview-dir","replyTo":"--reply-to","cc":"--cc","bcc":"--bcc","attachment":"--attachment","attachments":"--attachments","headers":"--headers","recipientsFile":"--recipients-file","dryRun":"--dry-run","idempotencyKey":"--idempotency-key","batchSize":"--batch-size","concurrency":"--concurrency","ratePerSecond":"--rate-per-second","state":"--state",
 "scheduledAt":"--scheduled-at","timezone":"--timezone","excludeFile":"--exclude-file","ids":"--ids","limit":"--limit","outFile":"--out-file","outDir":"--out-dir","id":"--id","domain":"--domain","region":"--region","receiving":"--receiving","origin":"--origin","method":"--method","path":"--path","body":"--body","bodyFile":"--body-file"}
NUM={"timeout","retries","batchSize","concurrency","ratePerSecond","limit"}; BOOL={"dryRun","receiving"}; PATH={"excludeFile","outFile","outDir","bodyFile","attachment","recipientsFile","state","textFile","htmlFile","previewDir"}
required={"sender.readiness":{"from"},"onboarding.test":{"from","to","state"},"preview":{"from","to","subject"},"send":{"from","to","subject"},"bulk.send":{"from","subject"},"emails.reschedule":{"scheduledAt"},"domains.add":{"domain"},"domains.verify":{"domain"},"inbox.get":{"id"},"inbox.reply":{"id","from"},"api.request":{"path"}}
out={"type":"object","required":["schema_version","ok","command","request_id","effects","retry","warnings"],"properties":{"schema_version":{"type":"string"},"ok":{"type":"boolean"},"command":{"type":"string"},"request_id":{"type":"string"},"effects":{"type":"object"},"retry":{"type":"object"},"warnings":{"type":"array"},"data":{},"error":{"type":"object"}},"additionalProperties":False}
commands={}
for name,(args,safety) in COMMANDS.items():
 props={}; amap=[]
 for arg in args:
  typ="boolean" if arg in BOOL else "number" if arg in NUM else "string"
  props[arg]={"type":typ}
  item={"arg":arg,"type":"booleanFlag" if arg in BOOL else "option","flag":FLAGS[arg],"valueType":typ,"optional":arg not in required.get(name,set())}
  if arg in PATH: item["valueType"]="path"; item["pathRole"]="output" if (arg=="state" and name=="onboarding.test") or arg in {"previewDir","outFile","outDir"} else "input"
  amap.append(item)
 commands[name]={"description":WHAT.get(name) or name.replace("."," ")+" via the Resend HTTPS API.","baseArgv":[name],"safetyClasses":safety,"inputSchema":{"type":"object","required":sorted(required.get(name,set())),"properties":props,"additionalProperties":False},"outputSchema":out,"argMap":amap}
manifest={"schemaVersion":1,"kind":"openclaw.harness.v1","name":"resend-email","title":"Resend Email","description":"Use when business email has to be written, designed, sent or scheduled with Resend: orders, invoices, notices, invitations, follow-ups, one mail per person of a list; also delivery results and connecting a sending domain. For a Gmail inbox use google-workspace.","version":"0.3.0","entrypoint":"./resend_email.py","packageRoot":".","execution":{"cwd":".","timeoutMs":120000,"requiresJson":True},"whenToUse":["Send this quote to the customer by email", "Mail an invitation to everyone on this list tomorrow at 9", "Which of yesterday's mails did not arrive?", "Connect our company domain so we can send mail from it"],"capabilities":["resend-https-api","gateway-memory-secret-injection","protected-secret-handoff","resend-dev-test-sender","per-recipient-bulk","scheduled-send","delivery-report","domain-setup","inbox-reply","stable-json-redaction"],"authModel":{"type":"bearer-token-protected-injection","storesSecrets":False,"requiresHumanAccount":True},"commands":commands}
(ROOT/"harness.json").write_text(json.dumps(manifest,indent=2)+"\n")
