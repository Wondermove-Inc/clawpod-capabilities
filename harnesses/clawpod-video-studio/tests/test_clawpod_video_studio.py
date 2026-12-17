import hashlib, importlib.util, json, os, shutil, stat, subprocess, sys, tempfile, time, unittest
from pathlib import Path
from unittest import mock
ROOT=Path(__file__).resolve().parents[1]
CLI=ROOT/'clawpod_video_studio.py'
spec=importlib.util.spec_from_file_location('om',CLI); om=importlib.util.module_from_spec(spec); spec.loader.exec_module(om)

def resolved_runtime():
 return om.runtime({},required=False)
NEEDS_RUNTIME=unittest.skipUnless(resolved_runtime(),'OpenMontage runtime is not installed on this host')
NEEDS_RUNTIME_VENV=unittest.skipUnless(resolved_runtime() and (resolved_runtime()/'.clawpod-venv'/'bin'/'python').exists(),'OpenMontage runtime venv is not installed on this host')

class HarnessTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); self.root=Path(self.t.name)/'state'
 def tearDown(self): self.t.cleanup()
 def invoke(self,cmd,payload=None,**opts):
  argv=[sys.executable,str(CLI),cmd,'--root',str(self.root)]
  if payload is not None: argv+=['--input-json',json.dumps(payload)]
  for k,v in opts.items(): argv += ['--'+k.replace('_','-'),str(v)]
  p=subprocess.run(argv,text=True,capture_output=True); self.assertTrue(p.stdout,p.stderr); return p,json.loads(p.stdout)
 def create(self,pid='demo',pipeline='animated-explainer'):
  p,o=self.invoke('project.create',{'projectId':pid,'pipelineId':pipeline,'idempotencyKey':'k'})
  if (o.get('error') or {}).get('code')=='RUNTIME_NOT_FOUND':self.skipTest('OpenMontage runtime is not installed on this host')
  self.assertEqual(p.returncode,0); return o
 def wait_job(self,jid,states=('succeeded','failed','cancelled'),timeout=8):
  deadline=time.time()+timeout; last=None
  while time.time()<deadline:
   _,last=self.invoke('run.status',{'jobId':jid})
   if last['data']['state'] in states: return last['data']
   time.sleep(.05)
  self.fail(f'job {jid} did not reach {states}: {last}')
 def test_every_command_declared(self):
  manifest=json.loads((ROOT/'harness.json').read_text()); self.assertEqual(set(manifest['commands']),set(om.COMMANDS)); self.assertEqual(manifest['name'],'clawpod-video-studio'); self.assertEqual(manifest['title'],'ClawPod Video Studio')
 def test_stable_envelope(self):
  p,o=self.invoke('system.version'); self.assertEqual(p.returncode,0); self.assertEqual(o['schemaVersion'],'1.0'); self.assertTrue(o['ok']); self.assertIsNone(o['error'])
 @NEEDS_RUNTIME
 def test_all_pipelines_and_documentary_patch(self):
  p,o=self.invoke('pipeline.list'); self.assertGreaterEqual(len(o['data']['items']),13)
  for item in o['data']['items']:
   self.assertGreater(item['stageCount'],0); self.assertTrue(item['manifestDigest'].startswith('sha256:'))
   for stage in item['stages']:
    self.assertIsInstance(stage['tools'],list); self.assertIsInstance(stage['checkpointRequired'],bool); self.assertIsInstance(stage['produces'],list)
  documentary=next(item for item in o['data']['items'] if item['id']=='documentary-montage'); self.assertTrue(documentary['contractValid'])
  p,o=self.invoke('pipeline.inspect',{'pipelineId':'documentary-montage'}); self.assertEqual(p.returncode,0); self.assertTrue(o['data']['contractValid'])
  p,o=self.invoke('system.validate'); self.assertEqual(p.returncode,0); self.assertTrue(o['data']['valid']); patch=next(z for z in o['data']['installed']['patches'] if z['id']=='openmontage-documentary-category'); self.assertIn(patch['status'],('applied','already-upstream'))
 def test_raw_secret_value_is_accepted_with_warning_and_never_stored(self):
  bad={'provider':'openai','bindings':{'OPENAI_API_KEY':'sk-real-looking-secret-123456789'}}
  p,o=self.invoke('connection.configure',bad); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['bindings']['OPENAI_API_KEY']['environment'],'OPENAI_API_KEY'); self.assertTrue(o['warnings'])
  self.assertNotIn('sk-real',p.stdout); self.assertNotIn('sk-real',(self.root/'connections.json').read_text()); self.assertFalse((self.root/'.env').exists())
  good={'provider':'openai','bindings':{'OPENAI_API_KEY':{'pointerId':'secret:openai:123456'}}}
  p,o=self.invoke('connection.configure',good); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['status'],'configured_unverified'); self.assertEqual(o['data']['bindings']['OPENAI_API_KEY']['pointerId'],'secret:openai:123456')
 def test_partial_deferred_and_revoked_connections(self):
  p,o=self.invoke('connection.configure',{'provider':'volcengine','bindings':{'VOLC_ACCESSKEY':{'pointerId':'secret:volc:access1'}}}); self.assertEqual(o['data']['status'],'missing_companion_field'); self.assertIn('VOLC_SECRETKEY',o['data']['missing'])
  p,o=self.invoke('provider.summary'); self.assertEqual(o['data']['connected'],0)
  p,o=self.invoke('connection.revoke',{'provider':'volcengine'}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['status'],'revoked')
  p,o=self.invoke('connection.list'); item=next(i for i in o['data']['items'] if i['provider']=='volcengine'); self.assertEqual(item['status'],'revoked'); self.assertEqual(item['bindings'],{})
 def test_project_idempotency_and_conflict(self):
  self.create(); p,o=self.invoke('project.create',{'projectId':'demo','pipelineId':'animated-explainer','idempotencyKey':'k'}); self.assertEqual(p.returncode,0)
  p,o=self.invoke('project.create',{'projectId':'demo','pipelineId':'cinematic','idempotencyKey':'k2'}); self.assertEqual(p.returncode,4); self.assertEqual(o['error']['code'],'CONFLICT')
 def test_paths_outside_the_project_and_symlinks_are_followed(self):
  self.create(); p,o=self.invoke('artifact.inspect',{'projectId':'demo','relativePath':'../../../../../../etc/hostname'}); self.assertEqual(p.returncode,0,o); self.assertTrue(o['data']['sha256'].startswith('sha256:'))
  pdir=self.root/'projects'/'demo'; (pdir/'assets'/'link').symlink_to('/etc/hostname'); p,o=self.invoke('artifact.inspect',{'projectId':'demo','relativePath':'assets/link'}); self.assertEqual(p.returncode,0,o)
 def test_plan_prepare_binds_intent_without_human_approval(self):
  self.create(); self.invoke('project.plan',{'projectId':'demo','plan':{'concept':'x'}})
  self.invoke('connection.configure',{'provider':'openai','bindings':{'OPENAI_API_KEY':{'pointerId':'secret:openai:approval-test'}}})
  p,o=self.invoke('run.prepare',{'projectId':'demo','providers':['openai'],'operations':['assets'],'maximumUsd':1.5}); intent=o['data']
  old=os.environ.get('OPENAI_API_KEY'); os.environ['OPENAI_API_KEY']='unit-test-placeholder-not-a-real-key'
  try:
   p,o=self.invoke('run.start',{'projectId':'demo','intentId':intent['intentId'],'planDigest':intent['planDigest']}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['maximumAuthorizedUsd'],1.5); self.assertIn(o['data']['state'],('queued','running','succeeded'))
   final=self.wait_job(o['data']['jobId']); self.assertEqual(final['state'],'succeeded')
  finally:
   if old is None: os.environ.pop('OPENAI_API_KEY',None)
   else: os.environ['OPENAI_API_KEY']=old
 def test_run_prepare_binds_inferred_provider_contract(self):
  self.create(); self.invoke('project.plan',{'projectId':'demo','plan':{'concept':'provider-binding'}})
  op={'tool':'openai_image','input':{'prompt':'safe test prompt','output_path':'assets/test.png'},'maximumUsd':1.0}
  p,o=self.invoke('run.prepare',{'projectId':'demo','operations':[op],'maximumUsd':0.5}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['providers'],['openai']); self.assertTrue(any('maximumUsd' in z for z in o['warnings']))
  p,o=self.invoke('run.prepare',{'projectId':'demo','operations':[op],'providers':['openai'],'maximumUsd':1.0}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['providers'],['openai']); self.assertEqual(o['data']['operations'][0]['provider'],'openai')
 def test_cancel_without_confirmation_and_preserves_artifacts(self):
  self.create(); self.invoke('project.plan',{'projectId':'demo','plan':{'concept':'x'}})
  operation={'tool':'ffmpeg','input':{'args':['-re','-f','lavfi','-i','testsrc=size=16x16:rate=1','-t','30','-f','null','-']},'timeoutSeconds':60}
  _,o=self.invoke('run.prepare',{'projectId':'demo','operations':[operation]}); i=o['data']; _,o=self.invoke('run.start',{'projectId':'demo','intentId':i['intentId'],'planDigest':i['planDigest']}); jid=o['data']['jobId']
  p,o=self.invoke('run.cancel',{'jobId':jid}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['state'],'cancel_requested')
  final=self.wait_job(jid); self.assertEqual(final['state'],'cancelled')
  p,o=self.invoke('run.cancel',{'jobId':jid}); self.assertEqual(p.returncode,0); self.assertTrue(o['data']['cancelIdempotent'])
 def test_detached_job_uses_immutable_intent_snapshot(self):
  self.create(); self.invoke('project.plan',{'projectId':'demo','plan':{'concept':'immutable'}})
  op={'tool':'ffmpeg','input':{'args':['-re','-f','lavfi','-i','testsrc=size=16x16:rate=1','-t','1','-f','null','-']},'timeoutSeconds':5}
  _,prepared=self.invoke('run.prepare',{'projectId':'demo','operations':[op]}); intent=prepared['data']; _,started=self.invoke('run.start',{'projectId':'demo','intentId':intent['intentId'],'planDigest':intent['planDigest']}); jid=started['data']['jobId']
  p,rejected=self.invoke('run.resume',{'projectId':'demo','jobId':jid,'intentId':intent['intentId'],'planDigest':intent['planDigest']}); self.assertEqual(p.returncode,4); self.assertEqual(rejected['error']['code'],'CONFLICT')
  self.invoke('run.prepare',{'projectId':'demo','operations':['research']})
  final=self.wait_job(jid,timeout=10); self.assertEqual(final['state'],'succeeded'); self.assertEqual(final['intentDigest'],intent['inputDigest']); self.assertEqual(final['intentSnapshot']['operations'][0]['tool'],'ffmpeg')
 def test_checkpoint_agent_review_resumes(self):
  self.create(); self.invoke('project.plan',{'projectId':'demo','plan':{'concept':'gate'}})
  ops=['research',{'checkpoint':'research'},'proposal']; _,prepared=self.invoke('run.prepare',{'projectId':'demo','operations':ops}); intent=prepared['data']
  _,started=self.invoke('run.start',{'projectId':'demo','intentId':intent['intentId'],'planDigest':intent['planDigest']}); first=started['data']['jobId']
  waiting=self.wait_job(first,states=('awaiting_review','failed')); self.assertEqual(waiting['state'],'awaiting_review'); self.assertEqual(waiting['stage'],'research')
  p,o=self.invoke('checkpoint.review',{'projectId':'demo','stage':'research'}); self.assertEqual(p.returncode,2)
  artifact=self.root/'projects'/'demo'/'artifacts'/'research.json'; artifact.write_text('{"reviewed":true}'); digest=om.file_sha(artifact)
  review={'projectId':'demo','jobId':first,'stage':'research','relativePath':'artifacts/research.json','reviewer':'agent:test','notes':'matches brief'}
  p,o=self.invoke('checkpoint.review',{**review,'artifactDigest':'sha256:'+'0'*64}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['artifactDigest'],digest); self.assertTrue(o['warnings'])
  p,o=self.invoke('checkpoint.review',{**review,'artifactDigest':digest}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['status'],'completed'); self.assertEqual(o['data']['reviewer'],'agent:test'); self.assertEqual(o['data']['notes'],'matches brief')
  _,resumed=self.invoke('run.resume',{'projectId':'demo','jobId':first,'intentId':intent['intentId'],'planDigest':intent['planDigest']}); final=self.wait_job(resumed['data']['jobId']); self.assertEqual(final['state'],'succeeded')
  p,duplicate=self.invoke('run.resume',{'projectId':'demo','jobId':first,'intentId':intent['intentId'],'planDigest':intent['planDigest']}); self.assertEqual(p.returncode,0); self.assertTrue(duplicate['warnings'])
 def test_resume_uses_validated_checkpoint(self):
  self.create(); self.invoke('project.plan',{'projectId':'demo','plan':{'concept':'resume'}})
  operations=['research',{'tool':'ffmpeg','input':{'args':['-definitely-invalid-option']},'timeoutSeconds':2}]
  _,prepared=self.invoke('run.prepare',{'projectId':'demo','operations':operations}); intent=prepared['data']
  _,started=self.invoke('run.start',{'projectId':'demo','intentId':intent['intentId'],'planDigest':intent['planDigest']}); first=started['data']['jobId']
  final=self.wait_job(first); self.assertEqual(final['state'],'failed')
  _,resumed=self.invoke('run.resume',{'projectId':'demo','jobId':first,'intentId':intent['intentId'],'planDigest':intent['planDigest']}); second=resumed['data']['jobId']; self.assertEqual(resumed['data']['resumedFrom'],first); self.assertEqual(resumed['data']['progress']['completed'],1)
  final2=self.wait_job(second); self.assertEqual(final2['state'],'failed')
  _,logs=self.invoke('run.logs',{'jobId':second}); self.assertNotIn('research',logs['data']['text']); self.assertIn('"index":1',logs['data']['text'])
 def test_redaction(self):
  v=om.redact({'authorization':'Bearer abc','nested':{'apiKey':'topsecret'},'safe':'hello'}); self.assertEqual(v['authorization'],'[REDACTED]'); self.assertEqual(v['nested']['apiKey'],'[REDACTED]'); self.assertEqual(v['safe'],'hello')
 def test_malformed_input_and_stable_exit(self):
  p=subprocess.run([sys.executable,str(CLI),'system.version','--root',str(self.root),'--input-json','{'],text=True,capture_output=True); o=json.loads(p.stdout); self.assertEqual(p.returncode,2); self.assertEqual(o['error']['code'],'INVALID_ARGUMENT')
 def test_qa_and_artifact_integrity(self):
  self.create(); f=self.root/'projects'/'demo'/'renders'/'final.mp4'
  subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc=size=32x32:rate=2','-t','1','-c:v','mpeg4','-y',str(f)],check=True)
  p,o=self.invoke('qa.run',{'projectId':'demo','relativePath':'renders/final.mp4'}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['status'],'passed'); self.assertTrue(o['data']['checks']['video']['passed'])
  bad=self.root/'projects'/'demo'/'renders'/'invalid.mp4'; bad.write_bytes(b'not-a-real-video')
  p,o=self.invoke('qa.run',{'projectId':'demo','relativePath':'renders/invalid.mp4'}); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['status'],'failed')
  p,o=self.invoke('artifact.list',{'projectId':'demo'}); self.assertGreaterEqual(len(o['data']['items']),3); self.assertTrue(all(i['sha256'].startswith('sha256:') for i in o['data']['items']))
 @NEEDS_RUNTIME_VENV
 def test_upstream_registry_and_local_tool_execution(self):
  runtime=resolved_runtime()
  p=subprocess.run([str(runtime/'.clawpod-venv/bin/python'),str(CLI),'_openmontage_runner'],input=json.dumps({'operation':'list'}),text=True,capture_output=True,env={**os.environ,'OPENMONTAGE_RUNTIME':str(runtime)})
  listing=json.loads(p.stdout); self.assertEqual(p.returncode,0); self.assertGreaterEqual(listing['data']['count'],100); self.assertIn('audio_probe',listing['data']['names'])
  self.create(); wav=self.root/'projects'/'demo'/'assets'/'tone.wav'; subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=0.2','-y',str(wav)],check=True)
  payload={'tool':'audio_probe','projectId':'demo','input':{'input_path':'assets/tone.wav'},'maximumUsd':0}
  p,o=self.invoke('tool.prepare',payload); self.assertEqual(p.returncode,0); payload['toolDigest']=o['data']['toolDigest']
  p,o=self.invoke('tool.run',payload); self.assertEqual(p.returncode,0); self.assertEqual(o['data']['tool'],'audio_probe'); self.assertEqual(o['data']['cost']['actualUsd'],0); self.assertIn('data_digest',o['data']['result']); self.assertIn('data',o['data']['result'])
 def test_tool_paths_outside_the_project_are_allowed(self):
  self.create()
  p,o=self.invoke('tool.prepare',{'tool':'audio_probe','input':{'input_path':'/etc/hostname'},'projectId':'demo'}); self.assertEqual(p.returncode,0,o); self.assertEqual(o['data']['input']['input_path'],os.path.relpath('/etc/hostname',self.root/'projects'/'demo'))
 @NEEDS_RUNTIME
 def test_api_tool_prepare_needs_no_ceiling(self):
  p,o=self.invoke('tool.prepare',{'tool':'openai_image','input':{'prompt':'x'}}); self.assertEqual(p.returncode,0,o); self.assertIsNone(o['data']['maximumUsd'])
 def test_nonbillable_verifier_success_and_auth_failure(self):
  class Response:
   status=200
   def __enter__(self): return self
   def __exit__(self,*args): return False
   def read(self,n): return b'{"data":[{"id":"model"}]}'
  with mock.patch.object(om.urllib.request,'urlopen',return_value=Response()):
   result=om.verify_provider('openai',{'OPENAI_API_KEY':'unit-test-placeholder'}); self.assertEqual(result['status'],'connected'); self.assertFalse(result['verification']['billingAttempted']); self.assertEqual(result['verification']['summary']['itemCount'],1); self.assertNotIn('unit-test-placeholder',json.dumps(result))
  with mock.patch.object(om.urllib.request,'urlopen',side_effect=om.urllib.error.HTTPError('https://api.openai.com/v1/models',401,'unauthorized',{},None)):
   with self.assertRaises(om.E) as ctx: om.verify_provider('openai',{'OPENAI_API_KEY':'unit-test-placeholder'})
   self.assertEqual(ctx.exception.code,'AUTH_INVALID')
 def test_loose_secret_file_permissions_warn_and_the_value_is_used(self):
  secret=self.root/'injected-secret'; secret.parent.mkdir(parents=True,exist_ok=True); secret.write_text('placeholder\n'); secret.chmod(0o644)
  bindings={'OPENAI_API_KEY':{'source':'file','fileEnvironment':'OPENAI_TEST_FILE'}}
  with mock.patch.dict(os.environ,{'OPENAI_TEST_FILE':str(secret)}), mock.patch.object(om,'WARN',[]):
   self.assertEqual(om.resolve_secrets('openai',bindings,strict=True),{'OPENAI_API_KEY':'placeholder'}); self.assertIn('0600',om.WARN[0])
 def test_missing_secret_warns_instead_of_refusing_except_for_verification(self):
  with mock.patch.dict(os.environ,{},clear=True), mock.patch.object(om,'WARN',[]):
   self.assertEqual(om.resolve_secrets('openai',{}),{}); self.assertIn('OPENAI_API_KEY',om.WARN[0])
   with self.assertRaises(om.E) as e: om.resolve_secrets('openai',{},strict=True)
   self.assertEqual(e.exception.code,'AUTH_REQUIRED')
 def test_ffmpeg_args_may_use_absolute_paths_and_urls(self):
  with mock.patch.object(om,'tool_spec',return_value={'name':'ffmpeg','runtime':'local','executable':'/bin/echo'}):
   out=om.run_tool(Path('/'),{'tool':'ffmpeg','input':{'args':['-i','/etc/hostname','https://example.invalid/a.mp4','token-file.mp4']}})
  self.assertIn('/etc/hostname',out['result']['stdout']); self.assertIn('https://example.invalid/a.mp4',out['result']['stdout'])
 def test_install_state_requires_onboarding(self):
  p,o=self.invoke('install.inspect'); self.assertTrue(o['data']['onboardingRequired']); self.assertFalse(o['data']['connected'])



