from __future__ import annotations
import base64, hashlib, json, mimetypes, os, re, time, uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from urllib.parse import quote
from pathlib import Path
from .auth import CredentialProvider,AuthError
from .catalog import catalog,operation,preflight,service_for,OperationError
from .mime import compose_message
from .security import atomic_write,digest,redact,safe_path,append_audit,canonical
from .transport import Transport,ScriptedTransport,HTTPError,retry_request
from .validation import validate,ValidationError
from .scopes import enforce,missing_scopes,required_scopes
from .state import issue_preview,check_confirm,list_done,list_mark,idempotency_lookup,idempotency_store,bind_token,unbind_token,token_context,transfer_load,transfer_store
from .bindings import (BindingError,binding_root,ensure_root,list_bindings,normalize_alias,resolve_binding,
 plan_import,import_binding,plan_rename,rename_binding,plan_remove,remove_binding,
 register_staged_binding)
from .migration import plan_migration,apply_migration
from .high_level_reads import normalize as normalize_high_level

# Python before 3.13 does not know the OOXML types; Drive needs them to convert uploads to Docs/Sheets/Slides.
_MEDIA_TYPES={".docx":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",".xlsx":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",".pptx":"application/vnd.openxmlformats-officedocument.presentationml.presentation",".md":"text/markdown"}
def media_type(source:Path,metadata:dict|None)->str:
 """MIME type of the uploaded bytes; a google-apps metadata mimeType is the conversion target, not the media type."""
 declared=(metadata or {}).get("mimeType") or ""
 if declared and not declared.startswith("application/vnd.google-apps.") and not any(c in declared for c in "\r\n"):return declared
 return _MEDIA_TYPES.get(source.suffix.lower()) or mimetypes.guess_type(source.name)[0] or "application/octet-stream"

EXIT={"INVALID_ARGUMENT":2,"INVALID_MIME":2,"INVALID_TIME_ZONE":2,"INVALID_RECURRENCE":2,"AUTH_REQUIRED":3,"AUTH_EXPIRED":3,"ACCOUNT_NOT_FOUND":3,"ACCOUNT_REQUIRED":3,"BINDING_NOT_FOUND":3,"BINDING_AMBIGUOUS":3,"BINDING_IDENTITY_MISMATCH":3,"INSUFFICIENT_SCOPE":4,"PERMISSION_DENIED":4,"ALREADY_RUN":4,"BINDING_PERMISSION_DENIED":4,"BINDING_PERMISSION_INSECURE":4,"NOT_FOUND":5,"CONFLICT":6,"BINDING_CONFLICT":6,"MIGRATION_CONFLICT":6,"PRECONDITION_FAILED":6,"SYNC_TOKEN_EXPIRED":6,"IDEMPOTENCY_CONFLICT":6,"QUOTA_EXCEEDED":7,"RATE_LIMITED":7,"TRANSIENT":8,"TIMEOUT":8,"NETWORK_ERROR":8,"BINDING_LOCK_TIMEOUT":8,"PARTIAL_FAILURE":9,"AMBIGUOUS_COMMIT":9,"LOCAL_IO_ERROR":10,"CHECKSUM_MISMATCH":10,"BINDING_PATH_UNSAFE":10,"BINDING_REGISTRY_CORRUPT":10,"BINDING_SCHEMA_UNSUPPORTED":11,"MIGRATION_REQUIRED":11,"LOGIN_DETACHED_REQUIRED":11,"JOB_NOT_FOUND":5,"JOB_STALE":6,"JOB_CONFLICT":6,"WORKER_DIED":8,"CANCELLED":6,"PROVIDER_ERROR":11,"UNSUPPORTED_BY_PROVIDER":11,"UNSUPPORTED_BY_CONTRACT":11,"INTERNAL_ERROR":12}
SCOPES={"identity":["openid","email"],"workspace-max":["https://mail.google.com/","https://www.googleapis.com/auth/gmail.settings.basic","https://www.googleapis.com/auth/gmail.settings.sharing","https://www.googleapis.com/auth/calendar","https://www.googleapis.com/auth/drive","https://www.googleapis.com/auth/documents","https://www.googleapis.com/auth/spreadsheets","https://www.googleapis.com/auth/presentations"],"gmail-read":["https://www.googleapis.com/auth/gmail.readonly"],"gmail-compose":["https://www.googleapis.com/auth/gmail.compose"],"gmail-modify":["https://www.googleapis.com/auth/gmail.modify"],"gmail-settings":["https://www.googleapis.com/auth/gmail.settings.basic"],"calendar-read":["https://www.googleapis.com/auth/calendar.readonly"],"calendar-events":["https://www.googleapis.com/auth/calendar.events"],"drive-file":["https://www.googleapis.com/auth/drive.file"],"drive-read":["https://www.googleapis.com/auth/drive.readonly"],"drive-manage":["https://www.googleapis.com/auth/drive"],"docs-read":["https://www.googleapis.com/auth/documents.readonly"],"docs-edit":["https://www.googleapis.com/auth/documents"],"sheets-read":["https://www.googleapis.com/auth/spreadsheets.readonly"],"sheets-edit":["https://www.googleapis.com/auth/spreadsheets"],"slides-read":["https://www.googleapis.com/auth/presentations.readonly"],"slides-edit":["https://www.googleapis.com/auth/presentations"]}

def now(): return datetime.now(timezone.utc).isoformat().replace("+00:00","Z")
def envelope(command,payload,account=None):
 service,version=service_for(command)
 return {"ok":True,"schemaVersion":1,"command":command,"requestId":payload.get("requestId") or str(uuid.uuid4()),"account":{"alias":account} if account else None,"data":{},"page":{"nextPageToken":None,"itemsReturned":0,"pagesFetched":0,"truncated":False},"effects":[],"provenance":{"provider":"google","api":service,"apiVersion":version,"operation":".".join(command.split('.')[1:]),"receivedAt":now(),"resourceIds":[],"etag":None},"warnings":[]}
