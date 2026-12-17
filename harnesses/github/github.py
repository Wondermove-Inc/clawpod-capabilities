#!/usr/bin/env python3
"""JSON wrapper around the real GitHub CLI (`gh`). GitHub decides what is allowed; local checks only warn."""
from __future__ import annotations
import argparse, hashlib, json, os, pwd, re, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from urllib.parse import quote

READ={
 "repo.view":["repo","view","{repo}","--json","nameWithOwner,description,url,visibility,defaultBranchRef"],
 "issue.list":["issue","list","--repo","{repo}","--state","{state}","--limit","{limit}","--json","number,title,state,url,author,labels,updatedAt"],
 "issue.get":["issue","view","{number}","--repo","{repo}","--json","number,title,body,state,url,author,labels,comments,updatedAt"],
 "pr.list":["pr","list","--repo","{repo}","--state","{state}","--limit","{limit}","--json","number,title,state,url,author,isDraft,updatedAt"],
 "pr.view":["pr","view","{number}","--repo","{repo}","--json","number,title,body,state,url,author,isDraft,mergeable,reviewDecision,statusCheckRollup"],
 "pr.checks":["pr","checks","{number}","--repo","{repo}","--json","name,state,link,bucket,event,workflow"],
 "run.list":["run","list","--repo","{repo}","--limit","{limit}","--json","databaseId,name,status,conclusion,url,workflowName,createdAt,updatedAt"],
 "run.view":["run","view","{run_id}","--repo","{repo}","--json","databaseId,name,status,conclusion,url,jobs,workflowName"],
 "run.logs":["run","view","{run_id}","--repo","{repo}","--log-failed"],
 "release.list":["release","list","--repo","{repo}","--limit","{limit}","--json","tagName,name,isDraft,isPrerelease,publishedAt,url"],
 "release.view":["release","view","{tag}","--repo","{repo}","--json","tagName,name,body,isDraft,isPrerelease,publishedAt,url,assets"],
 "api.get":["api","--method","GET","{endpoint}"],
}
MUTATE={
 "repo.create":[],
 "repo.push":[],
 "issue.create":["issue","create","--repo","{repo}","--title","{title}","--body","{body}"],"issue.comment":["issue","comment","{number}","--repo","{repo}","--body","{body}"],"issue.close":["issue","close","{number}","--repo","{repo}"],"issue.reopen":["issue","reopen","{number}","--repo","{repo}"],
 "pr.create":["pr","create","--repo","{repo}","--title","{title}","--body","{body}","--head","{head}","--base","{base}"],"pr.comment":["pr","comment","{number}","--repo","{repo}","--body","{body}"],"pr.review":["pr","review","{number}","--repo","{repo}","--{review}","--body","{body}"],"pr.merge":["pr","merge","{number}","--repo","{repo}","--{merge_method}"],
 "run.rerun":["run","rerun","{run_id}","--repo","{repo}"],"run.cancel":["run","cancel","{run_id}","--repo","{repo}"],"release.create":["release","create","{tag}","--repo","{repo}","--title","{title}","--notes","{body}"],"release.upload":["release","upload","{tag}","{file}","--repo","{repo}","--clobber"],
 "release.body.update":[],
}
DESTRUCTIVE={"issue.close","pr.merge","run.cancel","release.upload"}
REQUIRED={"repo.create":["repo","visibility"],"repo.push":["repo","source","remote_branch"],"repo.view":["repo"],"issue.list":["repo"],"issue.get":["repo","number"],"issue.create":["repo","title"],"issue.comment":["repo","number","body"],"issue.close":["repo","number"],"issue.reopen":["repo","number"],"pr.list":["repo"],"pr.view":["repo","number"],"pr.checks":["repo","number"],"pr.create":["repo","title","head","base"],"pr.comment":["repo","number","body"],"pr.review":["repo","number","review"],"pr.merge":["repo","number"],"run.list":["repo"],"run.view":["repo","run_id"],"run.logs":["repo","run_id"],"run.rerun":["repo","run_id"],"run.cancel":["repo","run_id"],"release.list":["repo"],"release.view":["repo","tag"],"release.create":["repo","tag","title"],"release.upload":["repo","tag","file"],"release.body.update":["repo","tag","body"],"api.get":["endpoint"]}
REDACTION_PATTERN=re.compile(r"(?i)(gh[pousr]_[A-Za-z0-9_]{10,}|github_pat_[A-Za-z0-9_]{10,}|bearer\s+\S+|(?:token|secret|password|authorization)[=:]\s*\S+|AKIA[0-9A-Z]{16})")
# Preview text: hide only strings shaped like real credentials, so placeholders such as "token: null" stay readable.
CONTENT_SECRET=re.compile(r"(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|AKIA[0-9A-Z]{16}|(?i:bearer)\s+[A-Za-z0-9._~+/=-]{20,})")
HOST=re.compile(r"(?=.{1,253}\Z)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*")
def redact(v): return REDACTION_PATTERN.sub("[REDACTED]",v)
def envelope(command,ok,data=None,error=None,effects=None,warnings=None):
 d={"ok":ok,"schemaVersion":1,"command":command,"requestId":str(uuid.uuid4()),"effects":effects or [],"provenance":{"backend":"gh","host":"redacted"}}
 if data is not None:d["data"]=data
 if error is not None:d["error"]=error
 if warnings:d["warnings"]=warnings
 return d