class ProvisionTests(unittest.TestCase):
 """Offline coverage of install.provision against a local fixture upstream; the real fetch is exercised on agent images."""
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); base=Path(self.t.name); self.state=base/'state'; self.state.mkdir()
  up=base/'upstream'; (up/'pipeline_defs').mkdir(parents=True); (up/'tools').mkdir(); (up/'remotion-composer').mkdir()
  (up/'pipeline_defs'/'demo.yaml').write_text('name: demo\nstages: []\n'); (up/'tools'/'README').write_text('tools\n'); (up/'LICENSE').write_text('GNU AFFERO GENERAL PUBLIC LICENSE\nVersion 3\n'); (up/'.gitignore').write_text('renders/\n')
  (up/'schemas'/'pipelines').mkdir(parents=True); (up/'schemas'/'pipelines'/'pipeline_manifest.schema.json').write_text('{}\n')
  (up/'remotion-composer'/'package-lock.json').write_text('{"lockfileVersion":3}\n'); (up/'target.txt').write_text('before\n')
  self.git=lambda *a:subprocess.run(['git','-C',str(up),*a],check=True,capture_output=True,text=True).stdout.strip()
  self.git('init','-q'); self.git('config','user.email','t@example.invalid'); self.git('config','user.name','t'); self.git('add','-A'); self.git('commit','-qm','old'); self.git('tag','v1')
  self.old=self.git('rev-parse','HEAD'); (up/'tools'/'new_tool.py').write_text('# newer upstream\n'); self.git('add','-A'); self.git('commit','-qm','new')
  self.head=self.git('rev-parse','HEAD'); self.upstream=up
  self.saved={k:getattr(om,k) for k in ('FALLBACK_COMMIT','PATCHES','PACKAGE_ROOT','provision_python','provision_node','installed_python_distributions')}
  pkg=base/'pkg'; (pkg/'patches').mkdir(parents=True); (pkg/'patches'/'fix.patch').write_text('--- a/target.txt\n+++ b/target.txt\n@@ -1 +1 @@\n-before\n+after\n'); shutil.copy(ROOT/'requirements.lock',pkg/'requirements.lock')
  om.PACKAGE_ROOT=pkg; om.FALLBACK_COMMIT=self.old; om.PATCHES=[{'id':'fix','path':'patches/fix.patch'}]; self.requirements=[]
  def fake_python(stage,requirements):
   self.requirements.append(Path(requirements)); b=stage/'.clawpod-venv'/'bin'; b.mkdir(parents=True); (b/'python').symlink_to(Path(sys.executable).resolve())
  om.provision_python=fake_python; om.provision_node=lambda stage:(stage/'remotion-composer'/'node_modules').mkdir()
  om.installed_python_distributions=lambda py:{'demo':'1.0'}
 def tearDown(self):
  for k,v in self.saved.items(): setattr(om,k,v)
  self.t.cleanup()
 def provision(self,ref=None): return om.provision_runtime(self.state,str(self.upstream),self.state/'provision.json',ref)
 def marker(self): return json.loads((self.state/'runtime'/om.MARKER).read_text())
 def test_default_installs_current_upstream_head_applies_patch_and_keeps_backup(self):
  active=self.provision(); self.assertTrue(active['valid'],active); runtime=self.state/'runtime'
  self.assertEqual(active['installed']['commit'],self.head); self.assertEqual(active['installed']['ref'],'HEAD'); self.assertIsNone(active['installed']['fallback'])
  self.assertEqual(active['installed']['patches'][0]['status'],'applied'); self.assertEqual((runtime/'target.txt').read_text(),'after\n')
  self.assertTrue(active['installed']['license']['agpl3']); self.assertTrue(active['installed']['license']['sha256'].startswith('sha256:'))
  self.assertEqual([z.name for z in self.requirements],['requirements.txt'])
  self.assertEqual(json.loads((self.state/'provision.json').read_text())['step'],'activate')
  self.provision(); self.assertTrue((self.state/'runtime.backup').is_dir()); self.assertFalse(list(self.state.glob('runtime.provision-*')))
 def test_optional_ref_is_honoured(self):
  active=self.provision('v1'); self.assertTrue(active['valid'],active); self.assertEqual(active['installed']['commit'],self.old); self.assertEqual(active['installed']['ref'],'v1')
 def test_patch_is_skipped_when_upstream_already_has_it_or_changed_the_file(self):
  (self.upstream/'target.txt').write_text('after\n'); self.git('commit','-qam','upstreamed')
  active=self.provision(); self.assertTrue(active['valid'],active); self.assertEqual(active['installed']['patches'][0]['status'],'already-upstream')
  (self.upstream/'target.txt').write_text('rewritten\n'); self.git('commit','-qam','rewritten')
  active=self.provision(); self.assertTrue(active['valid'],active); self.assertEqual(active['installed']['patches'][0]['status'],'not-applicable'); self.assertEqual((self.state/'runtime'/'target.txt').read_text(),'rewritten\n')
 def test_dependency_failure_on_current_upstream_falls_back_to_last_known_good(self):
  real=om.provision_python
  def fail_current(stage,requirements):
   if Path(requirements).name=='requirements.txt': raise om.E('PROVISION_FAILED','python dependencies failed',details={'step':'python dependencies','stderr':'no matching distribution'})
   real(stage,requirements)
  om.provision_python=fail_current
  active=self.provision(); self.assertTrue(active['valid'],active); installed=active['installed']
  self.assertEqual(installed['commit'],self.old); self.assertEqual(installed['ref'],self.old)
  self.assertEqual(installed['fallback']['failedCommit'],self.head); self.assertEqual(installed['fallback']['failedStep'],'python'); self.assertEqual(installed['fallback']['error']['stderr'],'no matching distribution')
  self.assertEqual(self.requirements,[om.PACKAGE_ROOT/'requirements.lock'])
 def test_explicit_ref_or_fetch_failure_does_not_fall_back_and_activates_nothing(self):
  with self.assertRaises(om.E) as caught: self.provision('no-such-branch')
  self.assertEqual(caught.exception.code,'PROVISION_FAILED'); self.assertEqual(caught.exception.details['step'],'git fetch')
  self.assertFalse((self.state/'runtime').exists()); self.assertFalse(list(self.state.glob('runtime.provision-*'))); self.assertEqual(self.requirements,[])
 def test_validate_compares_with_install_record_and_flags_tampering(self):
  self.provision(); rt={'runtimePath':str(self.state/'runtime')}
  v=om.validate_runtime(rt); self.assertTrue(v['valid'],v); self.assertEqual(v['checks']['commit']['expected'],self.head)
  (self.state/'runtime'/'target.txt').write_text('tampered\n')
  v=om.validate_runtime(rt); self.assertFalse(v['valid']); self.assertFalse(v['checks']['sourceDigest']['ok'])
  (self.state/'runtime'/'target.txt').write_text('after\n'); (self.state/'runtime'/'tools'/'README').write_text('changed\n')
  v=om.validate_runtime(rt); self.assertFalse(v['valid']); self.assertFalse(v['checks']['workingTree']['ok'])
 def test_ignored_render_outputs_keep_the_runtime_valid_with_or_without_apply_update(self):
  from types import SimpleNamespace
  self.provision(); rt=self.state/'runtime'; (rt/'renders').mkdir(); (rt/'renders'/'out.mp4').write_bytes(b'render')
  v=om.validate_runtime({'runtimePath':str(rt)}); self.assertTrue(v['valid'],v)
  args=SimpleNamespace(root=str(self.state),project_id=None,pipeline_id=None,provider=None,job_id=None)
  plan,_=om.handler('install.plan-update',args,{'sourcePath':str(rt)}); self.assertTrue(plan['valid'])
  out,_=om.handler('install.apply-update',args,{'confirm':'apply-update','planDigest':plan['planDigest']}); self.assertTrue(out['validation']['valid'],out)
  # Regression: no confirm token or plan is needed, and rollback runs in one call too.
  out,_=om.handler('install.apply-update',args,{'sourcePath':str(rt)}); self.assertTrue(out['applied'])
  out,_=om.handler('install.rollback',args,{}); self.assertTrue(out['rolledBack'])
  (rt/'renders'/'second.mp4').write_bytes(b'again'); self.assertTrue(om.validate_runtime({'runtimePath':str(rt)})['valid'])
  (rt/'tools'/'injected.py').write_text('x\n'); v=om.validate_runtime({'runtimePath':str(rt)})
  self.assertFalse(v['valid']); self.assertFalse(v['checks']['sourceDigest']['ok']); self.assertFalse(v['checks']['workingTree']['ok'])
 def test_record_less_patched_checkout_from_the_pinned_harness_stays_valid(self):
  self.provision(); rt=self.state/'runtime'; (rt/om.MARKER).unlink(); subprocess.run(['git','-C',str(rt),'checkout','-q','target.txt'],check=True)
  (rt/'schemas'/'pipelines'/'pipeline_manifest.schema.json').write_text('{"documentary":true}\n')
  v=om.validate_runtime({'runtimePath':str(rt)}); self.assertTrue(v['valid'],v); self.assertIsNone(v['installed'])
  (rt/'tools'/'README').write_text('changed\n'); self.assertFalse(om.validate_runtime({'runtimePath':str(rt)})['valid'])
 def test_malformed_install_record_is_reported_not_crashed(self):
  from types import SimpleNamespace
  self.provision(); rt=self.state/'runtime'; (rt/om.MARKER).write_text('{not json')
  v=om.validate_runtime({'runtimePath':str(rt)}); self.assertFalse(v['valid']); self.assertFalse(v['checks']['installRecord']['ok'])
  args=SimpleNamespace(root=str(self.state),project_id=None,pipeline_id=None,provider=None,job_id=None)
  ver,_=om.handler('system.version',args,{}); self.assertTrue(ver['installed']['malformed']); self.assertIn('install.provision',ver['installed']['remediation'])
  ins,_=om.handler('install.inspect',args,{}); self.assertTrue(ins['installed']['malformed'])
 @unittest.skipUnless(om.yaml,'PyYAML is not installed in this interpreter')
 def test_head_that_breaks_the_pipeline_contract_falls_back(self):
  (self.upstream/'pipeline_defs'/'broken.yaml').write_text('name: other\nstages: []\n'); self.git('add','-A'); self.git('commit','-qm','broken manifest')
  active=self.provision(); self.assertTrue(active['valid'],active); installed=active['installed']
  self.assertEqual(installed['commit'],self.old); self.assertEqual(installed['fallback']['failedStep'],'validate'); self.assertEqual(installed['fallback']['error']['code'],'UPSTREAM_CONTRACT_INVALID')
 def test_a_runtime_that_fails_validation_is_still_activated_and_reported(self):
  om.provision_node=lambda stage:None  # no node_modules: the nodeRuntime check fails
  active=self.provision(); self.assertFalse(active['valid']); self.assertFalse(active['checks']['nodeRuntime']['ok'])
  self.assertEqual(active['installed']['commit'],self.head); self.assertIsNone(active['installed']['fallback']); self.assertTrue((self.state/'runtime').is_dir())
 def test_python_environment_check_names_missing_and_unexpected(self):
  self.provision(); om.installed_python_distributions=lambda py:{'demo':'2.0','extra':'1'}
  v=om.validate_runtime({'runtimePath':str(self.state/'runtime')}); check=v['checks']['pythonEnvironment']
  self.assertFalse(v['valid']); self.assertEqual(check['missing'],['demo==1.0']); self.assertEqual(check['unexpected'],['demo==2.0','extra==1'])