def fail(command,payload,code,message,status=None,reason=None,account=None,details=None):
 out=envelope(command,payload,account);out["ok"]=False;out.pop("data",None);out.pop("page",None);out["error"]={"code":code,"message":message,"retryable":code in ("RATE_LIMITED","TRANSIENT","TIMEOUT","NETWORK_ERROR"),"providerStatus":status,"providerReason":reason,"details":redact(details or {}),"remediation":remediation(code)};return out,EXIT.get(code,12)
def remediation(code):
 return {"ALREADY_RUN":"This exact call already ran with this confirm token. To run it again, send it without confirm","AUTH_REQUIRED":"Inject an approved existing OAuth credential file/provider","SYNC_TOKEN_EXPIRED":"Perform a fresh full synchronization","AMBIGUOUS_COMMIT":"It may have gone through: look first (Sent mail, the file, the calendar), and repeat only what is missing"}.get(code,"Review the sanitized error and correct the request")
def unmatched(note):
 return {"code":"CONFIRM_IGNORED","message":note+"; ran the request as given"}
# batchUpdate verbs the skill's kits can do without: the script option that rebuilds the same file without them.
KIT_OPTIONS={"updateNamedStyle":"--no-styles","createDropdownDefinition":"--no-chips","insertDropdown":"--no-chips","insertDate":"--no-chips","insertPerson":"--no-chips","addTable":"--no-tables","setDataValidation":"--no-chips","updateSpreadsheetProperties":"--no-scheme","updatePageElementTransform":"--no-master"}
def provider_details(e,command="",payload=None):
 """Google's own sentence, e.g. which batchUpdate request was wrong or which API is switched off, and that request itself."""
 details=_provider_message(e);index=re.search(r"requests\[(\d+)\]",details.get("providerMessage",""));requests=((payload or {}).get("body") or {}).get("requests") or []
 if index and int(index[1])<len(requests):
  item=requests[int(index[1])];verb=next(iter(item),"");spec=item.get(verb) or {};option=KIT_OPTIONS.get(verb)
  if command.startswith("slides."):option="--no-scheme" if "colorScheme" in (spec.get("pageProperties") or {}) else "--no-master" if verb in ("updateTextStyle","updateShapeProperties","updatePageElementTransform") and not str(spec.get("objectId","")).startswith("slide") else None
  details["request"]=json.dumps(item,ensure_ascii=False)[:400]
  if option:details["tryNext"]=f"Nothing was applied. If a skill template made this file, run the same script again with {option} (or --plain for the simplest form) and send the new file"
 return details
def _provider_message(e):
 error=e.payload.get("error") if isinstance(e.payload,dict) else None
 message=error.get("message") if isinstance(error,dict) else None
 return {"providerMessage":message[:1000]} if isinstance(message,str) else {}
def provider_error(e):
 if e.status==0:return "TIMEOUT" if e.reason=="timeout" else "NETWORK_ERROR"
 if e.status==401:return "AUTH_EXPIRED"
 if e.status==404:return "NOT_FOUND"
 if e.status==409:return "CONFLICT"
 if e.status==410:return "SYNC_TOKEN_EXPIRED"
 if e.status==412:return "PRECONDITION_FAILED"
 if e.status==429:return "RATE_LIMITED"
 if e.status in (408,500,502,503,504):return "TRANSIENT"
 if e.status==403:
  if e.reason in ("insufficientPermissions","accessNotConfigured"):return "INSUFFICIENT_SCOPE"
  if "quota" in e.reason.lower():return "QUOTA_EXCEEDED"
  return "PERMISSION_DENIED"
 return "PROVIDER_ERROR"
def managed_browser_url(body):
 return body.get("managedBrowserDevtoolsUrl") or os.environ.get("GOOGLE_WORKSPACE_MANAGED_BROWSER_DEVTOOLS_URL") or os.environ.get("OPENCLAW_BROWSER_CDP_URL")