def parser():
 p=argparse.ArgumentParser();p.add_argument("command")
 for n in ("host","expected-account","repo","source","source-branch","remote-branch","expected-remote-sha","visibility","description","homepage","state","number","run-id","title","body","head","base","review","merge-method","tag","file","endpoint","confirm"):p.add_argument("--"+n)
 p.add_argument("--limit",type=int,default=20);p.add_argument("--timeout-ms",type=int,default=20000);p.add_argument("--retries",type=int,default=1);p.add_argument("--dry-run",action="store_true");p.set_defaults(host=None,state="open",body=None,review="comment",merge_method="squash");return p
def validate(a):
 if a.command not in READ and a.command not in MUTATE and a.command!="auth.status":raise ValueError("unknown command")
 if a.host is None:a.host="github.com"
 for key in REQUIRED.get(a.command,[]):
  value=getattr(a,key)
  if value is None or (value=="" and not (a.command=="release.body.update" and key=="body")):raise ValueError(f"missing --{key.replace('_','-')}")
 if not HOST.fullmatch(a.host):raise ValueError("host must be an exact DNS hostname")
 if a.expected_account and not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})",a.expected_account):raise ValueError("invalid expected account")
 if a.repo and not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,99})/[A-Za-z0-9](?:[A-Za-z0-9_.-]{0,99})",a.repo):raise ValueError("repo must be exact owner/name")
 if a.command=="repo.create":
  a.visibility=a.visibility.lower()
  # The value becomes a gh flag (--private/--public/--internal), so anything else is malformed.
  if a.visibility not in {"private","public","internal"}:raise ValueError("visibility must be private, public, or internal")
 if a.expected_remote_sha is not None and not re.fullmatch(r"[0-9a-fA-F]{40}|[0-9a-fA-F]{64}",a.expected_remote_sha):raise ValueError("--expected-remote-sha must be a full commit SHA")
 allowed_states={"issue.list":{"open","closed","all"},"pr.list":{"open","closed","merged","all"}}
 if a.command in allowed_states and a.state not in allowed_states[a.command]:raise ValueError(f"invalid state for {a.command}")
 for value,name in ((a.number,"number"),(a.run_id,"run-id")):
  if value is not None and (not value.isdigit() or int(value)<1):raise ValueError(f"--{name} must be a positive integer")
 if a.endpoint is not None and a.endpoint.startswith("-"):raise ValueError("--endpoint must be an API path, not a flag")
 if a.limit<1 or a.timeout_ms<1 or a.retries<0:raise ValueError("--limit and --timeout-ms must be positive and --retries non-negative")
 # Both values become gh flags (--approve, --squash, ...), so anything else is malformed.
 if a.review not in {"approve","request-changes","comment"} or a.merge_method not in {"merge","squash","rebase"}:raise ValueError("invalid review or merge method")
 if a.command=="release.upload" and not Path(a.file).is_file():raise ValueError("upload file does not exist")
 if a.body is None:a.body=""