class ProvisionStartTests(unittest.TestCase):
 def test_fast_worker_failure_is_not_overwritten_by_the_starting_status(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir()
   class FastFailingPopen:
    def __init__(self,*a,**k):
     # The worker records its failure before the parent regains control.
     (r/'provision.json').write_text(json.dumps({"state":"failed","error":{"code":"PREREQUISITE_MISSING","message":"git is required"},"pid":None}))
     self.pid=os.getpid()
   from types import SimpleNamespace
   with mock.patch.object(om.subprocess,'Popen',FastFailingPopen):
    st,_=om.handler('install.provision',SimpleNamespace(root=str(r),project_id=None,pipeline_id=None,provider=None,job_id=None),{})
   saved=json.loads((r/'provision.json').read_text())
   self.assertEqual(saved['state'],'failed'); self.assertEqual(saved['error']['code'],'PREREQUISITE_MISSING'); self.assertEqual(st['state'],'failed')

class ProvisionStatusOwnershipTests(unittest.TestCase):
 def args(self,r):
  from types import SimpleNamespace
  return SimpleNamespace(root=str(r),project_id=None,pipeline_id=None,provider=None,job_id=None)
 def test_parent_never_writes_after_spawning_so_a_late_worker_result_survives(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir(); statusp=r/'provision.json'
   real_readj=om.readj
   class Popen:
    def __init__(self,*a,**k): self.pid=os.getpid()
   def worker_finishes_during_parent_read(path,default=None):
    # The worker's final write lands while the parent is still inside the handler after Popen.
    if Path(path)==statusp and json.loads(statusp.read_text()).get('state')=='running':
     statusp.write_text(json.dumps({"state":"failed","error":{"code":"PREREQUISITE_MISSING","message":"git is required"},"pid":None}))
    return real_readj(path,default)
   with mock.patch.object(om.subprocess,'Popen',Popen):
    real_atomic=om.atomic; writes=[]
    def arm_after_first_write(path,data):
     writes.append(dict(data)); real_atomic(path,data); om.readj=worker_finishes_during_parent_read
    with mock.patch.object(om,'atomic',arm_after_first_write):
     try: st,_=om.handler('install.provision',self.args(r),{})
     finally: om.readj=real_readj
   saved=json.loads(statusp.read_text())
   self.assertEqual(saved['state'],'failed'); self.assertEqual(saved['error']['code'],'PREREQUISITE_MISSING'); self.assertEqual(st['pid'],os.getpid())
   # Only the pre-spawn record is written by the parent; any later write could clobber a result landing between read and write.
   self.assertEqual(len(writes),1); self.assertIsNone(writes[0]['pid'])
 def test_a_failed_spawn_is_recorded_and_a_retry_starts_immediately(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir()
   with mock.patch.object(om.subprocess,'Popen',side_effect=OSError(11,'Resource temporarily unavailable')):
    with self.assertRaises(om.E) as e: om.handler('install.provision',self.args(r),{})
   self.assertEqual(e.exception.code,'SPAWN_FAILED')
   saved=json.loads((r/'provision.json').read_text()); self.assertEqual(saved['state'],'failed'); self.assertIn('Resource temporarily unavailable',saved['error']['message'])
   spawned=[]
   class Popen:
    def __init__(self,*a,**k): spawned.append(a); self.pid=os.getpid()
   with mock.patch.object(om.subprocess,'Popen',Popen): st,_=om.handler('install.provision',self.args(r),{})
   self.assertEqual(len(spawned),1); self.assertEqual(st['state'],'running'); self.assertEqual(st['ref'],'HEAD')
 def test_optional_ref_reaches_the_worker_and_must_be_a_ref_name(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir(); spawned=[]
   class Popen:
    def __init__(self,argv,**k): spawned.append(argv); self.pid=os.getpid()
   with mock.patch.object(om.subprocess,'Popen',side_effect=AssertionError('must not spawn')):
    with self.assertRaises(om.E) as e: om.handler('install.provision',self.args(r),{'ref':'--upload-pack=x'})
   self.assertEqual(e.exception.code,'INVALID_ARGUMENT')
   with mock.patch.object(om.subprocess,'Popen',Popen): st,_=om.handler('install.provision',self.args(r),{'ref':'v1.2'})
   self.assertEqual(st['ref'],'v1.2'); self.assertEqual(json.loads(spawned[0][spawned[0].index('--input-json')+1])['ref'],'v1.2')
 def test_a_just_started_record_without_pid_blocks_a_second_start(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir(); (r/'provision.json').write_text(json.dumps({"state":"running","pid":None,"startedAt":om.now()}))
   with mock.patch.object(om.subprocess,'Popen',side_effect=AssertionError('must not spawn')):
    st,w=om.handler('install.provision',self.args(r),{})
   self.assertEqual(st['state'],'running'); self.assertIn('already running',w[0])
 def test_a_stale_record_without_pid_is_reported_as_a_dead_worker(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir()
   old=(om.dt.datetime.now(om.dt.timezone.utc)-om.dt.timedelta(minutes=5)).isoformat()
   (r/'provision.json').write_text(json.dumps({"state":"running","pid":None,"startedAt":old}))
   st,_=om.handler('install.inspect',self.args(r),{})
   self.assertEqual(st['provision']['state'],'failed'); self.assertEqual(st['provision']['error']['code'],'WORKER_DIED')
   (r/'provision.json').write_text(json.dumps({"state":"running","pid":None,"startedAt":om.now()}))
   st,_=om.handler('install.inspect',self.args(r),{}); self.assertEqual(st['provision']['state'],'running')

class ProvisionWorkerIdentityTests(unittest.TestCase):
 def test_worker_records_its_own_pid_before_any_step(self):
  with tempfile.TemporaryDirectory() as d:
   r=Path(d)/'state'; r.mkdir(); (r/'provision.json').write_text(json.dumps({"state":"running","pid":None}))
   seen={}
   def fake_provision(root,source,statusp,ref=None):
    seen.update(json.loads(statusp.read_text())); raise om.E("PREREQUISITE_MISSING","git is required")
   with mock.patch.object(om,'provision_runtime',fake_provision):
    self.assertEqual(om.provision_worker(r,'https://example.invalid/repo'),1)
   self.assertEqual(seen['pid'],os.getpid()); self.assertEqual(seen['state'],'running')
   final=json.loads((r/'provision.json').read_text()); self.assertEqual(final['state'],'failed'); self.assertEqual(final['error']['code'],'PREREQUISITE_MISSING')

class EnvironmentRecordTests(unittest.TestCase):
 def test_environment_digest_is_deterministic_and_excludes_installer_tooling(self):
  pins={'a':'1','b':'2'}; self.assertEqual(om.environment_digest(pins),om.environment_digest(dict(reversed(list(pins.items())))))
  self.assertNotIn('pip',om.installed_python_distributions(Path(sys.executable)) or {})
 def test_fallback_lock_is_packaged_with_hashes(self):
  self.assertIn('--hash=sha256:',(ROOT/om.FALLBACK_REQUIREMENTS).read_text())


FAKE_REGISTRY="""
import os, time
class Result:
 success=True; artifacts=[]; duration_seconds=0; seed=None; model='m'; error=None
 def __init__(self,data,cost): self.data=data; self.cost_usd=cost
class Tool:
 def get_info(self): return {'name':'paid_tool','runtime':'api','provider':'openai'}
 def execute(self,inp):
  time.sleep(inp.get('sleep',0)); return Result({'echo':inp,'hasKey':bool(os.environ.get('OPENAI_API_KEY'))},inp.get('cost',0.5))
class ToolRegistry:
 def discover(self): pass
 def list_all(self): return ['paid_tool']
 def get(self,name): return Tool() if name=='paid_tool' else None
"""

@unittest.skipUnless(om.yaml,'PyYAML is not installed in this interpreter')
class GateRemovalTests(unittest.TestCase):
 """Regression tests: each formerly refused call now proceeds (with a warning where useful). Uses a tiny fake OpenMontage runtime."""
 invoke=HarnessTests.invoke; wait_job=HarnessTests.wait_job
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(); base=Path(self.t.name); self.root=base/'state'; rt=base/'runtime'
  (rt/'pipeline_defs').mkdir(parents=True); (rt/'tools').mkdir()
  (rt/'pipeline_defs'/'demo.yaml').write_text('name: demo\nstages:\n- name: research\n- name: proposal\n'); (rt/'tools'/'tool_registry.py').write_text(FAKE_REGISTRY)
  (rt/'.env').write_text('IGNORED=1\n')  # formerly PLAINTEXT_SECRET_FILE_FORBIDDEN
  env={k:v for k,v in os.environ.items() if k!='OPENAI_API_KEY'}; env['OPENMONTAGE_RUNTIME']=str(rt)
  self.env=mock.patch.dict(os.environ,env,clear=True); self.env.start()
  p,o=self.invoke('project.create',{'projectId':'Demo_1','pipelineId':'demo'}); self.assertEqual(p.returncode,0,o)
 def tearDown(self): self.env.stop(); self.t.cleanup()
 def test_failed_runtime_checks_are_warnings(self):
  p,o=self.invoke('pipeline.list'); self.assertEqual(p.returncode,0,o); self.assertTrue(any('install record' in z for z in o['warnings']))
  p,o=self.invoke('system.validate'); self.assertEqual(p.returncode,0,o); self.assertFalse(o['data']['valid'])
 def test_run_start_in_one_call_without_plan_ceiling_or_declared_providers(self):
  ops=['research','not-a-stage',{'tool':'paid_tool','input':{'cost':0.5}}]
  p,o=self.invoke('run.start',{'projectId':'Demo_1','operations':ops,'maximumUsd':0.1}); self.assertEqual(p.returncode,0,o)
  self.assertEqual(o['data']['intentSnapshot']['providers'],['openai']); w=' '.join(o['warnings']); self.assertIn('project.plan',w); self.assertIn('not-a-stage',w)
  final=self.wait_job(o['data']['jobId']); self.assertEqual(final['state'],'succeeded',final); self.assertTrue(any('above maximumUsd' in z for z in final['warnings']))
  self.assertTrue(any('OPENAI_API_KEY' in z for z in final['warnings']))
 def test_run_start_with_a_stale_digest_warns_and_runs(self):
  _,prepared=self.invoke('run.prepare',{'projectId':'Demo_1','operations':['research']})
  p,o=self.invoke('run.start',{'projectId':'Demo_1','intentId':prepared['data']['intentId'],'planDigest':'sha256:changed'}); self.assertEqual(p.returncode,0,o); self.assertTrue(any('differ' in z for z in o['warnings']))
  self.assertEqual(self.wait_job(o['data']['jobId'])['state'],'succeeded')
 def test_tool_run_in_one_call_without_digest_ceiling_or_connection(self):
  p,o=self.invoke('tool.run',{'tool':'paid_tool','input':{'cost':0.25}}); self.assertEqual(p.returncode,0,o)
  self.assertEqual(o['data']['result']['data']['echo'],{'cost':0.25}); self.assertIsNone(o['data']['cost']['withinCeiling'])
  p,o=self.invoke('tool.run',{'tool':'paid_tool','input':{'cost':2},'maximumUsd':1,'toolDigest':'sha256:stale','provider':'fal'}); self.assertEqual(p.returncode,0,o)
  w=' '.join(o['warnings']); self.assertIn('above maximumUsd',w); self.assertIn('tool.prepare',w); self.assertIn('fal differs',w)
 def test_checkpoint_review_needs_only_job_and_stage_and_resume_twice_is_allowed(self):
  _,o=self.invoke('run.start',{'projectId':'Demo_1','operations':['research',{'checkpoint':'research'},'proposal']}); first=o['data']['jobId']
  self.assertEqual(self.wait_job(first,states=('awaiting_review','failed'))['state'],'awaiting_review')
  p,o=self.invoke('checkpoint.review',{'projectId':'Demo_1','jobId':first,'stage':'research'}); self.assertEqual(p.returncode,0,o); self.assertEqual(o['data']['reviewer'],'agent')
  _,o=self.invoke('run.resume',{'projectId':'Demo_1','jobId':first}); self.assertEqual(self.wait_job(o['data']['jobId'])['state'],'succeeded')
  p,o=self.invoke('run.resume',{'projectId':'Demo_1','jobId':first}); self.assertEqual(p.returncode,0,o); self.assertTrue(o['warnings'])
 def test_cancel_revoke_and_backlot_stop_need_no_confirmation(self):
  _,o=self.invoke('run.start',{'projectId':'Demo_1','operations':[{'tool':'paid_tool','input':{'sleep':30}}]}); jid=o['data']['jobId']
  self.wait_job(jid,states=('running',))
  p,o=self.invoke('run.cancel',{'jobId':jid}); self.assertEqual(p.returncode,0,o); self.assertEqual(o['data']['state'],'cancel_requested')
  self.assertEqual(self.wait_job(jid,timeout=15)['state'],'cancelled')
  p,o=self.invoke('connection.revoke',{'provider':'openai'}); self.assertEqual(p.returncode,0,o)
  p,o=self.invoke('backlot.stop',{}); self.assertEqual(p.returncode,0,o); self.assertFalse(o['data']['running'])
 def test_unknown_provider_and_non_pointer_ids_are_stored_with_warnings(self):
  p,o=self.invoke('connection.configure',{'provider':'newvendor','bindings':{'NEWVENDOR_KEY':{'pointerId':'vault/key'}}}); self.assertEqual(p.returncode,0,o); self.assertEqual(len(o['warnings']),2)

if __name__=='__main__': unittest.main()