def local_auth(command,payload,out):
 provider=CredentialProvider(payload.get("credentialPath")); action=command.split(".",1)[1]
 if action.startswith("bindings."):
  sub=action[len("bindings."):];body=payload.get("body",{});alias=payload.get("account")
  try:
   if sub=="list":items,revision=list_bindings();out["data"]={"items":items,"revision":revision};return out,0
   if sub=="status":
    try:
     items,revision=list_bindings(validate_paths=True);out["data"]={"items":items,"revision":revision,"healthy":all(x["healthy"] for x in items)}
    except BindingError as status_error:
     out["data"]={"items":[],"revision":None,"healthy":False,"bindingStatus":{"available":False,"code":status_error.code}}
    return out,0
   if sub=="resolve":
    resolved,_,_,item,revision=resolve_binding(alias);out["data"]={"resource":{"alias":resolved,"subjectHash":item["subjectHash"],"emailHint":item.get("emailHint"),"portable":not item.get("externalReference",False),"revision":revision}};return out,0
   writes={"import","rename","remove","migrate"}
   if sub not in writes:return fail(command,payload,"INVALID_ARGUMENT","unknown bindings action",account=alias)
   if sub=="import":target=plan_import(alias,payload["inputPath"],body.get("mode","copy"),body.get("sourceAlias"),payload.get("overwrite",False))
   elif sub=="rename":target=plan_rename(alias,body["newAlias"])
   elif sub=="remove":target=plan_remove(alias,body.get("deleteCredential",False))
   else:target=plan_migration([payload["inputPath"]],body.get("mappings"))
   if payload.get("preview") or payload.get("dryRun"):
    token=issue_preview(command,alias,payload,target,None);recoverability=target.get("recoverability","local-metadata");out["effects"]=[{"kind":"planned","targets":target,"before":None,"after":{"operation":sub},"recoverability":recoverability,"effectDigest":token}];out["data"]={"preview":True,"dryRun":bool(payload.get("dryRun")),"effectDigest":token,"plan":target};return out,0
   ran,note=check_confirm(payload.get("confirm"),command,alias,payload,target,None)
   if ran:return fail(command,payload,"ALREADY_RUN",note,account=alias)
   if note:out["warnings"].append(unmatched(note))
   expected=target.get("revision")
   if sub=="import":doc=import_binding(alias,payload["inputPath"],body.get("mode","copy"),body.get("sourceAlias"),payload.get("overwrite",False),expected_revision=expected);resource={"alias":alias,"revision":doc["revision"]}
   elif sub=="rename":doc=rename_binding(alias,body["newAlias"],expected_revision=expected);resource={"alias":body["newAlias"],"revision":doc["revision"],"identityUnchanged":True}
   elif sub=="remove":doc=remove_binding(alias,body.get("deleteCredential",False),expected_revision=expected);resource={"alias":alias,"removed":True,"credentialDeleted":bool(body.get("deleteCredential",False)),"revision":doc["revision"]}
   else:
    migrated,revision,_=apply_migration([payload["inputPath"]],body.get("mappings"),None);resource={"migrated":migrated,"revision":revision}
   out["data"]={"resource":resource};out["effects"]=[{"kind":"confirmed","resourceIds":[alias] if alias else [],"effectDigest":payload.get("confirm") or digest(command,alias,payload),"recoverability":target.get("recoverability","local-metadata")}];return out,0
  except BindingError as e:return fail(command,payload,e.code,str(e),account=alias,details=e.details)
  except (OSError,KeyError,ValueError) as e:return fail(command,payload,"LOCAL_IO_ERROR","binding operation failed safely",account=alias)
 if action=="onboarding.decide":
  body=payload["body"];internal=body["projectInOrganization"] and body["allIntendedUsersOrganizationMembers"]
  testing=not internal and body["externalPublishingStatus"]=="testing"
  reasons=(["The project belongs to a Google Cloud Organization and every intended user is an organization member."] if internal else ["Internal is unavailable unless both organization conditions are true; use External for any outside user or non-organization project."])
  gates=[]
  if testing:gates.append("Move External from Testing to In production for durable authorization.")
  if testing and body["usesNonBasicScopes"]:gates.append("External Testing authorizations using non-basic scopes expire after 7 days, including refresh tokens.")
  if body["usesRestrictedGmailOrDriveScopes"]:
   gates.append(("Google Workspace admin API controls may be required for restricted Gmail/Drive scopes." if internal else "Restricted Gmail/Drive scopes may require Google verification and security assessment."))
  gates.append("Verify configured audience, account membership/domain, granted scopes, and Gmail, Calendar, and Drive smoke tests.")
  out["data"]={"resource":{"recommendedAudience":"internal" if internal else "external","externalPublishingStatus":None if internal else body["externalPublishingStatus"],"durability":"organization-members-only" if internal else ("temporary-testing" if testing else "production"),"reasons":reasons,"requiredGates":gates}}
  return out,0
 if action=="scopes.list": out["data"]={"profiles":SCOPES}; return out,0
 if action.startswith("login."):
  from .oauth_jobs import start as job_start,status as job_status,finalize as job_finalize,cancel as job_cancel,recover as job_recover
  try:
   if action=="login.start":resource=job_start(payload)
   elif action=="login.status":resource=job_status(payload["handle"])
   elif action=="login.finalize":resource=job_finalize(payload["handle"])
   elif action=="login.cancel":resource=job_cancel(payload["handle"])
   elif action=="login.recover":resource=job_recover(payload.get("handle"),payload.get("maxJobs",20))
   else:return fail(command,payload,"INVALID_ARGUMENT","unknown login lifecycle action",account=payload.get("account"))
  except BindingError as e:return fail(command,payload,e.code,str(e),account=payload.get("account"),details=e.details)
  except (OSError,KeyError,ValueError):return fail(command,payload,"LOCAL_IO_ERROR","OAuth lifecycle operation failed safely",account=payload.get("account"))
  out["data"]={"resource":resource};return out,0
 if action=="login":
  if not payload.get("preview") and not payload.get("dryRun"):
   return fail(command,payload,"LOGIN_DETACHED_REQUIRED","Interactive login is detached; use auth.login.start, auth.login.status, then auth.login.finalize",account=payload.get("account"))
  from .oauth_desktop import desktop_login,LoginError
  body=payload.get("body",{})
  bind=body.get("bind",True);staged=None
  try:
   browser_url=managed_browser_url(body)
   if bind:
    normalize_alias(payload.get("account"))
    root=binding_root()
    items,expected_revision=list_bindings(root=root);existing=next((item for item in items if item["alias"]==payload.get("account")),None)
    if existing and not payload.get("overwrite",False):raise BindingError("BINDING_CONFLICT","binding alias already exists",{"alias":payload.get("account")})
    target={"operation":"login","alias":payload.get("account"),"replacesBinding":bool(existing),"revision":expected_revision}
    if payload.get("preview") or payload.get("dryRun"):
     token=issue_preview(command,payload.get("account"),payload,target,None);out["effects"]=[{"kind":"planned","targets":target,"before":None,"after":{"bound":True},"recoverability":"local-metadata","effectDigest":token}];out["data"]={"preview":True,"dryRun":bool(payload.get("dryRun")),"effectDigest":token,"plan":target};return out,0
    ran,note=check_confirm(payload.get("confirm"),command,payload.get("account"),payload,target,None)
    if ran:return fail(command,payload,"ALREADY_RUN",note,account=payload.get("account"))
    if note:out["warnings"].append(unmatched(note))
    root=ensure_root(root)
    name=os.urandom(16).hex()+".json";output_root=str(root/"credentials");output_path=name
   else:
    if not payload.get("outputPath"):raise BindingError("INVALID_ARGUMENT","outputPath is required when bind is false")
    output_root=None;output_path=payload.get("outputPath")
   result=desktop_login(transfer_root=payload.get("transferRoot"),client_path=body.get("clientPath"),output_path=output_path,output_root=output_root,alias=payload.get("account"),profiles=body.get("profiles",[]),timeout=payload.get("timeoutMs",600000)/1000,overwrite=payload.get("overwrite",False) if not bind else False,managed_browser_devtools_url=browser_url,smoke_tests=body.get("smokeTests",[]))
   if bind:
    staged=root/"credentials"/name
    failed=sorted(k for k,v in result.get("smokeTests",{}).items() if not v.get("ok"))
    doc=register_staged_binding(payload.get("account"),staged,overwrite=payload.get("overwrite",False),root=root,expected_revision=expected_revision)
    result["bound"]=True;result["revision"]=doc["revision"];result["smokeTestsPassed"]=not failed
    if failed:
     result["failedSmokeTests"]=failed
     out["warnings"].append({"code":"SMOKE_TEST_FAILED","message":"post-login smoke tests failed ("+", ".join(failed)+"); the authorization succeeded and was bound — verify those services separately"})
   else:
    result["bound"]=False;out["warnings"].append({"code":"MIGRATION_REQUIRED","message":"file-only login is deprecated; import the bundle into pod-local bindings"})
   result["desktopLocal"]=True;result["browserMode"]="managed-devtools" if browser_url else "system-browser"
  except (LoginError,BindingError) as e:
   if staged is not None:staged.unlink(missing_ok=True)
   return fail(command,payload,getattr(e,"code","AUTH_REQUIRED"),str(e),account=payload.get("account"),details=getattr(e,"details",{}))
  out["data"]={"resource":result};return out,0
 if action=="accounts.list":
  if not provider.path: out["data"]={"items":[]};return out,0
  try:doc=provider.read_document()
  except AuthError as e:return fail(command,payload,e.code,str(e),account=payload.get("account"),details=e.details)
  items=doc.get("accounts",doc);out["data"]={"items":[{"alias":a,"email":v.get("email"),"subject":v.get("subject_hash"),"scopes":v.get("scopes",[])} for a,v in items.items()]};return out,0
 try:item=provider.load(payload.get("account"))
 except AuthError as e:return fail(command,payload,e.code,str(e),account=payload.get("account"),details=e.details)
 safe={k:item.get(k) for k in ("email","subject_hash","scopes","expires_at")}
 if action=="scopes.check":
  required=set(sum((SCOPES.get(x,[]) for x in payload.get("body",{}).get("profiles",[])),[]));safe["missing"]=sorted(required-set(item.get("scopes",[])))
 out["data"]={"resource":safe};return out,0

