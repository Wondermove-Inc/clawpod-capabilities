#!/usr/bin/env python3
import json
from pathlib import Path

ROOT=Path(__file__).parents[1]
COMMANDS={
 "onboarding":(["state"],['readOnly']),"status":(["state"],['readOnly']),
 "verify":(["baseUrl","timeout","retries"],['readOnly','secretUse','authReuse']),
 "domains.list":(["baseUrl","timeout","retries"],['readOnly','secretUse','authReuse']),"readiness":(["baseUrl","timeout","retries"],['readOnly','secretUse','authReuse']),
 "sender.readiness":(["baseUrl","timeout","retries","from"],['readOnly','secretUse','authReuse']),
 "onboarding.test":(["baseUrl","timeout","retries","from","to","state"],['externalSideEffect','humanAccountAction','secretUse','authReuse']),
 "preview":(["from","to","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers"],['readOnly']),
 "send":(["baseUrl","timeout","retries","from","to","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers","dryRun","idempotencyKey"],['externalSideEffect','humanAccountAction','secretUse','authReuse']),
 "bulk.send":(["baseUrl","timeout","retries","from","to","recipientsFile","subject","text","html","textFile","htmlFile","previewDir","replyTo","cc","bcc","attachment","attachments","headers","dryRun","idempotencyKey","batchSize","concurrency","ratePerSecond"],['externalSideEffect','humanAccountAction','secretUse','authReuse'])}
FLAGS={"baseUrl":"--base-url","timeout":"--timeout","retries":"--retries","from":"--from","to":"--to","subject":"--subject","text":"--text","html":"--html","textFile":"--text-file","htmlFile":"--html-file","previewDir":"--preview-dir","replyTo":"--reply-to","cc":"--cc","bcc":"--bcc","attachment":"--attachment","attachments":"--attachments","headers":"--headers","recipientsFile":"--recipients-file","dryRun":"--dry-run","idempotencyKey":"--idempotency-key","batchSize":"--batch-size","concurrency":"--concurrency","ratePerSecond":"--rate-per-second","state":"--state"}
NUM={"timeout","retries","batchSize","concurrency","ratePerSecond"}; BOOL={"dryRun"}; PATH={"attachment","recipientsFile","state","textFile","htmlFile","previewDir"}
required={"sender.readiness":{"from"},"onboarding.test":{"from","to","state"},"preview":{"from","to","subject"},"send":{"from","to","subject"},"bulk.send":{"from","subject"}}
out={"type":"object","required":["schema_version","ok","command","request_id","effects","retry","warnings"],"properties":{"schema_version":{"type":"string"},"ok":{"type":"boolean"},"command":{"type":"string"},"request_id":{"type":"string"},"effects":{"type":"object"},"retry":{"type":"object"},"warnings":{"type":"array"},"data":{},"error":{"type":"object"}},"additionalProperties":False}
commands={}
for name,(args,safety) in COMMANDS.items():
 props={}; amap=[]
 for arg in args:
  typ="boolean" if arg in BOOL else "number" if arg in NUM else "string"
  props[arg]={"type":typ}
  item={"arg":arg,"type":"booleanFlag" if arg in BOOL else "option","flag":FLAGS[arg],"valueType":typ,"optional":arg not in required.get(name,set())}
  if arg in PATH: item["valueType"]="path"; item["pathRole"]="output" if (arg=="state" and name=="onboarding.test") or arg=="previewDir" else "input"
  amap.append(item)
 commands[name]={"description":name.replace("."," ")+" via the Resend HTTPS API.","baseArgv":[name],"safetyClasses":safety,"inputSchema":{"type":"object","required":sorted(required.get(name,set())),"properties":props,"additionalProperties":False},"outputSchema":out,"argMap":amap}
manifest={"schemaVersion":1,"kind":"openclaw.harness.v1","name":"resend-email","title":"Resend Email","description":"Use when the user wants email sent through Resend, such as notifications, reports, newsletters, attachments, or per-recipient bulk sends, or a Resend sender connected. For reading a Gmail inbox use google-workspace.","version":"0.2.0","entrypoint":"./resend_email.py","packageRoot":".","execution":{"cwd":".","timeoutMs":120000,"requiresJson":True},"whenToUse":["Verify a Resend sender","Preview a transactional email","Send this report email retry-safely"],"capabilities":["resend-https-api","gateway-memory-secret-injection","protected-secret-handoff","resend-dev-test-sender","per-recipient-bulk","stable-json-redaction"],"authModel":{"type":"bearer-token-protected-injection","storesSecrets":False,"requiresHumanAccount":True},"commands":commands}
(ROOT/"harness.json").write_text(json.dumps(manifest,indent=2)+"\n")
