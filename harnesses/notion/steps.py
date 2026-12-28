"""Plan files of REST steps, and the time budget of one call. Same file in harnesses/notion and harnesses/atlassian."""
from __future__ import annotations
import contextlib, fcntl, hashlib, http.client, json, os, re, socket, time, urllib.parse, uuid
from pathlib import Path

START=time.monotonic()
BUDGET=110.0 # seconds: execution.timeoutMs of the manifest (120 s) minus time to print the answer
RESERVE=30.0 # a step only starts while it still has this long to be answered
KEYS={"name","method","path","query","body","bodyPath","upload"}
HOLE=re.compile(r"\$(\$?)\{([^{}]*)\}")
SAME_CALL="Repeat the same call: finished steps are kept and not sent again"

class Unsure(RuntimeError):unknown=True
class OutOfTime(RuntimeError):unknown=False

def left()->float:return START+BUDGET-time.monotonic()
def timeout(seconds:float)->float:
 # A caller who asks for more than one Gateway call can last is not run by the Gateway.
 return seconds if seconds>BUDGET else max(1.0,min(seconds,left()))
def retry_after(headers)->float|None:
 try:return max(0.0,float(headers.get("Retry-After")))
 except (TypeError,ValueError):return None
NETWORK=(OSError,http.client.HTTPException)
def never_sent(e:Exception)->bool:return isinstance(getattr(e,"reason",e),(ConnectionRefusedError,socket.gaierror))
def url_path(path:str)->str:return urllib.parse.quote(path,safe="/:?&=%@!$'()*+,;~")
def query_string(query:dict)->str:
 flat=[(k,x) for k,v in query.items() for x in (v if isinstance(v,(list,tuple)) else [v])]
 return urllib.parse.urlencode([(k,json.dumps(x) if isinstance(x,bool) else x) for k,x in flat])
def with_query(url:str,query:dict)->str:return url+(("&" if "?" in url else "?")+query_string(query) if query else "")

def strings(v):
 if isinstance(v,str):yield v
 elif isinstance(v,dict):
  for k,x in v.items():yield k;yield from strings(x)
 elif isinstance(v,list):
  for x in v:yield from strings(x)
def holes(v)->list[str]:return [m[2] for s in strings(v) for m in HOLE.finditer(s) if not m[1]]
def lookup(hole:str,answers:dict):
 name,*keys=hole.split(".")
 if name not in answers:raise ValueError(f"${{{hole}}}: no earlier step is named {name!r} (write $${{...}} for literal text)")
 v=answers[name]
 for k in keys:
  # A column may be called "No." or "a{b}": such letters are written %2E, %7B, %7D.
  k=k if isinstance(v,dict) and k in v else urllib.parse.unquote(k)
  if isinstance(v,dict) and k in v:v=v[k]
  elif isinstance(v,list) and k.isdigit() and int(k)<len(v):v=v[int(k)]
  else:raise ValueError(f"${{{hole}}}: the answer of step {name!r} has no {k!r} there; it has "+(", ".join(v) if isinstance(v,dict) else f"{len(v)} items" if isinstance(v,list) else type(v).__name__))
 return v
def fill(v,answers:dict):
 if isinstance(v,str):
  whole=HOLE.fullmatch(v)
  if whole and not whole[1]:return lookup(whole[2],answers)
  def text(m):
   if m[1]:return m[0][1:]
   x=lookup(m[2],answers);return x if isinstance(x,str) else json.dumps(x,ensure_ascii=False)
  return HOLE.sub(text,v)
 if isinstance(v,dict):return {str(fill(k,answers)):fill(x,answers) for k,x in v.items()}
 if isinstance(v,list):return [fill(x,answers) for x in v]
 return v

def load(plan_path:str,bare_upload:bool)->list[dict]:
 def read(path,label):
  try:return json.loads(Path(path).read_text(encoding="utf-8"))
  except (OSError,ValueError) as e:raise ValueError(f"{label} must be a readable JSON file: {e}") from None
 plan=read(plan_path,"planPath");raw=plan.get("steps") if isinstance(plan,dict) else None
 if not isinstance(raw,list) or not raw or not all(isinstance(x,dict) for x in raw):raise ValueError('the plan must be {"steps":[{...}, ...]}')
 out=[]
 for i,x in enumerate(raw):
  step={"query":{},"body":None,"upload":None,"path":None,**x,"name":str(x.get("name",i))};at=f"steps[{i}] {step['name']!r}"
  if set(x)-KEYS:raise ValueError(f"{at}: unknown key {', '.join(sorted(set(x)-KEYS))}; known are {', '.join(sorted(KEYS))}")
  if "." in step["name"] or "{" in step["name"] or "}" in step["name"]:raise ValueError(f"{at}: a name cannot hold . {{ or }}")
  if step["name"] in {y["name"] for y in out}:raise ValueError(f"{at}: the name is used twice")
  if not step["path"] and not (step["upload"] and bare_upload):raise ValueError(f"{at}: path is required")
  if not step.get("method") and not step["upload"]:raise ValueError(f"{at}: method is required")
  if not isinstance(step["query"],dict):raise ValueError(f"{at}: query must be an object")
  if ("body" in x)+("bodyPath" in x)+("upload" in x)>1:raise ValueError(f"{at}: use only one of body, bodyPath and upload")
  if "bodyPath" in step:step["body"]=read(step.pop("bodyPath"),f"{at}: bodyPath")
  step["method"]=str(step.get("method") or "POST").upper();out.append(step)
 return out