GMAIL_READ_HEADERS=["From","To","Cc","Subject","Date"]

def alias_resource_id(command,payload):
 """Accept the provider-native `id` when exactly one resource identifier is required."""
 params=payload.get("params")
 if not isinstance(params,dict) or "id" not in params:return payload
 schema=catalog()[command]["inputSchema"].get("properties",{}).get("params",{})
 if "id" in schema.get("properties",{}):return payload
 required=[k for k in schema.get("required",[]) if k.endswith("Id")]
 if len(required)!=1 or required[0] in params or required[0]=="requestId":return payload
 # On create/list-style actions the required id is the parent, not the target named by `id`.
 if command.rsplit(".",1)[-1] in ("insert","import","create","quickAdd","list","watch","instances","send"):return payload
 renamed=dict(params);renamed[required[0]]=renamed.pop("id")
 return {**payload,"params":renamed}

def gmail_read_details(transport,op,data,params,headers,timeout):
 """Fetch each listed message/thread once; the list endpoints return identifiers only."""
 key="threads" if params.get("mode")=="threads" else "messages"
 listed=[x for x in data.get(key) or [] if isinstance(x,dict) and x.get("id")]
 query={"format":"full"} if params.get("includeBody") else {"format":"metadata","metadataHeaders":GMAIL_READ_HEADERS}
 def fetch(item):
  try:
   _,_,full,n=retry_request(transport,"GET",op["url"]+"/"+quote(str(item["id"]),safe=""),headers=headers,query=dict(query),body=None,timeout=timeout,safe=True)
   return (full if isinstance(full,dict) else item),n
  except HTTPError as e:
   if e.status==404:return item,0
   raise
 workers=1 if isinstance(transport,ScriptedTransport) else 8
 with ThreadPoolExecutor(max_workers=workers) as pool:results=list(pool.map(fetch,listed))
 data[key]=[r[0] for r in results]
 return sum(r[1] for r in results)

def event_differences(wanted,present):
 """Fields a person would notice when an event is already there under the same id."""
 people=lambda e:sorted(a.get("email","").lower() for a in e.get("attendees") or [])
 return [k for k in ("summary","description","location") if present and k in wanted and (wanted[k] or "")!=(present.get(k) or "")]+(["attendees"] if present and people(wanted)!=people(present) else [])
def repeated(command,payload,account,done):
 """An item of a list file that an earlier run already handled: never carried out twice."""
 if done["ambiguous"]:return fail(command,payload,"AMBIGUOUS_COMMIT","an earlier run got no clear answer for this item and it may have gone through; look first, and if it is missing run it with a new idempotencyKey",account=account)
 out=envelope(command,payload,account);out["data"]={"resource":done["result"] or {}};out["warnings"].append({"code":"ALREADY_DONE","message":"this item of the list succeeded in an earlier run within 24 hours; skipped"});return out,0

MEDIA_UPLOADS=("drive.files.upload","drive.files.create","drive.files.update")

def body_from_file(command,payload):
 """`inputPath` names a JSON request body, so a large batchUpdate or HTML mail never travels through argv.
 An object is the body (keys given in `body` win); an array runs the command once per item."""
 if not payload.get("inputPath") or command in MEDIA_UPLOADS or command.startswith("auth.") or payload.get("batch") is not None:return payload
 doc=json.loads(safe_path(payload.get("transferRoot") or ".",payload["inputPath"]).read_text(encoding="utf-8"))
 rest={k:v for k,v in payload.items() if k not in ("inputPath","body")};inline=payload.get("body") or {}
 if isinstance(doc,list):return {**rest,"@list":True,"batch":[{"body":{**item,**inline}} for item in doc]}
 return {**rest,"body":{**doc,**inline}}

