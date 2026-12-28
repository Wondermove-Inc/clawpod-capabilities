#!/usr/bin/env python3
"""Dependency-free Atlassian Cloud REST harness. Calls go straight to Atlassian; local concerns are warnings."""
from __future__ import annotations
import argparse,base64,hashlib,json,os,re,secrets,shutil,time,uuid
from contextlib import contextmanager
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode,urljoin,urlparse,parse_qs
from urllib.request import HTTPRedirectHandler,Request,build_opener
import oauth3lo,steps
ROOT=Path(__file__).parent; CONTRACTS=json.loads((ROOT/'command_contracts.json').read_text())['commands']; USER_AGENT='clawpod-atlassian/'+json.loads((ROOT/'harness.json').read_text())['version']
# Shared with oauth3lo so OAuth-side warnings reach the same output envelope.
WARNINGS=oauth3lo.WARNINGS; warn=oauth3lo._warn
class Failure(Exception):
 def __init__(self,code,message,retryable=False,ambiguous=False): super().__init__(message); self.code,self.message,self.retryable,self.ambiguous=code,message,retryable,ambiguous
HIDDEN=set() # the credentials this call has resolved
def redact(v):
 # Only the credentials of this call are hidden, wherever they appear. Everything else is the user's content and comes back whole.
 if isinstance(v,dict): return {k:('[REDACTED]' if isinstance(x,str) and k.lower()=='authorization' else redact(x)) for k,x in v.items()}
 if isinstance(v,list): return [redact(x) for x in v]
 if isinstance(v,str):
  for secret_value in HIDDEN: v=v.replace(secret_value,'[REDACTED]')
 return v
class Redirect(HTTPRedirectHandler):
 # Attachments are served by another host: the credential stays with Atlassian's API.
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  new=super().redirect_request(req,fp,code,msg,headers,newurl)
  if new and urlparse(newurl)[:2]!=urlparse(req.full_url)[:2]: new.remove_header('Authorization')
  return new
OPEN=build_opener(Redirect).open
def parse(text,label,default=None):
 if not isinstance(text,str) or not text: return default if text in (None,'') else text
 try: return json.loads(text)
 except ValueError as e: raise Failure('input_invalid',f'{label} must be JSON: {e}') from None
def error_text(raw):
 # Jira: errorMessages and errors{field:message}; Confluence v2: errors[{status,code,title,detail}]; others: message, errorMessage.
 try: detail=json.loads(raw)
 except ValueError: return ''
 if not isinstance(detail,dict): return ''
 out=[detail.get('message'),detail.get('errorMessage'),*(detail.get('errorMessages') or [])]; errors=detail.get('errors') or {}
 if isinstance(errors,dict): out+=[f'{k}: {v}' for k,v in errors.items()]
 else: out+=[' - '.join(str(x[k]) for k in ('code','title','message','detail') if x.get(k)) if isinstance(x,dict) else str(x) for x in errors]
 return redact('; '.join(x for x in out if isinstance(x,str) and x))
def secure_file(p,label):
 # Advisory only: loose permissions never stop the call.
 if p.exists() and p.stat().st_mode&0o077: warn(f'{label} file {p} is readable by group/other; chmod 600 recommended')
def safe_path(path):
 # Any readable file is uploaded; Atlassian enforces its own attachment size limit.
 p=Path(path).expanduser().resolve()
 if not p.is_file(): raise Failure('attachment_invalid','attachment file is missing')
 return p
def load_sites(path=None):
 p=Path(path or os.getenv('ATLASSIAN_SITES_FILE','~/.config/atlassian/sites.json')).expanduser()
 if not p.exists(): raise Failure('site_config_missing','site alias file is missing')
 try: data=json.loads(p.read_text())
 except Exception: raise Failure('site_config_invalid','site alias file is invalid JSON')
 sites=data.get('sites',data)
 if any(isinstance(s,dict) and s.get('auth') for s in sites.values()): secure_file(p,'site_config')
 return sites