@contextlib.contextmanager
def alone(plan_path:str):
 """One call at a time for a plan: two at once would make everything twice. The lock ends with the process."""
 try:f=open(plan_path,"rb")
 except OSError as e:raise ValueError(f"planPath must be a readable JSON file: {e}") from None
 with f:
  try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:raise ValueError("this plan is being carried out by another call right now; wait for its answer, then repeat the call to see the result") from None
  yield

def run(plan_path:str,report:dict,send,**how)->None:
 with alone(plan_path):_run(plan_path,report,send,**how)

def _run(plan_path:str,report:dict,send,*,preview:bool,repeatable,unsure,brief,target:str="",bare_upload:bool=False)->None:
 """Fills report step by step, so that it holds what was made when an exception leaves this function."""
 steps=load(plan_path,bare_upload);state_path=Path(plan_path+".state.json")
 try:kept=json.loads(state_path.read_text(encoding="utf-8"))["steps"] if state_path.exists() else {}
 except (OSError,ValueError,KeyError,TypeError) as e:raise ValueError(f"{state_path} cannot be read ({e!r}); delete it to start anew") from None
 def save(name,entry):
  kept.pop(name,None)
  if entry:kept[name]=entry
  tmp=state_path.with_name(state_path.name+"."+uuid.uuid4().hex)
  with open(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w",encoding="utf-8") as f:json.dump({"steps":kept},f,ensure_ascii=False,indent=1)
  os.replace(tmp,state_path)
 finished=lambda name:kept.get(name,{}).get("status")=="done"
 problems=[f"finished step {n!r} is no longer in the plan" for n in kept if finished(n) and n not in {s["name"] for s in steps}]
 digests=[hashlib.sha256(json.dumps([target,s],sort_keys=True).encode()).hexdigest() for s in steps]
 for i,s in enumerate(steps):
  if finished(s["name"]) and kept[s["name"]]["hash"]!=digests[i]:problems.append(f"steps[{i}] {s['name']!r} was carried out already and has been edited since")
  elif kept.get(s["name"],{}).get("status") in ("unknown","partial") and kept[s["name"]]["hash"]!=digests[i]:problems.append(f"steps[{i}] {s['name']!r} was sent before with other content and its answer never arrived")
 if problems:raise ValueError("; ".join(problems)+f". Is this another job? Save the plan under a new name. Otherwise undo that edit, or delete {state_path} to start anew (everything is then made again)")
 answers={}
 for i,s in enumerate(steps):
  if finished(s["name"]):answers[s["name"]]=kept[s["name"]]["answer"];continue
  if s["upload"] and not os.path.isfile(s["upload"]):problems.append(f"steps[{i}] {s['name']!r}: upload file {s['upload']} is missing")
  for hole in holes([s["path"],s["query"],s["body"]]):
   source=hole.split(".")[0]
   if source in {x["name"] for x in steps[:i]} and source not in answers:continue
   try:lookup(hole,answers)
   except ValueError as e:problems.append(f"steps[{i}] {s['name']!r}: {e}")
 if problems:raise ValueError("; ".join(problems))
 report.update(complete=False,total=len(steps),statePath=str(state_path),steps=[])
 if preview:
  report["steps"]=[{"name":s["name"],"status":kept.get(s["name"],{}).get("status","planned"),"method":s["method"],"path":s["path"],**({"upload":s["upload"]} if s["upload"] else {}),"placeholders":holes([s["path"],s["query"],s["body"]])} for s in steps];return
 for i,s in enumerate(steps):
  name=s["name"];entry=kept.get(name,{})
  if finished(name):report["steps"].append({"name":name,"status":"done_before",**brief(entry["answer"])});continue
  if left()<RESERVE and entry.get("status")!="unknown":
   report["next"]=f"Time for one call is used up. {SAME_CALL}; it continues with steps[{i}] {name!r}.";return
  try:
   if entry.get("status")=="unknown":raise Unsure("it was sent before and its answer never arrived")
   call=dict(s,path=str(fill(s["path"] or "",answers)),query=fill(s["query"],answers),body=fill(s["body"],answers))
   # Written before sending: if the process dies while waiting, the next call knows the step may have been made.
   if not repeatable(call):save(name,{"hash":digests[i],"status":"unknown","answer":None})
   else:call.update(progress=entry.get("answer") or {},keep=lambda progress:save(name,{"hash":digests[i],"status":"partial","answer":progress}))
   answer=send(call)
  except OutOfTime:
   report["next"]=f"Time for one call is used up. {SAME_CALL}; it continues inside steps[{i}] {name!r}.";return
  except Exception as e:
   unknown=unsure(e) and kept.get(name,{}).get("status")=="unknown"
   if name in kept and not unsure(e):save(name,None)
   report["steps"].append({"name":name,"status":"unknown" if unknown else "failed"});report["failed"]={"index":i,"name":name}
   report["next"]=(f"Look whether steps[{i}] {name!r} was made. If not: remove its entry from {state_path}. If it was: set its status there to \"done\" and its answer to the object as the API returns it. Then repeat the same call." if unknown
    else f"Correct the cause, then repeat the same call: finished steps are kept and not sent again; it continues with steps[{i}] {name!r}.")
   raise
  save(name,{"hash":digests[i],"status":"done","answer":answer});answers[name]=answer
  report["steps"].append({"name":name,"status":"done",**brief(answer)})
 report["complete"]=True
 if all(x["status"]=="done_before" for x in report["steps"]):report["next"]="Nothing was sent: every step had been carried out by an earlier call. For another job save the plan under a new name."