def format_argv(t,a):return [x.format(**vars(a)) for x in t]
def _gh_env():
 env={**os.environ,"GH_PROMPT_DISABLED":"1"}
 if not env.get("HOME"):
  try:home=pwd.getpwuid(os.geteuid()).pw_dir
  except KeyError as e:raise RuntimeError("cannot resolve the system account home for GitHub CLI authentication") from e
  if not home or not os.path.isabs(home):raise RuntimeError("system account home is invalid")
  env["HOME"]=home
 return env
def run_gh(argv,a,retryable=True,input_data=None):
 exe=shutil.which("gh")
 if not exe:raise RuntimeError("GitHub CLI `gh` is not installed")
 for i in range(1+(a.retries if retryable else 0)):
  try:
   if not retryable:a.mutation_backend_started=True
   r=subprocess.run([exe]+argv,input=input_data,capture_output=True,timeout=a.timeout_ms/1000,env=_gh_env())
  except subprocess.TimeoutExpired:raise RuntimeError("gh command timed out")
  text=redact(r.stdout.decode("utf-8","replace"));error=redact(r.stderr.decode("utf-8","replace"))
  if r.returncode==0:
   try:return json.loads(text) if text.strip() else {"message":error.strip() or "completed"}
   except json.JSONDecodeError:return {"text":text.rstrip()}
  transient="rate limit" in error.lower() or r.returncode==75
  if not transient or i==a.retries or not retryable:raise RuntimeError(error.strip() or f"gh exited {r.returncode}")
  time.sleep(min(.1*(2**i),.4))
def auth_status(a):
 data=run_gh(["api","--hostname",a.host,"--method","GET","user","--jq","{login:.login}"],a,True)
 login=data.get("login") if isinstance(data,dict) else None
 if not isinstance(login,str) or not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})",login):raise RuntimeError("authenticated account response was invalid")
 if a.expected_account is not None and login!=a.expected_account:a.warnings.append(f"signed in as {login}, not --expected-account {a.expected_account}")
 return {"host":a.host,"login":login,"authenticated":True}
def _release_endpoint(repo,release_id):return f"repos/{repo}/releases/{release_id}"
def _release_snapshot(release,expected_tag,expected_id=None,warnings=None):
 if not isinstance(release,dict):raise RuntimeError("release response was not an object")
 release_id=release.get("id")
 if isinstance(release_id,bool) or not isinstance(release_id,int) or release_id<1:raise RuntimeError("release response did not contain a positive numeric id")
 if warnings is not None and release.get("tag_name")!=expected_tag:warnings.append(f"release tag is {release.get('tag_name')!r}, not --tag {expected_tag!r}")
 metadata={k:v for k,v in release.items() if k not in {"body","updated_at","assets"}}
 return release_id,{"metadata":metadata,"assets":release.get("assets")}