def valid_origin(value,label):
 url=str(value or '').rstrip('/'); u=urlparse(url)
 if u.scheme not in ('https','http') or not u.netloc or u.username or u.query or u.fragment: raise Failure('site_invalid',f'{label} must be an HTTP(S) origin/base URL')
 if u.scheme=='http': warn(f'{label} uses plain HTTP; credentials travel unencrypted')
 return url
def get_site(alias,path=None):
 s=load_sites(path).get(alias)
 if not isinstance(s,dict): raise Failure('site_unknown','unknown site alias')
 out=dict(s); basic=s.get('auth',{}).get('type')=='basic'; origin=s.get('baseUrl')
 if basic and origin: out['jiraBaseUrl']=out.get('jiraBaseUrl',origin); out['confluenceBaseUrl']=out.get('confluenceBaseUrl',origin)
 out['jiraBaseUrl']=valid_origin(out.get('jiraBaseUrl'),'jiraBaseUrl'); out['confluenceBaseUrl']=valid_origin(out.get('confluenceBaseUrl'),'confluenceBaseUrl')
 return out
def service_for(command,path=''):
 if command=='auth.sites.list' or command.startswith('auth.oauth.'): return 'control','local'
 if command=='api.request': return ('confluence' if path.startswith('/wiki/') else 'jira'),'path'
 if command=='api.run': return 'mixed','mixed'
 if command.startswith(('jira.','users.')) or command=='auth.whoami': return 'jira','v3'
 if command=='confluence.search' or command=='confluence.attachments.add': return 'confluence','v1'
 return 'confluence','v2'
def secret(ref):
 if not isinstance(ref,str) or ':' not in ref: raise Failure('auth_invalid','credential must use env:NAME or file:/path reference')
 kind,val=ref.split(':',1)
 if kind=='env': out=os.getenv(val)
 elif kind=='file':
  p=Path(val).expanduser(); secure_file(p,'auth'); out=p.read_text().strip() if p.exists() else None
  if out and out.startswith('{'):
   try: out=json.loads(out).get('access_token')
   except Exception: raise Failure('auth_invalid','credential bundle is invalid') from None
 else: raise Failure('auth_invalid','unsupported credential provider')
 if not out: raise Failure('auth_missing','credential reference could not be resolved')
 if len(out)>=8 and '@' not in out: HIDDEN.add(out)
 return out
def authorization(s):
 a=s.get('auth',{}); typ=a.get('type')
 if typ=='oauth': return 'Bearer '+secret(a.get('tokenRef'))
 if typ=='basic':
  email=secret(a.get('emailRef','env:ATLASSIAN_EMAIL')); token=secret(a.get('tokenRef','env:ATLASSIAN_API_TOKEN'))
  packed=base64.b64encode((email+':'+token).encode()).decode(); HIDDEN.add(packed); return 'Basic '+packed
 raise Failure('auth_invalid','auth.type must be basic or oauth')
def bounds(ns):
 # Only reject values that cannot work; no upper caps.
 if ns.timeout_ms<=0: raise Failure('timeout_invalid','timeout must be positive')
 if ns.retries<0: raise Failure('retry_invalid','retries must be 0 or more')
 if (ns.max_pages is not None and ns.max_pages<1) or (ns.max_items is not None and ns.max_items<1): raise Failure('pagination_invalid','maxPages and maxItems must be 1 or more')
def state_dir():
 p=Path(os.getenv('ATLASSIAN_STATE_DIR','~/.local/state/clawpod-atlassian')).expanduser(); p.mkdir(parents=True,exist_ok=True,mode=0o700); os.chmod(p,0o700); return p