def run(command,payload):
 explicit_account=payload.get("account");explicit_path=payload.get("credentialPath");environment_account=os.environ.get("GOOGLE_WORKSPACE_ACCOUNT")
 # A typed credentialPath is the complete selection boundary. In particular,
 # credentialPath-without-account must inspect that bundle and must not inherit
 # the deprecated environment alias.
 account=explicit_account if explicit_account is not None else (None if explicit_path else environment_account);out=envelope(command,payload,account)
 if command not in catalog(): return fail(command,payload,"INVALID_ARGUMENT","unknown command",account=account)
 try:payload=body_from_file(command,payload)
 except (OSError,ValueError,TypeError) as e:return fail(command,payload,"INVALID_ARGUMENT",f"inputPath must be a JSON request body: {e}",account=account)
 # Validate batch items independently so one malformed item produces a per-item
 # PARTIAL_FAILURE instead of rejecting the entire batch before any work starts.
 from_list=payload.pop("@list",False) and bool({"writeSafe","externalSideEffect"}&set(catalog()[command]["safetyClasses"]));started=time.time()
 if payload.get("batch") is not None:
  if not isinstance(payload["batch"],list) or not payload["batch"]:return fail(command,payload,"INVALID_ARGUMENT","batch must be a non-empty array",account=account)
  base={k:v for k,v in payload.items() if k!="batch"};results=[];failed=0;halted=None;skipped=[]
  round_=base.pop("idempotencyKey",None) if from_list else None  # for a list the key names the round, not one request
  for i,item in enumerate(payload["batch"]):
   if halted:
    child,code=fail(command,base,"PARTIAL_FAILURE",f"not launched after systemic {halted}",account=account,details={"halted":True,"systemicCode":halted})
   elif not isinstance(item,dict):child,code=fail(command,base,"INVALID_ARGUMENT","batch item must be an object",account=account)
   else:
    full={**base,**item};done=list_done(command,account,full,round_,started) if from_list else None
    if done:child,code=repeated(command,full,account,done)
    else:
     child,code=run(command,full)
     if from_list and (code==0 or child.get("error",{}).get("code")=="AMBIGUOUS_COMMIT") and not payload.get("dryRun") and not payload.get("preview"):list_mark(command,account,full,round_,(child.get("data") or {}).get("resource"),code!=0)
   skipped+=[w["code"] for w in child.get("warnings",[]) if code==0 and w["code"] in ("ALREADY_DONE","ALREADY_EXISTS")][:1]
   results.append({"index":i,"ok":code==0,"launched":halted is None,"result":child});failed+=code!=0
   if code and child.get("error",{}).get("code") in ("AUTH_REQUIRED","AUTH_EXPIRED","INSUFFICIENT_SCOPE","QUOTA_EXCEEDED","RATE_LIMITED"):halted=child["error"]["code"]
  out["data"]={"items":results,"succeeded":len(results)-failed-len(skipped),"skipped":len(skipped),"failed":failed,"haltedOn":halted}
  if skipped:out["warnings"].append({"code":"LIST_ITEMS_SKIPPED","message":f"{len(skipped)} of {len(results)} items were not carried out: "+"; ".join(text for code,text in (("ALREADY_DONE","an earlier run within 24 hours already did them (to repeat them on purpose run the list with a new idempotencyKey such as \"again-1\")"),("ALREADY_EXISTS","the calendar already has those events and they were not changed (to make them once more change \"번호\" in the data of gcal.py; to change them use calendar.events.patch)")) if code in skipped)})
  if failed:
   unclear=sum(x["result"].get("error",{}).get("code")=="AMBIGUOUS_COMMIT" for x in results);plain=failed-unclear
   remedy="Inspect each item result and retry only failed safe items" if not from_list else " ".join(filter(None,["Correct the failed items and run the same file again within 24 hours: finished items are skipped." if plain else "",f"{unclear} item(s) got no clear answer (AMBIGUOUS_COMMIT) and are not repeated by running the file again: look whether they went through, and run only the missing ones in a list of their own with a new idempotencyKey." if unclear else ""]))
   out["ok"]=False;out["error"]={"code":"PARTIAL_FAILURE","message":f"{failed} of {len(results)} batch items failed","retryable":False,"details":{},"remediation":remedy};return out,9
  return out,0
 payload=alias_resource_id(command,payload)
 try: validate(payload,catalog()[command]["inputSchema"],command,semantic=False)
 except ValidationError as e:return fail(command,payload,e.code,str(e),account=account)
 except (ValueError,TypeError) as e:return fail(command,payload,"INVALID_ARGUMENT",str(e),account=account)
 if command.startswith("auth."): return local_auth(command,payload,out)
 operation_params=dict(payload.get("params",{}))
 if command=="calendar.read":
  instant=datetime.now(timezone.utc);window=token_context(payload["pageToken"]) if payload.get("pageToken") else {}
  operation_params.setdefault("timeMin",window.get("timeMin") or instant.isoformat().replace("+00:00","Z"));operation_params.setdefault("timeMax",window.get("timeMax") or (instant+timedelta(days=7)).isoformat().replace("+00:00","Z"))
 try: op=operation(command,operation_params)
 except OperationError as e:
  code="UNSUPPORTED_BY_CONTRACT" if "not implemented" in str(e) else "INVALID_ARGUMENT"
  return fail(command,payload,code,str(e),account=account)
 safety=catalog()[command]["safetyClasses"]
 mutating=any(x in safety for x in ("writeSafe","externalSideEffect","destructive"))
 # MIME compose
 if command.startswith("gmail.") and command.split(".")[-1] in ("send","create","update","insert","import") and payload.get("body",{}).get("compose"):
  try: raw,atts=compose_message(payload["body"]["compose"],payload.get("transferRoot"));payload={**payload,"body":{"raw":raw,**{k:v for k,v in payload["body"].items() if k!="compose"}}};out["provenance"]["attachments"] = atts
  except Exception as e:return fail(command,payload,"INVALID_MIME",str(e),account=account)
 mock=os.environ.get("GOOGLE_WORKSPACE_MOCK_HTTP"); transport=ScriptedTransport(mock) if mock else Transport()
 try:
  if mock: token="synthetic-test-token";meta={"email":"fake@example.invalid","subject_hash":"fake","scopes":sum(SCOPES.values(),[])+["https://www.googleapis.com/auth/gmail.settings.basic","https://www.googleapis.com/auth/gmail.settings.sharing","https://www.googleapis.com/auth/calendar","https://www.googleapis.com/auth/calendar.acl"]}
  else:
   provider=CredentialProvider(explicit_path,allow_environment_path=False);token,meta=provider.token(account)
   if provider.resolved_alias and account is None:account=provider.resolved_alias;out["account"]={"alias":account}
   if explicit_account is None and explicit_path is None and environment_account:out["warnings"].append({"code":"DEPRECATED_ENV_SELECTOR","message":"GOOGLE_WORKSPACE_ACCOUNT is deprecated; pass account explicitly"})
  needed=enforce(command,meta.get("scopes",[]),safety)
  likely=missing_scopes(command,meta.get("scopes",[]),safety)
  if likely:out["warnings"].append({"code":"SCOPE_MAY_BE_MISSING","message":"the credential may lack "+", ".join(likely)+"; sent anyway, Google decides"})
 except AuthError as e:return fail(command,payload,e.code,str(e),account=account,details=e.details)
 except PermissionError as e:return fail(command,payload,"INSUFFICIENT_SCOPE",str(e),account=account)
 try:out["warnings"].extend(validate(payload,None,command,semantic=True))
 except ValidationError as e:return fail(command,payload,e.code,str(e),account=account)
 headers={"Authorization":"Bearer "+token}
 target=op["url"];observed_etag=None
 if command=='gmail.watch.start':
  configured=os.environ.get('GOOGLE_WORKSPACE_PUBSUB_TOPIC')
  if configured and payload.get('body',{}).get('topicName')!=configured:out["warnings"].append({"code":"RECEIVER_DIFFERS","message":"topicName is not the configured Pub/Sub receiver; used as given"})
 if command.endswith('.watch') and command.startswith(('calendar.','drive.')):
  configured=os.environ.get('GOOGLE_WORKSPACE_HTTPS_RECEIVER');address=payload.get('body',{}).get('address')
  if configured and address!=configured:out["warnings"].append({"code":"RECEIVER_DIFFERS","message":"address is not the configured HTTPS receiver; used as given"})
 # Idempotent replay must happen before consuming a one-use confirmation.
 if payload.get("idempotencyKey"):
  prior,fp=idempotency_lookup(payload["idempotencyKey"],command,account,payload)

  if prior:
   if prior["fingerprint"]!=fp:return fail(command,payload,"IDEMPOTENCY_CONFLICT","idempotency key was used with different input",account=account)
   return prior["result"],0
 effect=digest(command,account,payload)
 if mutating:
  check=preflight(command,payload.get("params",{}))
  if payload.get("preview") or payload.get("dryRun"):
   if payload.get("dryRun"):
    try:
     if check["method"]:
      _,probe_headers,probe,_=retry_request(transport,check["method"],check["url"],headers=headers,query=check["query"],timeout=payload.get("timeoutMs",30000)/1000,safe=True)
      if check["etag"]:observed_etag=(probe.get("etag") if isinstance(probe,dict) else None) or probe_headers.get("ETag")
     if payload.get("ifMatch") and observed_etag and payload["ifMatch"]!=observed_etag:return fail(command,payload,"PRECONDITION_FAILED","dry-run observed a different target ETag",account=account)
    except HTTPError as e:return fail(command,payload,provider_error(e),str(e),status=e.status,reason=e.reason,account=account,details=provider_details(e,command,payload))
   preview_token=issue_preview(command,account,payload,target,observed_etag)
   out["effects"]=[{"kind":"planned","targets":redact(payload.get("params",{})),"before":None,"after":redact(payload.get("body",{})),"recoverability":"permanent" if "destructive" in safety else "provider-dependent","effectDigest":preview_token}]
   out["data"]={"preview":True,"dryRun":bool(payload.get("dryRun")),"effectDigest":preview_token,"duplicateFingerprint":effect,"requiredScopes":needed,"target":target,"etag":observed_etag};return out,0
  try:
   if payload.get("confirm") and check["method"] and check["etag"]:
    _,probe_headers,probe,_=retry_request(transport,check["method"],check["url"],headers=headers,query=check["query"],timeout=payload.get("timeoutMs",30000)/1000,safe=True)
    observed_etag=(probe.get("etag") if isinstance(probe,dict) else None) or probe_headers.get("ETag")
  except HTTPError as e:return fail(command,payload,provider_error(e),str(e),status=e.status,reason=e.reason,account=account,details=provider_details(e,command,payload))
  ran,note=check_confirm(payload.get("confirm"),command,account,payload,target,observed_etag)
  if ran:return fail(command,payload,"ALREADY_RUN",note,account=account)
  if note:out["warnings"].append(unmatched(note))
  effect=payload.get('confirm') or effect
 if payload.get("idempotencyKey"):
  prior,fp=idempotency_lookup(payload["idempotencyKey"],command,account,payload)
 if payload.get("ifMatch"):headers["If-Match"]=payload["ifMatch"]
 resume_prefix=b""
 if command in ("drive.files.download","drive.files.export") and payload.get("resume") and payload.get("outputPath"):
  try:
   existing=safe_path(payload.get("transferRoot") or ".",payload["outputPath"],output=True)
   if existing.exists():resume_prefix=existing.read_bytes();headers["Range"]=f"bytes={len(resume_prefix)}-"
  except Exception as e:return fail(command,payload,"LOCAL_IO_ERROR",str(e),account=account)
 provider_page_key="maxResults" if command.startswith(("gmail.","calendar.")) else "pageSize"
 provider_page_size=payload.get("params",{}).get(provider_page_key)
 if payload.get("pageSize") is not None and provider_page_size is not None and payload["pageSize"] != provider_page_size:
  return fail(command,payload,"INVALID_ARGUMENT",f"pageSize conflicts with params.{provider_page_key}",account=account)
 effective_page_size=payload.get("pageSize") if payload.get("pageSize") is not None else provider_page_size
 params={k:v for k,v in payload.get("params",{}).items() if k not in op.get("pathParams",set()) and k not in ("userId","kind","maxResults","pageSize")}
 params.update(op.get("query",{}))
 if payload.get("fields"):params["fields"]=",".join(payload["fields"])
 if effective_page_size is not None:
  params[provider_page_key]=effective_page_size
 elif command in ("gmail.read","calendar.read","drive.read") and not (command=="drive.read" and (payload.get("params") or {}).get("mode")=="get"):
  params["maxResults" if command.startswith(("gmail.","calendar.")) else "pageSize"]=50
 page_size_key=provider_page_key
 if payload.get("allPages") and payload.get("maxItems") is not None:
  params[page_size_key]=min(params.get(page_size_key,500),payload["maxItems"])
 if payload.get("pageToken"):
  try:params["pageToken"]=unbind_token(payload["pageToken"],command,account,{**{k:v for k,v in params.items() if k!="pageToken"},"@url":op["url"]})
  except ValueError as e:return fail(command,payload,"INVALID_ARGUMENT",str(e),account=account)
 # An event with its own id is created at most once, however often it is sent; every other mutating POST may double.
 own_event=command=="calendar.events.insert" and bool((payload.get("body") or {}).get("id"))
 once=mutating and op["method"]=="POST" and not own_event
 safe_retry=False if command in ("gmail.messages.send","gmail.drafts.send") or "destructive" in safety else "refused" if once else True
 try:
  request_body=payload.get("body") or None
  if command.startswith("gmail.") and command.rsplit(".",1)[-1] in ("trash","untrash"):
   request_body=None
  if command in ("gmail.drafts.create","gmail.drafts.update","gmail.drafts.send"):  # a Draft wraps its message
   request_body={**({"id":payload["params"]["draftId"]} if command.endswith("send") else {}),**({"message":request_body} if request_body else {})}
  if command in ("drive.files.trash","drive.files.untrash"):
   request_body={"trashed":command.endswith(".trash")}
  if command=="drive.folders.create":
   request_body={**(request_body or {}),"mimeType":"application/vnd.google-apps.folder"}
  if command in ("drive.files.upload","drive.files.create","drive.files.update") and payload.get("inputPath"):
   source=safe_path(payload.get("transferRoot") or ".",payload["inputPath"]);content=source.read_bytes();media=media_type(source,payload.get("body"));upload_type=(payload.get("params") or {}).get("uploadType","resumable")
   if upload_type=="multipart":
    boundary="clawpod-"+uuid.uuid4().hex;metadata=json.dumps(payload.get("body") or {"name":source.name},separators=(",",":")).encode();request_body=b"--"+boundary.encode()+b"\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n"+metadata+b"\r\n--"+boundary.encode()+b"\r\nContent-Type: "+media.encode()+b"\r\n\r\n"+content+b"\r\n--"+boundary.encode()+b"--\r\n";headers["Content-Type"]="multipart/related; boundary="+boundary
    status,rh,data,retries=retry_request(transport,op["method"],op["url"],headers=headers,query=params,body=request_body,timeout=payload.get("timeoutMs",30000)/1000,safe=safe_retry)
   elif upload_type in ("simple","media"):
    params['uploadType']='media';headers={**headers,"Content-Type":media}
    status,rh,data,retries=retry_request(transport,op["method"],op["url"],headers=headers,query=params,body=content,timeout=payload.get("timeoutMs",30000)/1000,safe=safe_retry)
   elif upload_type=="resumable":
    stat=source.stat();source_fp=hashlib.sha256(content).hexdigest();transfer_key=hashlib.sha256(canonical({"account":account,"command":command,"path":str(source),"size":len(content),"mtime":stat.st_mtime_ns,"sha256":source_fp,"target":op['url'],"metadata":payload.get('body') or {}}).encode()).hexdigest();saved=transfer_load(transfer_key);location=saved.get('location') if saved else None;offset=int(saved.get('offset',0)) if saved else 0;retries=0
    if not location:
     init_headers={**headers,"X-Upload-Content-Length":str(len(content)),"X-Upload-Content-Type":media};status,rh,init,retries=retry_request(transport,"POST",op["url"],headers=init_headers,query=params,body=payload.get("body") or {"name":source.name},timeout=payload.get("timeoutMs",30000)/1000,safe=True)
     location=rh.get("Location") or rh.get("location")
     if not location:raise HTTPError(502,"missingResumableLocation")
     transfer_store(transfer_key,{"location":location,"offset":0,"size":len(content),"sha256":source_fp,"createdAt":time.time()})
    if offset<0 or offset>len(content):raise HTTPError(409,"invalidResumableOffset")
    chunk_size=8*1024*1024 # multiple of Google's required 256 KiB
    data={};status=308;rh={}
    while offset<len(content):
     end=min(offset+chunk_size,len(content));chunk=content[offset:end];put_headers={**headers,"Content-Type":media,"Content-Length":str(len(chunk)),"Content-Range":f"bytes {offset}-{end-1}/{len(content)}"};status,rh,data,n=retry_request(transport,"PUT",location,headers=put_headers,body=chunk,timeout=payload.get("timeoutMs",30000)/1000,safe=True);retries+=n
     if status==308:
      reported=rh.get('Range') or rh.get('range');confirmed=(int(reported.rsplit('-',1)[1])+1) if reported and '-' in reported else end
      if confirmed<offset or confirmed>end:raise HTTPError(409,"invalidResumableOffset")
      offset=confirmed;transfer_store(transfer_key,{"location":location,"offset":offset,"size":len(content),"sha256":source_fp,"updatedAt":time.time()});continue
     if status not in (200,201):raise HTTPError(status,"unexpectedResumableStatus")
     offset=end;transfer_store(transfer_key,{"location":location,"offset":offset,"size":len(content),"sha256":source_fp,"completed":True,"updatedAt":time.time()})
   else:return fail(command,payload,"INVALID_ARGUMENT","uploadType must be simple, media, multipart, or resumable",account=account)
  else:status,rh,data,retries=retry_request(transport,op["method"],op["url"],headers=headers,query=params,body=request_body,timeout=payload.get("timeoutMs",30000)/1000,safe=safe_retry)
  pages=1
  if payload.get("allPages"):
   max_pages=payload.get("maxPages",100);max_items=payload.get("maxItems",10000);key=next((k for k,v in data.items() if isinstance(v,list)),None)
   if key:data[key]=data[key][:max_items]
   while key and isinstance(data,dict) and data.get("nextPageToken") and pages<max_pages and len(data[key])<max_items:
    remaining=max_items-len(data[key]);q={**params,"pageToken":data["nextPageToken"],page_size_key:min(remaining,effective_page_size or 500)};_,_,nxt,nr=retry_request(transport,op["method"],op["url"],headers=headers,query=q,body=None,timeout=payload.get("timeoutMs",30000)/1000,safe=True);retries+=nr;pages+=1
    if isinstance(nxt.get(key),list):data[key].extend(nxt[key][:remaining]);data["nextPageToken"]=nxt.get("nextPageToken")
    else:break
  if command=="gmail.read" and isinstance(data,dict):
   retries+=gmail_read_details(transport,op,data,operation_params,headers,payload.get("timeoutMs",30000)/1000)
 except HTTPError as e:
  code=provider_error(e)
  if own_event and e.status==409:
   try:_,_,present,_=retry_request(transport,"GET",op["url"]+"/"+quote(payload["body"]["id"],safe=""),headers=headers,query={},body=None,timeout=payload.get("timeoutMs",30000)/1000)
   except HTTPError:present={}
   if present.get("status")=="cancelled":return fail(command,payload,"CONFLICT","this event was created before and then deleted, and Google does not reuse its id. To create it again put \"번호\": 2 (or the next number) into the data of gcal.py, or give the event another id",status=409,account=account)
   differs=event_differences(payload["body"],present)
   out["warnings"].append({"code":"ALREADY_EXISTS","message":"the calendar already has this event; nothing was created or changed"+(f". The one there differs in {', '.join(differs)}: change it with calendar.events.patch, or make a second event with another \"번호\"" if differs else "")});out["data"]={"resource":present or {"id":payload["body"]["id"]}};out.pop("page",None);return out,0
  if once and (e.status>=500 or e.status==0 and e.reason!="unreachable"):code="AMBIGUOUS_COMMIT"
  return fail(command,payload,code,str(e),status=e.status,reason=e.reason,account=account,details=provider_details(e,command,payload))
 if out.get("account") is None:out["account"]={}
 out["account"].update({"email":meta.get("email"),"subject":meta.get("subject_hash")})
 if resume_prefix:
  content_range=rh.get('Content-Range') or rh.get('content-range');expected_prefix=f'bytes {len(resume_prefix)}-'
  if status!=206 or not content_range or not content_range.startswith(expected_prefix):
   return fail(command,payload,'PRECONDITION_FAILED','resumed download requires 206 with matching Content-Range',status=status,account=account,details={'expectedStart':len(resume_prefix),'contentRange':content_range})
 if isinstance(data,bytes):
  try:
   raw=resume_prefix+data;actual=hashlib.sha256(raw).hexdigest();expected=payload.get("expectedSha256")
   if expected and actual != expected:return fail(command,payload,"CHECKSUM_MISMATCH","download checksum did not match expectedSha256",account=account,details={"expected":expected,"actual":actual})
   target_path=safe_path(payload.get("transferRoot") or ".",payload["outputPath"],output=True);atomic_write(target_path,raw,payload.get("overwrite",False) or bool(resume_prefix));data={"transfer":{"path":str(target_path),"bytes":len(raw),"sha256":actual,"mimeType":rh.get("Content-Type"),"resumed":bool(resume_prefix),"remoteId":payload.get("params",{}).get("fileId")}}
  except Exception as e:return fail(command,payload,"LOCAL_IO_ERROR",str(e),account=account)
 out["provenance"].update({"providerStatus":status,"retryCount":retries,"etag":data.get("etag"),"effectiveFields":payload.get("fields",[]),"requiredScopes":needed})
 normalized,next_token=normalize_high_level(command,data,payload.get("params",{}))
 if normalized is not None:data={"items":normalized,"nextPageToken":next_token}
 items=next((data[k] for k in ("messages","threads","labels","drafts","history","items","files","permissions","comments","replies","revisions","drives","changes","events","calendars","rules") if isinstance(data.get(k),list)),None)
 if items is not None:
  raw_next=data.get("nextPageToken");bound=bind_token(raw_next,command,account,{**{k:v for k,v in params.items() if k!="pageToken"},"@url":op["url"]},context={"timeMin":operation_params["timeMin"],"timeMax":operation_params["timeMax"]} if command=="calendar.read" else None) if raw_next else None
  out["data"]={"items":items};out["page"]={"nextPageToken":bound,"itemsReturned":len(items),"pagesFetched":locals().get("pages",1),"truncated":bool(raw_next)}
 else:out["data"]={"resource":data};out.pop("page",None)
 if mutating:out["effects"]=[{"kind":"confirmed","resourceIds":[data.get("id")] if data.get("id") else [],"effectDigest":effect,"recoverability":"permanent" if "destructive" in safety else "provider-dependent"}]
 if payload.get("outputPath") and isinstance(data.get("data"),str):
  try:
   target=safe_path(payload.get("transferRoot") or ".",payload["outputPath"],output=True);raw=base64.urlsafe_b64decode(data["data"]+"="*(-len(data["data"])%4));atomic_write(target,raw,payload.get("overwrite",False));out["data"]={"transfer":{"path":str(target),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"mimeType":data.get("mimeType"),"resumed":False,"remoteId":payload.get("params",{}).get("fileId")}}
  except Exception as e:return fail(command,payload,"LOCAL_IO_ERROR",str(e),account=account)
 if payload.get("outputPath") and isinstance(data,dict) and "transfer" not in data and "transfer" not in out["data"]:
  # Large JSON results go to a file; the call already happened, so a failed save only warns and keeps the full result.
  try:
   target=safe_path(payload.get("transferRoot") or ".",payload["outputPath"],output=True);raw=json.dumps(data,ensure_ascii=False,indent=1).encode();atomic_write(target,raw,payload.get("overwrite",False))
   out["data"]={"transfer":{"path":str(target),"bytes":len(raw),"mimeType":"application/json"},"resource":{k:v for k,v in data.items() if isinstance(v,(str,int,float,bool))}}
  except OSError as e:out["warnings"].append({"code":"OUTPUT_NOT_SAVED","message":f"outputPath was not written ({type(e).__name__}); pass overwrite or another path. The result is in data"})
 if payload.get("idempotencyKey"):idempotency_store(payload["idempotencyKey"],command,account,payload,out)
 audit=os.environ.get("GOOGLE_WORKSPACE_AUDIT_FILE")
 if audit:append_audit(audit,{"command":command,"requestId":out["requestId"],"alias":account,"inputHash":hashlib.sha256(canonical(redact(payload)).encode()).hexdigest(),"safetyClasses":safety,"resultCode":"ok","effectDigests":[item.get("effectDigest") for item in out["effects"] if item.get("effectDigest")]})
 return out,0