def _snapshot_digest(snapshot):
 raw=json.dumps(snapshot,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
 return hashlib.sha256(raw).hexdigest()
def _get_release_by_tag(a):
 endpoint=f"repos/{a.repo}/releases/tags/{quote(a.tag,safe='')}"
 release=run_gh(["api","--hostname",a.host,"--method","GET",endpoint],a,True)
 release_id,snapshot=_release_snapshot(release,a.tag,warnings=a.warnings)
 return release,release_id,snapshot
def release_body_update(a,mutate):
 before,release_id,snapshot=_get_release_by_tag(a)
 endpoint=_release_endpoint(a.repo,release_id);digest=_snapshot_digest(snapshot)
 preview={"backend":"gh","operation":a.command,"target":a.repo,"tag":a.tag,"releaseId":release_id,"endpoint":endpoint,"request":{"method":"PATCH","jsonKeys":["body"]},"changes":{"body":{"before":before.get("body"),"after":a.body}},"protectedSnapshot":{"fields":sorted(snapshot["metadata"]),"digest":digest,"assetCount":len(snapshot["assets"] or [])},"idempotency":"mutation is never retried; post-mutation state is independently read back and verified"}
 if not mutate:return {"preview":preview}
 payload=json.dumps({"body":a.body},separators=(",",":"),ensure_ascii=False).encode("utf-8")
 run_gh(["api","--hostname",a.host,"--method","PATCH",endpoint,"--input","-"],a,retryable=False,input_data=payload)
 after=run_gh(["api","--hostname",a.host,"--method","GET",endpoint],a,True)
 _,after_snapshot=_release_snapshot(after,a.tag)
 body=(after.get("body") or "")==a.body;meta=after_snapshot["metadata"]==snapshot["metadata"];assets=after_snapshot["assets"]==snapshot["assets"]
 _readback_warning(a,"release body update",[n for n,ok in (("body",body),("protected metadata",meta),("assets",assets)) if not ok])
 return {"releaseId":release_id,"tag":a.tag,"endpoint":endpoint,"bodyMatched":body,"protectedMetadataMatched":meta,"assetsMatched":assets,"protectedSnapshotDigest":digest,"readback":"independent GET by numeric release id"}
def _readback_warning(a,what,mismatches):
 # The change already happened; a readback difference is reported, never turned into a failure.
 if mismatches:a.warnings.append(f"{what} readback differs: "+", ".join(mismatches))
def _run_local_git(source,args,a):
 exe=shutil.which("git")
 if not exe:raise RuntimeError("git is not installed")
 try:r=subprocess.run([exe,"-C",str(source)]+args,capture_output=True,timeout=a.timeout_ms/1000,env={**os.environ,"GIT_TERMINAL_PROMPT":"0"})
 except subprocess.TimeoutExpired as e:raise RuntimeError("git inspection timed out") from e
 out=redact(r.stdout.decode("utf-8","replace")).strip();err=redact(r.stderr.decode("utf-8","replace")).strip()
 if r.returncode:raise RuntimeError(err or f"git exited {r.returncode}")
 return out

def _git_or_none(source,args,a):
 try:return _run_local_git(source,args,a) or None
 except RuntimeError:return None

def _validate_branch_name(source,branch,a,flag):
 try:_run_local_git(".",["check-ref-format","--branch",branch],a)  # pure syntax check; must not depend on --source
 except RuntimeError as e:raise ValueError(f"--{flag} is not a valid Git branch name") from e

def _inspect_source(a):
 # Facts for the preview and readback only; git/gh decide whether the source can be pushed.
 source=Path(a.source)
 branch=_git_or_none(source,["symbolic-ref","--quiet","--short","HEAD"],a)
 head=_git_or_none(source,["rev-parse","--verify","HEAD"],a)
 try:dirty=_run_local_git(source,["status","--porcelain=v1","--untracked-files=all"],a)
 except RuntimeError:dirty=None  # not a readable git checkout: cleanliness unknown
 if dirty:a.warnings.append("source has uncommitted changes; only committed history is pushed")
 if branch is None:a.warnings.append("source HEAD is not on a branch")
 return source,branch,head.lower() if head else None,(None if dirty is None else not dirty)

def _remote_branch(a):
 endpoint=f"repos/{a.repo}/git/matching-refs/heads/{quote(a.remote_branch,safe='')}"
 refs=run_gh(["api","--hostname",a.host,"--method","GET",endpoint],a,True)
 if not isinstance(refs,list):raise RuntimeError("remote matching-refs response was not an array")
 exact=[item for item in refs if isinstance(item,dict) and item.get("ref")==f"refs/heads/{a.remote_branch}"]
 if not exact:return None
 obj=exact[0].get("object")
 sha=obj.get("sha") if isinstance(obj,dict) else None
 return sha.lower() if isinstance(sha,str) else None

def _git_push(source,a,src):
 exe=shutil.which("git");gh=shutil.which("gh")
 if not exe:raise RuntimeError("git is not installed")
 if not gh:raise RuntimeError("gh is not installed")
 with tempfile.TemporaryDirectory(prefix="github-push-") as td:
  askpass=Path(td)/"askpass";askpass.write_text(f'#!/bin/sh\nif [ -n "$GH_TOKEN" ]; then printf %s "$GH_TOKEN"; else exec {gh} auth token --hostname "$GH_HOST"; fi\n');askpass.chmod(0o700)
  env={**_gh_env(),"GIT_TERMINAL_PROMPT":"0","GIT_ASKPASS":str(askpass),"GIT_ASKPASS_REQUIRE":"force","GH_HOST":a.host}
  argv=[exe,"-C",str(source),"push",f"https://x-access-token@{a.host}/{a.repo}.git",f"{src}:refs/heads/{a.remote_branch}"]
  try:
   a.mutation_backend_started=True
   r=subprocess.run(argv,capture_output=True,timeout=a.timeout_ms/1000,env=env)
  except subprocess.TimeoutExpired as e:raise RuntimeError("git push timed out") from e
 if r.returncode:
  error=redact(r.stderr.decode("utf-8","replace")).strip()
  raise RuntimeError(error or f"git push exited {r.returncode}")

def repo_push(a,mutate):
 source,branch,head,clean=_inspect_source(a)
 _validate_branch_name(source,a.remote_branch,a,"remote-branch")
 src="HEAD"
 if a.source_branch is not None and a.source_branch!=branch:
  _validate_branch_name(source,a.source_branch,a,"source-branch")
  src=f"refs/heads/{a.source_branch}";head=(_git_or_none(source,["rev-parse","--verify",src],a) or "").lower() or None
 # Pre-push lookups are informational; a failed lookup (e.g. empty repository) never stops the push.
 try:
  if a.expected_account:auth_status(a)
 except RuntimeError as e:a.warnings.append(f"account check skipped: {e}")
 try:remote_before=_remote_branch(a)
 except RuntimeError as e:remote_before=None;a.warnings.append(f"remote branch lookup skipped: {e}")
 expected=a.expected_remote_sha.lower() if a.expected_remote_sha else None
 if expected is not None and remote_before!=expected:a.warnings.append(f"remote branch is at {remote_before}, not --expected-remote-sha {expected}; pushing anyway (GitHub rejects non-fast-forward)")
 preview={"backend":"git+gh","operation":a.command,"target":{"host":a.host,"repo":a.repo,"expectedAccount":a.expected_account},"source":{"branch":a.source_branch or branch,"head":head,"clean":clean},"remote":{"branch":a.remote_branch,"currentSha":remote_before,"expectedRemoteSha":expected},"refspec":f"{src}:refs/heads/{a.remote_branch}","force":False,"idempotency":"push is never retried once started; independent branch ref and repository metadata readback follows"}
 if not mutate:return {"preview":preview}
 _git_push(source,a,src)
 ref=run_gh(["api","--hostname",a.host,"--method","GET",f"repos/{a.repo}/git/ref/heads/{quote(a.remote_branch,safe='')}"],a,True)
 repo=run_gh(["repo","view",a.repo,"--json","nameWithOwner,visibility,url"],a,True)
 remote_sha=(ref.get("object") or {}).get("sha") if isinstance(ref,dict) and isinstance(ref.get("object"),dict) else ref.get("sha") if isinstance(ref,dict) else None
 repo=repo if isinstance(repo,dict) else {}
 visibility=repo["visibility"].lower() if isinstance(repo.get("visibility"),str) else None
 verified=isinstance(remote_sha,str) and remote_sha.lower()==head
 _readback_warning(a,"repository push",[] if verified else ["remote commit"])
 return {"nameWithOwner":repo.get("nameWithOwner",a.repo),"visibility":visibility,"url":repo.get("url"),"sourceBranch":a.source_branch or branch,"remoteBranch":a.remote_branch,"sourceHead":head,"remoteCommitSha":remote_sha.lower() if isinstance(remote_sha,str) else None,"verified":verified,"readback":"independent repository metadata and branch ref queries"}

def repo_create(a,mutate):
 source,branch,head,clean=_inspect_source(a) if a.source else (None,None,None,None)
 preview={"backend":"gh","operation":a.command,"target":a.repo,"visibility":a.visibility,"source":{"branch":branch,"head":head,"clean":clean} if source else None,"descriptionLength":len(a.description or ""),"homepage":a.homepage,"idempotency":"mutation is never retried; repository creation or push may be ambiguous once started; independent provider readback follows"}
 if not mutate:return {"preview":preview}
 argv=["repo","create",a.repo,"--"+a.visibility]
 if a.description is not None:argv.extend(["--description",a.description])
 if source:argv.extend(["--source",str(source),"--remote","origin","--push"])
 if a.homepage is not None:argv.extend(["--homepage",a.homepage])
 run_gh(argv,a,retryable=False)
 repo=run_gh(["repo","view",a.repo,"--json","nameWithOwner,visibility,defaultBranchRef,url"],a,True)
 repo=repo if isinstance(repo,dict) else {}
 remote_sha=None
 if source and branch:
  ref=run_gh(["api","--hostname",a.host,"--method","GET",f"repos/{a.repo}/git/ref/heads/{quote(branch,safe='')}","--jq","{sha:.object.sha}"],a,True)
  remote_sha=ref.get("sha") if isinstance(ref,dict) else None
 default=(repo.get("defaultBranchRef") or {}).get("name")
 visibility=repo["visibility"].lower() if isinstance(repo.get("visibility"),str) else None
 mismatches=[]
 if repo.get("nameWithOwner")!=a.repo:mismatches.append("target")
 if visibility!=a.visibility:mismatches.append("visibility")
 if source and branch and default!=branch:mismatches.append("default branch")
 if source and branch and (not isinstance(remote_sha,str) or remote_sha.lower()!=head):mismatches.append("remote commit")
 _readback_warning(a,"repository creation",mismatches)
 return {"nameWithOwner":repo.get("nameWithOwner",a.repo),"visibility":visibility,"defaultBranch":default,"url":repo.get("url"),"sourceHead":head,"remoteCommitSha":remote_sha.lower() if isinstance(remote_sha,str) else None,"verified":not mismatches,"readback":"independent repository metadata and branch ref queries"}

def main():
 a=parser().parse_args();a.mutation_backend_started=False;a.warnings=[];effects=[]
 try:
  validate(a)
  # Mutations act in one call; --dry-run previews instead. --confirm is accepted and ignored for older callers.
  mutate=a.command in MUTATE and not a.dry_run
  if a.command=="repo.create":data=repo_create(a,mutate)
  elif a.command=="repo.push":data=repo_push(a,mutate)
  elif a.command=="release.body.update":data=release_body_update(a,mutate)
  elif a.command in MUTATE:
   preview={"backend":"gh","operation":a.command,"target":a.repo,"destructive":a.command in DESTRUCTIVE,"clobbersExistingAsset":a.command=="release.upload","idempotency":"best-effort local receipt only; backend commit may be ambiguous"}
   # Echo what will be published so the dry run can be read as the final text.
   preview["content"]={k:CONTENT_SECRET.sub("[REDACTED]",getattr(a,k)) for k in ("number","title","body","head","base","review","merge_method","tag","run_id","file") if any("{"+k+"}" in x for x in MUTATE[a.command]) and getattr(a,k,None) is not None}
   data=run_gh(format_argv(MUTATE[a.command],a),a,retryable=False) if mutate else {"preview":preview}
  elif a.command=="auth.status":data=auth_status(a)
  else:data=run_gh(format_argv(READ[a.command],a),a,True)
  if mutate:effects=[{"type":"externalSideEffect","operation":a.command,"target":a.repo}]
  print(json.dumps(envelope(a.command,True,data,effects=effects,warnings=a.warnings),separators=(",",":")))
 except (ValueError,RuntimeError,OSError,json.JSONDecodeError) as e:
  mutation=getattr(a,"command","") in MUTATE
  error={"code":"command_failed","message":redact(str(e)),"retryable":False if mutation else "rate limit" in str(e).lower(),"ambiguousCommit":bool(mutation and getattr(a,"mutation_backend_started",False))}
  print(json.dumps(envelope(getattr(a,"command","unknown"),False,error=error,warnings=getattr(a,"warnings",None)),separators=(",",":")));print(redact(str(e))[:4096],file=sys.stderr);raise SystemExit(2)
if __name__=="__main__":main()