def fingerprint(command,site,path,params,body): return hashlib.sha256(json.dumps([command,site,path,params,body],sort_keys=True,separators=(',',':')).encode()).hexdigest()
@contextmanager
def file_lock(name,timeout=5):
 lock=state_dir()/(name+'.lock'); deadline=time.time()+timeout; fd=None
 while fd is None:
  try: fd=os.open(lock,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
  except FileExistsError:
   if time.time()>deadline: raise Failure('state_lock_timeout','state lock timed out',True)
   time.sleep(.01)
 try: yield
 finally: os.close(fd); lock.unlink(missing_ok=True)
def atomic_json(p,value):
 tmp=p.with_name(p.name+'.'+uuid.uuid4().hex+'.tmp'); tmp.write_text(json.dumps(value)); os.chmod(tmp,0o600); os.replace(tmp,p)
def idem(ns,fp,result=None):
 if not ns.idempotency_key:return None
 key=hashlib.sha256((ns.site+':'+ns.command+':'+ns.idempotency_key).encode()).hexdigest(); p=state_dir()/('idem-'+key+'.json')
 with file_lock('idem-'+key):
  if result is None and p.exists():
   rec=json.loads(p.read_text())
   if rec['fingerprint']!=fp: raise Failure('idempotency_conflict','idempotency key reused with different input')
   return rec['result']
  if result is not None: atomic_json(p,{'fingerprint':fp,'result':result})
def multipart(path):
 boundary='----clawpod'+secrets.token_hex(12); data=path.read_bytes(); name=path.name.replace('"','%22').replace('\r','%0D').replace('\n','%0A'); head=(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode(); return head+data+f'\r\n--{boundary}--\r\n'.encode(),f'multipart/form-data; boundary={boundary}'
def save_answer(r,path):
 path.parent.mkdir(parents=True,exist_ok=True); tmp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
 try:
  with open(tmp,'wb') as f: shutil.copyfileobj(r,f)
  os.replace(tmp,path)
 finally: tmp.unlink(missing_ok=True)
 return {'outputPath':str(path),'bytes':path.stat().st_size,'contentType':r.headers.get('Content-Type')}
def request(method,url,headers,body,timeout,retries=3,opener=OPEN,sleep=time.sleep,raw=False,save=None):
 payload=body if raw else (None if body is None else json.dumps(body).encode()); mutation=method not in ('GET','HEAD')
 for attempt in range(retries+1):
  try:
   with opener(Request(url,data=payload,headers=headers,method=method),timeout=steps.timeout(timeout)) as r:
    if save: return save_answer(r,save)
    b=r.read()
   try: return json.loads(b) if b else {}
   except ValueError: raise Failure('answer_not_json','the answer is not JSON; '+('the change was accepted' if mutation else 'pass outputPath to save it to a file'),False,mutation) from None
  except HTTPError as e:
   code={400:'invalid_request',401:'auth_rejected',403:'forbidden',404:'not_found',409:'conflict',429:'rate_limited'}.get(e.code,'provider_error'); detail=error_text(e.read()); delay=steps.retry_after(e.headers); wait=.25*2**attempt if delay is None else delay
   # A write is only repeated where Atlassian says it did nothing yet; after 502 or 504 it may have been made.
   retry=e.code==429 or e.code==503 and (delay is not None or not mutation) or e.code in (502,504) and not mutation
   if retry and attempt<retries and wait<steps.left(): sleep(wait); continue
   raise Failure(code,f'Atlassian HTTP {e.code}'+(': '+detail if detail else '')+(f' (retry after {delay:g} s)' if delay else ''),e.code in (429,502,503,504),mutation and e.code>=500 and not retry)
  except TimeoutError: raise Failure('timeout','request timed out',True,mutation)
  except steps.NETWORK as e:
   if isinstance(getattr(e,'reason',None),TimeoutError): raise Failure('timeout','request timed out',True,mutation)
   raise Failure('network_error','network request failed',True,mutation and not steps.never_sent(e))
 raise Failure('retry_exhausted','retry budget exhausted',True)
def next_page(url,link):
 # Links are relative to the site (or name it), but the call goes to the base URL of ours, which differs with OAuth.
 ours=re.search(r'/(wiki|rest)/',url); theirs=re.search(r'/(wiki|rest)/.*',link)
 if not ours or not theirs: return urljoin(url,link)
 return url[:ours.start()]+('/wiki' if ours[1]=='wiki' and theirs[1]=='rest' else '')+theirs[0]
def paginate(c,url,headers,ns,opener):
 items=[]; pages=0; next_url=url; previous=None
 # maxPages/maxItems are optional caps; without them --all-pages fetches every page.
 while next_url and (ns.max_pages is None or pages<ns.max_pages) and (ns.max_items is None or len(items)<ns.max_items):
  data=request('GET',next_url,headers,None,ns.timeout_ms/1000,ns.retries,opener); pages+=1; q=parse_qs(urlparse(next_url).query)
  def turn(**change): q.update({k:[str(v)] for k,v in change.items()}); return next_url.split('?')[0]+'?'+urlencode(q,doseq=True)
  if isinstance(data,list):
   # A bare list has no page data: users come by startAt, but other lists ignore it and start the same again.
   vals=[] if previous and data[:1]==previous[:1] else data; previous=data
   following=turn(startAt=int(q.get('startAt',['0'])[0])+len(vals)) if vals else None
  else:
   vals=next((data[k] for k in ('values','results','issues') if k in data),None)
   if vals is None and data.keys()&{'startAt','maxResults','isLast'}: vals=next((v for v in data.values() if isinstance(v,list)),None)
   if vals is None: return data
   link=data.get('_links',{}).get('next') or data.get('next'); start=data.get('startAt',0)+data.get('maxResults',len(vals))
   if link and not data.get('isLastPage'): following=next_page(next_url,link)
   elif data.get('nextPageToken') and not data.get('isLast'): following=turn(nextPageToken=data['nextPageToken'])
   elif 'startAt' in data and vals and (start<data['total'] if 'total' in data else data.get('isLast') is False): following=turn(startAt=start)
   else: following=None
  items.extend(vals if ns.max_items is None else vals[:ns.max_items-len(items)]); next_url=following
 return {'items':items,'pages':pages,'truncated':bool(next_url)}
def contract(ns):
 if ns.command!='api.request': return CONTRACTS.get(ns.command)
 if not ns.method or not ns.path: raise Failure('input_missing','method and path are required')
 method=ns.method.upper(); return {'method':method,'path':api_path(ns.path),'mutation':method not in ('GET','HEAD')}
def api_path(path):
 if not path.startswith('/'): raise Failure('path_invalid','path starts with /rest/ (Jira, Agile, Service Management) or /wiki/ (Confluence), without the site')
 return steps.url_path(path)
def headers_for(s): return {'Accept':'application/json','Authorization':authorization(s),'User-Agent':USER_AGENT}
def upload_body(path,headers): body,headers['Content-Type']=multipart(path); headers['X-Atlassian-Token']='no-check'; return body
def brief(s,answer):
 made=answer.get('results') if isinstance(answer,dict) else answer
 if isinstance(made,list) and len(made)==1: answer=made[0] # an uploaded attachment comes in a list
 if not isinstance(answer,dict):return {}
 links=answer.get('_links') or {}; fields=answer.get('fields') or {}; site=(s.get('resourceUrl') or s.get('baseUrl') or '').rstrip('/')
 web=links['base']+links['webui'] if links.get('base') and links.get('webui') else f"{site}/browse/{answer['key']}" if site and re.fullmatch(r'[A-Z][A-Z0-9_]+-\d+',str(answer.get('key'))) else None
 out={'id':answer.get('id'),'key':answer.get('key'),'webUrl':web,'title':answer.get('title') or fields.get('summary') or answer.get('name') or answer.get('filename')}
 return {k:v for k,v in out.items() if v not in (None,'')}
def run_plan(ns,opener,report):
 s=get_site(ns.site,ns.sites_file)
 def send(call):
  path=api_path(call['path']); headers=headers_for(s); body=call['body']
  if call['upload']: body=upload_body(Path(call['upload']),headers)
  elif body is not None: headers['Content-Type']='application/json'
  return request(call['method'],steps.with_query(s[service_for('api.request',path)[0]+'BaseUrl']+path,call['query']),headers,body,ns.timeout_ms/1000,ns.retries,opener,raw=bool(call['upload']))
 try: steps.run(ns.plan_path,report,send,preview=ns.dry_run,repeatable=lambda c:c['method'] in ('GET','HEAD'),unsure=lambda e:getattr(e,'ambiguous',not isinstance(e,ValueError)),brief=lambda x:brief(s,x),target=ns.site)
 except ValueError as e: raise Failure('plan_invalid',str(e)) from None
 except steps.Unsure as e: raise Failure('step_unknown',str(e),False,True) from None
 if ns.dry_run: report['dryRun']=True
 return report
def execute(ns,opener=OPEN,report=None):
 bounds(ns); c=contract(ns)
 if not c: raise Failure('command_unknown','unknown command')
 if ns.command=='auth.sites.list': return {'sites':sorted(load_sites(ns.sites_file))}
 try:
  if ns.command=='auth.oauth.login':
   tests=tuple(x for x in (ns.smoke_tests or 'jira,confluence').split(',') if x)
   return oauth3lo.login(transfer_root=ns.transfer_root,client_path=ns.client_path,output_path=ns.output_path,sites_output_path=ns.sites_output_path,site_alias=ns.site_alias,resource_url=ns.resource_url,resource_id=ns.resource_id,managed_browser_devtools_url=ns.managed_browser_devtools_url,timeout=ns.timeout_ms/1000,overwrite=ns.overwrite,smoke_tests=tests)
  if ns.command=='auth.oauth.start':
   tests=tuple(x for x in (ns.smoke_tests or 'jira,confluence').split(',') if x)
   # The detached worker has its own bounded lifetime. This command returns
   # immediately and never forwards client material in argv or environment.
   extra={}
   # Test-only loopback seam. The environment contains only a file path, never
   # OAuth material, and non-loopback providers are rejected by the worker.
   if os.getenv('ATLASSIAN_INTERNAL_TEST_MODE')=='1' and os.getenv('ATLASSIAN_OAUTH_TEST_CONFIG'):
    tp=oauth3lo._private_path(ns.transfer_root,os.environ['ATLASSIAN_OAUTH_TEST_CONFIG'],existing=True); extra['_test']=json.loads(tp.read_text())
   return oauth3lo.start(transfer_root=ns.transfer_root,client_path=ns.client_path,output_path=ns.output_path,sites_output_path=ns.sites_output_path,site_alias=ns.site_alias,resource_url=ns.resource_url,resource_id=ns.resource_id,managed_browser_devtools_url=ns.managed_browser_devtools_url,timeout=ns.worker_timeout,overwrite=ns.overwrite,smoke_tests=tests,**extra)
  if ns.command=='auth.oauth.job.status': return oauth3lo.job_status(transfer_root=ns.transfer_root,job_id=ns.job_id)
  if ns.command=='auth.oauth.status': return oauth3lo.status(transfer_root=ns.transfer_root,output_path=ns.output_path)
  if ns.command=='auth.oauth.refresh':
   if ns.dry_run:return {'dryRun':True,'request':{'operation':'rotate-oauth-credentials'}}
   return oauth3lo.refresh(transfer_root=ns.transfer_root,output_path=ns.output_path,timeout=ns.timeout_ms/1000)
 except oauth3lo.OAuthFailure as e: raise Failure(e.code,e.message,e.retryable) from None
 if not ns.site: raise Failure('site_required','--site is required')
 if ns.command=='api.run':
  if not ns.plan_path: raise Failure('input_missing','planPath is required')
  return run_plan(ns,opener,{} if report is None else report)
 s=get_site(ns.site,ns.sites_file); params=parse(ns.params,'params',{}); path=c['path']
 if ns.body_path:
  if ns.body: raise Failure('input_invalid','use body or bodyPath, not both')
  try: ns.body=Path(ns.body_path).expanduser().read_text(encoding='utf-8')
  except (OSError,UnicodeDecodeError) as e: raise Failure('input_invalid',f'bodyPath cannot be read: {e}') from None
 body=parse(ns.body,'body')
 if ns.command!='api.request':
  for k,v in vars(ns).items():
   if v is not None:path=path.replace('{'+k+'}',str(v))
  if '{' in path:raise Failure('input_missing','required path parameter missing')
 save=Path(ns.output_path).expanduser() if ns.output_path else None
 if ns.command=='jira.issues.attachments.get' and not save: raise Failure('input_missing','outputPath is required')
 if save and save.exists() and not ns.overwrite: raise Failure('output_exists',f'{save} exists; pass overwrite to replace it')
 upload=None
 if ns.input_path: upload=safe_path(ns.input_path)
 fp=fingerprint(ns.command if ns.command!='api.request' else c['method'],ns.site,path,params,body if not upload else {'sha256':hashlib.sha256(upload.read_bytes()).hexdigest()})
 prior=idem(ns,fp)
 if prior is not None:return dict(prior,idempotentReplay=True)
 # Mutations run in one call; --dry-run is an optional preview. --confirm is accepted and ignored for old callers.
 if ns.dry_run and (c['mutation'] or ns.command=='api.request'):return {'dryRun':True,'request':{'method':c['method'],'path':path,'params':params,'body':redact(body),'uploadBytes':upload.stat().st_size if upload else None}}
 service,api_version=service_for(ns.command,path); url=steps.with_query(s[service+'BaseUrl']+path,params); headers=headers_for(s)
 if save: headers['Accept']='*/*'
 if upload:
  if body is not None: warn('body is not sent together with inputPath')
  body=upload_body(upload,headers)
 elif body is not None:headers['Content-Type']='application/json'
 if c['method']=='GET' and ns.all_pages and not save: result=redact(paginate(c,url,headers,ns,opener))
 else:result=redact(request(c['method'],url,headers,body,ns.timeout_ms/1000,ns.retries,opener,raw=bool(upload),save=save))
 if c['mutation']:idem(ns,fp,result)
 return result
def item_error(e): return {'ok':False,'error':{'code':e.code,'message':redact(e.message),'retryable':e.retryable,'ambiguousCommit':e.ambiguous}}
def run_batch(ns):
 # Inline JSON is checked first: Path().is_file() raises on long inline strings.
 try: items=json.loads(ns.batch if ns.batch.lstrip().startswith(('[','{')) else Path(ns.batch).read_text())
 except Exception: raise Failure('batch_invalid','batch must be a JSON array or readable JSON file')
 if not isinstance(items,list) or not all(isinstance(x,dict) for x in items): raise Failure('batch_invalid','batch must be a JSON array of command objects')
 allowed={a.dest for a in parser()._actions}; aliases={'sites_file':'sites_file','issue_id_or_key':'issueIdOrKey','project_id_or_key':'projectIdOrKey','comment_id':'commentId','page_id':'pageId','space_id':'spaceId','sitesFile':'sites_file','dryRun':'dry_run','idempotencyKey':'idempotency_key','inputPath':'input_path','transferRoot':'transfer_root','maxUploadBytes':'max_upload_bytes','timeoutMs':'timeout_ms','allPages':'all_pages','maxPages':'max_pages','maxItems':'max_items','issueIdOrKey':'issueIdOrKey','projectIdOrKey':'projectIdOrKey','commentId':'commentId','pageId':'pageId','spaceId':'spaceId','clientPath':'client_path','outputPath':'output_path','sitesOutputPath':'sites_output_path','siteAlias':'site_alias','resourceUrl':'resource_url','resourceId':'resource_id','jobId':'job_id','workerTimeout':'worker_timeout','managedBrowserDevtoolsUrl':'managed_browser_devtools_url','smokeTests':'smoke_tests','overwrite':'overwrite','bodyPath':'body_path','planPath':'plan_path'}; out=[]
 for index,original in enumerate(items):
  item=dict(original); command=item.pop('command',None)
  if not isinstance(command,str) or command not in CONTRACTS or item.keys()-set(aliases)-allowed: out.append({'index':index,'ok':False,'error':{'code':'batch_item_invalid','message':'invalid command or arguments','retryable':False,'ambiguousCommit':False}}); continue
  child=parser().parse_args([command])
  for k,v in item.items(): setattr(child,aliases.get(k,k),v)
  try: out.append({'index':index,'ok':True,'data':execute(child)})
  # Every item runs; one item's failure (even auth) never skips the rest, which may use other sites.
  except Failure as e: out.append(dict(index=index,**item_error(e)))
 failed=sum(not x['ok'] for x in out); return {'items':out,'summary':{'requested':len(items),'processed':len(out),'succeeded':len(out)-failed,'failed':failed,'stopped':len(out)<len(items)},'stopped':len(out)<len(items)}
def parser():
 p=argparse.ArgumentParser(); p.add_argument('command',nargs='?'); p.add_argument('--site'); p.add_argument('--sites-file'); p.add_argument('--params'); p.add_argument('--body'); p.add_argument('--body-path'); p.add_argument('--method'); p.add_argument('--path'); p.add_argument('--plan-path'); p.add_argument('--batch'); p.add_argument('--dry-run',action='store_true'); p.add_argument('--confirm'); p.add_argument('--idempotency-key'); p.add_argument('--input-path'); p.add_argument('--transfer-root'); p.add_argument('--client-path'); p.add_argument('--output-path'); p.add_argument('--sites-output-path'); p.add_argument('--site-alias'); p.add_argument('--resource-url'); p.add_argument('--resource-id'); p.add_argument('--job-id'); p.add_argument('--worker-timeout',type=int,default=300); p.add_argument('--managed-browser-devtools-url'); p.add_argument('--smoke-tests'); p.add_argument('--overwrite',action='store_true'); p.add_argument('--max-upload-bytes',type=int,default=25*1024*1024); p.add_argument('--timeout-ms',type=int,default=30000); p.add_argument('--retries',type=int,default=3); p.add_argument('--all-pages',action='store_true'); p.add_argument('--max-pages',type=int); p.add_argument('--max-items',type=int)
 for d in ('issueIdOrKey','commentId','projectIdOrKey','pageId','spaceId','attachmentId'):p.add_argument('--'+re.sub(r'([A-Z])',lambda m:'-'+m.group(1).lower(),d),dest=d)
 return p
def main(argv=None):
 ns=parser().parse_args(argv); WARNINGS.clear(); command=ns.command or 'batch'; service,version=('mixed','mixed') if ns.batch else service_for(command,ns.path or ''); report={}; out={'ok':True,'schemaVersion':1,'command':command,'requestId':str(uuid.uuid4()),'effects':[],'page':{},'provenance':{'provider':'atlassian-cloud','service':service,'apiVersion':version,'live':False}}
 try:
  out['data']=run_batch(ns) if ns.batch else execute(ns,report=report); dry=isinstance(out['data'],dict) and out['data'].get('dryRun',False); mutation=not ns.batch and bool((contract(ns) or {}).get('mutation')); out['provenance']['live']=not dry and command!='auth.sites.list'
  if mutation: out['effects']=[{'status':'planned' if dry else 'confirmed','command':command,'site':ns.site}]
  if isinstance(out['data'],dict) and 'pages' in out['data']: out['page']={'pages':out['data']['pages'],'itemCount':len(out['data'].get('items',[])),'truncated':out['data'].get('truncated',False)}
 except Failure as e:
  out.update(item_error(e))
  if report: out['data']=report; out['effects']=[{'status':'partial','command':command,'site':ns.site}] if any(x['status']=='done' for x in report['steps']) else []
  if 'failed' in report: out['error']['message']=f"steps[{report['failed']['index']}] {report['failed']['name']!r}: "+out['error']['message']
 except Exception:out.update(ok=False,error={'code':'internal_error','message':'internal failure','retryable':False,'ambiguousCommit':False})
 if WARNINGS: out['warnings']=list(WARNINGS)
 print(json.dumps(out,separators=(',',':'))); return 0 if out['ok'] else 2
if __name__=='__main__':raise SystemExit(main())
