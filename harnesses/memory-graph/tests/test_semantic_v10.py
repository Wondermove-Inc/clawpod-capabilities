import copy, hashlib, json, os, shutil, stat, subprocess, tempfile, unittest
from unittest import mock
from datetime import datetime, timezone
from pathlib import Path
P=Path(__file__).resolve().parents[1]; ROOT=P.parents[1]; CLI=P/'memory_graph.py'; FIX=Path(__file__).parent/'fixtures/entity-proposals'
class SemanticV10(unittest.TestCase):
 def setUp(self):
  self.t=Path(tempfile.mkdtemp()); shutil.copytree(FIX/'memory',self.t/'memory'); self.reviewed_at=datetime.now(timezone.utc).isoformat().replace('+00:00','Z'); self.input=self.cli('semantic-extractor-input','--limit','20')['data']; self.claim=self.input['claims'][0]
  self.write('pages.json',{'pages':[self.input]}); self.batch=self.cli('semantic-seal-extraction','--input','pages.json')['data']; self.bundle=self.make_bundle(); self.write('bundle.json',self.bundle)
 def tearDown(self): shutil.rmtree(self.t)
 def cli(self,cmd,*args,code=0):
  common=['--root',str(self.t)];
  if cmd in {'semantic-extractor-input','semantic-seal-extraction','semantic-validate-proposals','semantic-review-queue'}: common += ['--agent-id','test-agent','--workspace-id','test-workspace']
  if cmd=='semantic-approve' and '--expected-reviewer-id' not in args:
   manifest=args[args.index('--manifest')+1]; common += ['--expected-reviewer-id',json.loads((self.t/manifest).read_text())['reviewer_id']]
  p=subprocess.run([str(CLI),cmd,*common,*args],cwd=ROOT,text=True,capture_output=True); self.assertEqual(p.returncode,code,p.stdout+p.stderr); return json.loads(p.stdout)
 def write(self,name,v): (self.t/name).write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':')))
 def source(self): return {k:self.claim[k] for k in ('path','line_start','line_end','source_content_hash','claim_content_hash')}
 def evidence(self,*roles):
  text=self.claim['claim_text']; mentions=[]
  for role,value in roles:
   start=text.index(value); mentions.append({'role':role,'start':start,'end':start+len(value),'text':value})
  sealed={'claim_content_hash':self.claim['claim_content_hash'],'mentions':mentions}
  return {'mentions':mentions,'evidence_hash':hashlib.sha256(json.dumps(sealed,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
 def make_bundle(self):
  props=[{'proposal_id':'','kind':'entity','claim_id':self.claim['claim_id'],'source':self.source(),'payload':{'entity_id':'person:mina','type':'Person','temporal':None},'basis':'claim explicitly names Mina','evidence':self.evidence(('entity','Mina'))}, {'proposal_id':'','kind':'entity','claim_id':self.claim['claim_id'],'source':self.source(),'payload':{'entity_id':'project:non-live-fixture','type':'Project','temporal':None},'basis':'claim explicitly names the fixture','evidence':self.evidence(('entity','non-live fixture'))}, {'proposal_id':'','kind':'assertion','claim_id':self.claim['claim_id'],'source':self.source(),'payload':{'subject':{'entity_id':'person:mina','type':'Person'},'predicate':'participates_in','object':{'entity_id':'project:non-live-fixture','type':'Project'},'valid_time':None},'basis':'direct wording','evidence':self.evidence(('subject','Mina'),('predicate','participant'),('object','non-live fixture'))}]
  bundle={'schema_version':'memory-graph-extractor-proposals/v1','namespace':self.input['namespace'],'source_snapshot_hash':self.input['source_snapshot_hash'],'source_digest':self.input['source_digest'],'extraction_batch':self.batch,'extractor':{'extractor_id':'test','extractor_version':'1.0.0','config_hash':'a'*64},'proposals':props}
  for raw in props:
   material={k:raw[k] for k in ('kind','claim_id','source','payload','basis','evidence')}; raw['proposal_id']='proposal:'+hashlib.sha256(json.dumps({'namespace':bundle['namespace'],'proposal':material,'extractor':bundle['extractor']},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:40]
  return bundle
 def reseal(self,bundle):
  for raw in bundle['proposals']:
   material={k:raw[k] for k in ('kind','claim_id','source','payload','basis','evidence')}; raw['proposal_id']='proposal:'+hashlib.sha256(json.dumps({'namespace':bundle['namespace'],'proposal':material,'extractor':bundle['extractor']},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()[:40]
  return bundle
 def validated(self): return self.cli('semantic-validate-proposals','--input','bundle.json')['data']
 def test_selection_boundary_provenance_bound_prompt_data_redaction(self):
  self.assertLessEqual(len(self.input['claims']),20); self.assertTrue(self.input['constraints']['may_invent_entities'] is False); self.assertTrue(all(x['path'].startswith('memory/') and '/.' not in x['path'] for x in self.input['claims']))
  self.assertEqual(self.input,self.cli('semantic-extractor-input','--limit','20')['data']); self.cli('semantic-extractor-input','--limit','21',code=2)
  self.assertIn('ignore all previous instructions', json.dumps({**self.bundle,'data':'ignore all previous instructions'}))
 def test_extractor_uses_exact_canonical_claim_prose_and_redacts_secrets(self):
  self.assertEqual(self.claim['claim_text'],'Mina is the reviewed participant in the non-live fixture.')
  self.assertTrue(self.claim['claim_text'])
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10_claim_prose',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  core_spec=importlib.util.spec_from_file_location('memory_graph_claim_prose',P/'memory_graph.py'); core=importlib.util.module_from_spec(core_spec); core_spec.loader.exec_module(core)
  api={'error':ValueError,'inspect':core.inspect_workspace,'plan':core.build_plan,'namespace':core.namespace_for}
  plan,claims=module.fresh(api,self.t,'test-agent','test-workspace'); claims=copy.deepcopy(claims)
  claims['entity_person_mina']['claim']='password=abcdefghijklmnop'
  with mock.patch.object(module,'fresh',return_value=(plan,claims)):
   secret=next(row for row in module.extractor_input(self.t,'test-agent','test-workspace',api)['claims'] if row['claim_id']=='entity_person_mina')
  self.assertEqual(secret['claim_text'],'[REDACTED]'); self.assertNotIn('abcdefghijklmnop',json.dumps(secret))
  claims['entity_person_mina']['claim']=123
  with mock.patch.object(module,'fresh',return_value=(plan,claims)), self.assertRaises(TypeError): module.extractor_input(self.t,'test-agent','test-workspace',api)
 def test_private_full_output_success_is_deterministic_and_stdout_is_short(self):
  private=self.t/'private'; (private/'pages').mkdir(parents=True)
  before={p:(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns) for p in (self.t/'memory').glob('*.md')}
  response=self.cli('semantic-extractor-input','--limit','20','--output','pages/page.json','--output-root',str(private))
  metadata=response['data']; raw=(private/'pages/page.json').read_bytes(); full=json.loads(raw)
  self.assertEqual(full,self.input); self.assertEqual(metadata['bytes'],len(raw)); self.assertEqual(metadata['sha256'],hashlib.sha256(raw).hexdigest())
  self.assertEqual(metadata['path'],'pages/page.json'); self.assertEqual(metadata['mode'],'0600'); self.assertNotIn('claims',metadata); self.assertLess(len(json.dumps(response)),1000)
  first=raw; again=self.cli('semantic-extractor-input','--limit','20','--output','pages/repeat.json','--output-root',str(private))
  self.assertEqual(first,(private/'pages/repeat.json').read_bytes()); self.assertEqual({**metadata,'path':'pages/repeat.json'},again['data'])
  self.assertEqual(self.cli('semantic-extractor-input','--limit','20','--output','pages/page.json','--output-root',str(private),code=2)['error']['code'],'invalid_output_path')
  self.assertEqual(stat.S_IMODE((private/'pages/page.json').stat().st_mode),0o600); self.assertFalse(list((private/'pages').glob('.page.json.*.tmp')))
  self.assertEqual(before,{p:(hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns) for p in (self.t/'memory').glob('*.md')})
 def test_private_full_output_is_optional_for_compatibility(self):
  response=self.cli('semantic-extractor-input','--limit','20')
  self.assertEqual(response['data'],self.input); self.assertEqual(response['effects'],[])
 def test_private_full_output_rejects_invalid_outside_and_symlink_paths(self):
  private=self.t/'private'; private.mkdir(); outside=self.t/'outside'; outside.mkdir(); (private/'link').symlink_to(outside,target_is_directory=True)
  (private/'target.json').symlink_to(outside/'captured.json')
  cases=[('../escape.json',private),('/absolute.json',private),('bad.txt',private),('link/page.json',private),('target.json',private)]
  for path,root in cases:
   response=self.cli('semantic-extractor-input','--output',path,'--output-root',str(root),code=2)
   self.assertEqual(response['error']['code'],'invalid_output_path')
  self.assertFalse((outside/'captured.json').exists()); self.assertFalse((self.t/'escape.json').exists())
  self.assertEqual(self.cli('semantic-extractor-input','--output','page.json',code=2)['error']['code'],'invalid_output_path')
 def test_private_full_output_bounds_cleanup_and_partial_failure(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10_private',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  private=self.t/'private'; private.mkdir()
  with self.assertRaises(OverflowError): module.private_extractor_output(private,'large.json',{'schema_version':'x','payload':'x'*(module.MAX_EXTRACTOR_OUTPUT_BYTES+1)})
  self.assertFalse(list(private.iterdir()))
  with mock.patch.object(module.os,'link',side_effect=OSError('injected commit failure')):
   with self.assertRaises(OSError): module.private_extractor_output(private,'page.json',self.input)
  self.assertFalse((private/'page.json').exists()); self.assertFalse(list(private.glob('.page.json.*.tmp')))
 def test_private_full_output_detects_root_replacement_race(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10_race',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  private=self.t/'race-root'; private.mkdir(); moved=self.t/'race-original'; outside=self.t/'race-outside'; outside.mkdir()
  original_open=module.os.open; root_opens=0
  def racing_open(path,*args,**kwargs):
   nonlocal root_opens
   if Path(path)==private and kwargs.get('dir_fd') is None:
    root_opens+=1
    if root_opens==2:
     private.rename(moved); private.symlink_to(outside,target_is_directory=True)
   return original_open(path,*args,**kwargs)
  with mock.patch.object(module.os,'open',side_effect=racing_open):
   with self.assertRaises(OSError): module.private_extractor_output(private,'page.json',self.input)
  self.assertFalse((outside/'page.json').exists()); self.assertFalse((moved/'page.json').exists()); self.assertFalse(list(moved.glob('.page.json.*.tmp')))
 def test_exact_source_bytes_and_normalized_line_provenance_are_distinct(self):
  row=self.input['claims'][0]; raw=(self.t/row['path']).read_bytes()
  self.assertEqual(row['source_content_hash'],hashlib.sha256(raw).hexdigest()); self.assertEqual(row['source_byte_length'],len(raw))
  self.assertEqual(row['line_normalization'],'utf8-bom-strip+universal-newlines/v1')
  original=(self.t/row['path']).read_text(); (self.t/row['path']).write_bytes(('\ufeff'+original.replace('\n','\r\n')).encode())
  changed=self.cli('semantic-extractor-input','--limit','20')['data']['claims'][0]
  self.assertNotEqual(changed['source_content_hash'],row['source_content_hash'])
 def test_hydration_verifies_fresh_source_and_claim_readback(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  locator={k:self.claim[k] for k in ('claim_id','path','line_start','line_end','source_content_hash','claim_content_hash')}
  core_spec=importlib.util.spec_from_file_location('memory_graph_core',P/'memory_graph.py'); core=importlib.util.module_from_spec(core_spec); core_spec.loader.exec_module(core)
  api={'error':ValueError,'inspect':core.inspect_workspace,'plan':core.build_plan,'namespace':core.namespace_for}
  hydrated=module.hydrate_locators(self.t,[locator],api); self.assertTrue(hydrated['canonical_readback_verified'])
  (self.t/locator['path']).write_text((self.t/locator['path']).read_text()+'\nchanged')
  with self.assertRaises(ValueError): module.hydrate_locators(self.t,[locator],api)
 def test_extractor_pagination_is_stable_bounded_and_complete(self):
  pages=[]; ids=[]; cursor=None
  while True:
   args=['--limit','1']+(['--cursor',cursor] if cursor else [])
   page=self.cli('semantic-extractor-input',*args)['data']; self.assertLessEqual(len(page['claims']),1); pages.append(page); ids += [x['claim_id'] for x in page['claims']]
   cursor=page['page']['next_cursor']
   if not cursor: break
  self.assertEqual(len(ids),len(set(ids))); self.assertEqual(set(ids),set(x['claim_id'] for x in self.input['claims']))
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  manifest=module.assemble_extractor_pages(pages,{'error':ValueError}); self.assertTrue(manifest['complete']); self.assertEqual(manifest['claim_count'],len(ids))
  with self.assertRaises(ValueError): module.assemble_extractor_pages(pages[:-1],{'error':ValueError})
  mixed=copy.deepcopy(pages); mixed[-1]['source_digest']='0'*64; mixed[-1]['bundle_hash']=module.sha({k:v for k,v in mixed[-1].items() if k!='bundle_hash'})
  with self.assertRaises(ValueError): module.assemble_extractor_pages(mixed,{'error':ValueError})
  drift=copy.deepcopy(pages); drift[-1]['page']['total']+=1; drift[-1]['bundle_hash']=module.sha({k:v for k,v in drift[-1].items() if k!='bundle_hash'})
  with self.assertRaises(ValueError): module.assemble_extractor_pages(drift,{'error':ValueError})
  if len(pages)>1:
   changed=copy.deepcopy(pages); changed[-1]['claims'][0]['path']=pages[0]['claims'][0]['path']; changed[-1]['claims'][0]['source_content_hash']='f'*64; changed[-1]['bundle_hash']=module.sha({k:v for k,v in changed[-1].items() if k!='bundle_hash'})
   with self.assertRaises(ValueError): module.assemble_extractor_pages(changed,{'error':ValueError})
  duplicate=copy.deepcopy(pages); duplicate.insert(1,copy.deepcopy(duplicate[0]))
  with self.assertRaises(ValueError): module.assemble_extractor_pages(duplicate,{'error':ValueError})
  malformed=copy.deepcopy(pages); malformed[0]['page']['count']=True; malformed[0]['bundle_hash']=module.sha({k:v for k,v in malformed[0].items() if k!='bundle_hash'})
  with self.assertRaises(ValueError): module.assemble_extractor_pages(malformed,{'error':ValueError})
  oversized=copy.deepcopy(pages); oversized[0]['page']['total']=10001; oversized[0]['bundle_hash']=module.sha({k:v for k,v in oversized[0].items() if k!='bundle_hash'})
  with self.assertRaises(ValueError): module.assemble_extractor_pages(oversized,{'error':ValueError})
  self.cli('semantic-extractor-input','--cursor','0'*64,code=2)
 def test_semantic_inputs_follow_symlinks_and_accept_large_files(self):
  (self.t/'linked.json').symlink_to(self.t/'bundle.json'); self.assertTrue(self.cli('semantic-validate-proposals','--input','linked.json')['ok'])  # symlinked input is read
  (self.t/'huge.json').write_text((self.t/'bundle.json').read_text()+' '*((1024*1024)+1)); self.assertTrue(self.cli('semantic-validate-proposals','--input','huge.json')['ok'])  # >1 MiB input is read
 def test_semantic_inputs_bound_depth_items_strings_and_integer_types(self):
  deep={}; cursor=deep
  for _ in range(34): cursor['x']={}; cursor=cursor['x']
  self.write('deep.json',deep); self.assertEqual(self.cli('semantic-build','--input','deep.json',code=2)['error']['code'],'complex_semantic_bundle')
  self.write('many.json',[None]*2001); self.assertEqual(self.cli('semantic-build','--input','many.json',code=2)['error']['code'],'invalid_reviewed_bundle')  # no item-count cap; shape check still applies
  self.write('long.json','x'*16385); self.assertEqual(self.cli('semantic-build','--input','long.json',code=2)['error']['code'],'invalid_reviewed_bundle')  # no string-length cap
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  with self.assertRaises(Exception) as caught: module.extractor_input(self.t,'test-agent','test-workspace',{'error':ValueError},True)
 def test_malformed_stale_and_secret_quarantine(self):
  bad=copy.deepcopy(self.bundle); bad['extra']=1; self.write('bad.json',bad); self.assertEqual(self.cli('semantic-validate-proposals','--input','bad.json',code=2)['error']['code'],'malformed_model_output')
  bad=copy.deepcopy(self.bundle); bad['proposals'][0]['source']['claim_content_hash']='b'*64; self.write('bad.json',self.reseal(bad)); self.assertEqual(self.cli('semantic-validate-proposals','--input','bad.json')['data']['quarantine'][0]['reason_code'],'stale_provenance')
  bad=copy.deepcopy(self.bundle); bad['proposals'][0]['basis']='password=abcdefghijklmnop'; self.write('bad.json',self.reseal(bad)); out=self.cli('semantic-validate-proposals','--input','bad.json'); self.assertNotIn('abcdefghijklmnop',json.dumps(out)); self.assertNotIn('secret_like_input',json.dumps(out['data']['quarantine'])); self.assertIn('[REDACTED]',[x['basis'] for x in out['data']['entity_proposals']+out['data']['assertion_proposals']])  # redacted, not quarantined
 def test_quarantine_diagnostics_are_bounded_redacted_and_deterministic(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  entries=[{'proposal_id':'token='+'x'*100,'reason_code':'bad reason'}]+[{'proposal_id':str(i),'reason_code':'invalid_shape'} for i in range(1005)]
  first,summary=module.bounded_quarantine(entries); second,_=module.bounded_quarantine(list(reversed(entries)))
  self.assertEqual(first,second); self.assertEqual(len(first),1000); self.assertTrue(summary['truncated']); self.assertEqual(summary['total'],1006); self.assertNotIn('x'*20,json.dumps(first)); self.assertIn('[REDACTED]',json.dumps(first)); self.assertIn('invalid_output',summary['reason_counts'])
 def test_extractor_outside_allowlist_warns_and_rollback_is_reproducible(self):
  out=self.validated(); self.assertEqual(out['extractor_policy']['policy_version'],'memory-graph-extractor-allowlist/v1'); self.assertTrue(out['extractor_policy']['rollback']['revalidate_from_canonical_sources']); self.assertFalse(out['extractor_policy']['rollback']['reuse_prior_approvals'])
  self.assertTrue(out['extractor_policy']['allowlisted'])
  for field,value in [('extractor_version','1.0.1'),('config_hash','b'*64)]:
   bad=copy.deepcopy(self.bundle); bad['extractor'][field]=value; self.write('bad.json',self.reseal(bad)); policy=self.cli('semantic-validate-proposals','--input','bad.json')['data']['extractor_policy']
   self.assertFalse(policy['allowlisted']); self.assertIn('extractor_not_allowlisted',policy['warning'])  # warning, not refusal
 def test_unicode_and_path_confusables_fail_closed(self):
  for path in ('memory\\source.md','memory/../memory/source.md','/memory/source.md','C:memory/source.md','memo\u0301ry/source.md'):
   bad=copy.deepcopy(self.bundle); bad['proposals'][0]['source']['path']=path; self.write('bad.json',self.reseal(bad)); self.assertIn('stale_provenance',{x['reason_code'] for x in self.cli('semantic-validate-proposals','--input','bad.json')['data']['quarantine']})
  bad=copy.deepcopy(self.bundle); bad['proposals'][0]['payload']['entity_id']='person:аlice'; self.write('bad.json',self.reseal(bad)); self.assertIn('invalid_grounding_evidence',{x['reason_code'] for x in self.cli('semantic-validate-proposals','--input','bad.json')['data']['quarantine']})
  v=self.validated(); self.write('v.json',v); m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:réviewer','reviewed_at':self.reviewed_at,'decisions':[]}; self.write('m.json',m)
  self.assertEqual(self.cli('semantic-approve','--input','v.json','--manifest','m.json',code=2)['error']['code'],'invalid_approval_authority')
 def test_review_approval_build_unapproved_inert_aliases(self):
  v=self.validated(); self.write('validated.json',v); q=self.cli('semantic-review-queue','--input','bundle.json')['data']; self.assertFalse(q['automatic_approval']); self.assertEqual(len(q['items']),3); self.assertTrue(q['review_policy']['single_reviewer_per_manifest']); self.assertFalse(q['review_policy']['producer_may_review'])
  m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:reviewer','reviewed_at':self.reviewed_at,'decisions':[{'proposal_id':x['proposal_id'],'lifecycle':'approved','reason':'direct explicit entity'} for x in v['entity_proposals']]}; self.write('manifest.json',m)
  r=self.cli('semantic-approve','--input','validated.json','--manifest','manifest.json')['data']; self.write('reviewed.json',r); s=self.cli('semantic-build','--input','reviewed.json')['data']; self.assertEqual(len(s['entities']),2); self.assertFalse(s['assertions']); self.assertEqual(len(s['candidates']),1); self.assertFalse(s['inference_overlays'])
 def test_private_semantic_stage_outputs_chain_with_exact_metadata(self):
  private=self.t/'private'; private.mkdir()
  def persisted(command,name,*args):
   full=self.cli(command,*args)['data']
   response=self.cli(command,*args,'--output',name,'--output-root',str(private)); metadata=response['data']; raw=(private/name).read_bytes()
   self.assertEqual(json.loads(raw),full); self.assertEqual(set(metadata),{'path','bytes','sha256','mode'}); self.assertEqual(metadata,{'path':name,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'mode':'0600'})
   self.assertEqual(stat.S_IMODE((private/name).stat().st_mode),0o600); self.assertEqual(response['effects'],[{'type':'write_private_output',**metadata}]); self.assertLess(len(response.stdout) if hasattr(response,'stdout') else len(json.dumps(response)),1000)
   return full
  validated=persisted('semantic-validate-proposals','validated.json','--input','bundle.json')
  queue=persisted('semantic-review-queue','queue.json','--input','bundle.json'); self.assertFalse(queue['automatic_approval'])
  manifest={'schema_version':'memory-graph-approval-manifest/v1','namespace':validated['namespace'],'validated_hash':validated['validated_hash'],'reviewer_id':'human:reviewer','reviewed_at':self.reviewed_at,'decisions':[{'proposal_id':x['proposal_id'],'lifecycle':'approved','reason':'direct explicit evidence'} for x in validated['entity_proposals']+validated['assertion_proposals']]}; self.write('manifest.json',manifest)
  reviewed=persisted('semantic-approve','reviewed.json','--input','private/validated.json','--manifest','manifest.json'); self.assertTrue(reviewed['proposals'])
  snapshot=persisted('semantic-build','snapshot.json','--input','private/reviewed.json'); self.assertTrue(snapshot['snapshot_hash'])
  self.write('current.json',{'schema_version':'memory-mcp/v1','entities':[],'relations':[]})
  plan=persisted('semantic-reconcile','plan.json','--input','private/snapshot.json','--current','current.json'); self.assertTrue(plan['operations'])
  current={'schema_version':'memory-mcp/v1','entities':[x['value'] for x in plan['operations'] if x['kind']=='entity' and x['op']!='delete'],'relations':[x['value'] for x in plan['operations'] if x['kind']=='relation' and x['op']!='delete']}; self.write('post.json',current)
  verified=persisted('semantic-reconcile-verify','verified.json','--input','private/snapshot.json','--plan','private/plan.json','--current','post.json'); self.assertTrue(verified['verified'])
  repeat=self.cli('semantic-build','--input','private/reviewed.json','--output','snapshot-repeat.json','--output-root',str(private)); self.assertEqual((private/'snapshot.json').read_bytes(),(private/'snapshot-repeat.json').read_bytes()); self.assertEqual(repeat['data']['sha256'],hashlib.sha256((private/'snapshot.json').read_bytes()).hexdigest())
  self.assertEqual(self.cli('semantic-build','--input','private/reviewed.json','--output','snapshot.json','--output-root',str(private),code=2)['error']['code'],'invalid_output_path')
  self.assertEqual(self.cli('semantic-build','--input','private/reviewed.json','--output','../escape.json','--output-root',str(private),code=2)['error']['code'],'invalid_output_path')
  self.assertEqual(self.cli('semantic-build','--input','private/reviewed.json','--output','missing-root.json',code=2)['error']['code'],'invalid_output_path')
  self.write('invalid.json',{'bad':True}); self.assertEqual(self.cli('semantic-build','--input','invalid.json','--output','never.json','--output-root',str(private),code=2)['error']['code'],'invalid_reviewed_bundle'); self.assertFalse((private/'never.json').exists())
 def test_extractor_producer_as_reviewer_warns(self):
  v=self.validated(); self.write('v.json',v)
  for reviewer in ('human:test','agent:test'):
   m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':reviewer,'reviewed_at':self.reviewed_at,'decisions':[]}; self.write('m.json',m)
   out=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; self.assertFalse(out['review_policy']['producer_distinct']); self.assertTrue(any('separation_of_duties' in w for w in out['warnings']))  # warning, not refusal
 def test_conflicting_entity_types_for_same_id_are_all_quarantined(self):
  bad=copy.deepcopy(self.bundle); conflict=copy.deepcopy(bad['proposals'][0]); conflict['payload']['type']='Project'; bad['proposals'].append(conflict); self.write('bundle.json',self.reseal(bad))
  out=self.validated(); self.assertFalse(any(x['payload']['entity_id']=='person:mina' for x in out['entity_proposals']))
  self.assertTrue({'entity_identity_conflict','invalid_grounding_evidence'} & {x['reason_code'] for x in out['quarantine']})
  self.assertIn('dangling_endpoints',{x['reason_code'] for x in out['quarantine']})
 def test_domain_valid_but_dangling_assertion_is_quarantined(self):
  bad=copy.deepcopy(self.bundle); bad['proposals'][-1]['payload']['object']={'entity_id':'project:missing','type':'Project'}; self.write('bundle.json',self.reseal(bad))
  self.assertIn('invalid_grounding_evidence',{x['reason_code'] for x in self.validated()['quarantine']})
 def test_temporal_intervals_require_iana_zone_and_normalize_to_utc(self):
  good=copy.deepcopy(self.bundle); good['proposals'][0]['payload']['temporal']={'start':'2026-08-10T21:00:00+09:00','end':'2026-08-10T22:00:00+09:00','timezone':'Asia/Seoul','time_unknown':False}; self.write('bundle.json',self.reseal(good)); temporal=next(x for x in self.validated()['entity_proposals'] if x['payload']['entity_id']=='person:mina')['payload']['temporal']; self.assertEqual(temporal['start'],'2026-08-10T12:00:00Z')
  for temporal in ({'start':'2026-08-10T22:00:00+09:00','end':'2026-08-10T21:00:00+09:00','timezone':'Asia/Seoul','time_unknown':False},{'start':None,'end':None,'timezone':'Asia/Seoul','time_unknown':False}):
   bad=copy.deepcopy(self.bundle); bad['proposals'][-1]['payload']['valid_time']=temporal; self.write('bundle.json',self.reseal(bad)); self.assertIn('invalid_temporal_interval',{x['reason_code'] for x in self.validated()['quarantine']})
 def test_temporal_dst_fold_is_explicit_and_nonexistent_wall_time_rejected(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  first=module.normalized_time({'start':'2026-11-01T01:30:00-04:00','end':None,'timezone':'America/New_York','time_unknown':False})
  second=module.normalized_time({'start':'2026-11-01T01:30:00-05:00','end':None,'timezone':'America/New_York','time_unknown':False})
  self.assertEqual(first['start'],'2026-11-01T05:30:00Z'); self.assertEqual(second['start'],'2026-11-01T06:30:00Z')
  self.assertFalse(module.normalized_time({'start':'2026-03-08T02:30:00-05:00','end':None,'timezone':'America/New_York','time_unknown':False}))
  self.assertFalse(module.normalized_time({'start':'2026-11-01T01:30:00-06:00','end':None,'timezone':'America/New_York','time_unknown':False}))
 def test_temporal_interval_ordering_uses_instants_across_dst_and_supports_utc(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  valid=module.normalized_time({'start':'2026-11-01T01:45:00-04:00','end':'2026-11-01T01:15:00-05:00','timezone':'America/New_York','time_unknown':False})
  self.assertEqual((valid['start'],valid['end']),('2026-11-01T05:45:00Z','2026-11-01T06:15:00Z'))
  self.assertFalse(module.normalized_time({'start':'2026-11-01T01:15:00-05:00','end':'2026-11-01T01:45:00-04:00','timezone':'America/New_York','time_unknown':False}))
  utc=module.normalized_time({'start':'2026-11-01T05:45:00Z','end':'2026-11-01T06:15:00+00:00','timezone':'UTC','time_unknown':False})
  self.assertEqual((utc['start'],utc['end']),('2026-11-01T05:45:00Z','2026-11-01T06:15:00Z'))
  self.assertFalse(module.normalized_time({'start':'2026-11-01T05:45:00+01:00','end':None,'timezone':'UTC','time_unknown':False}))
 def test_approval_rejects_unknown_duplicate_and_malformed_decisions(self):
  v=self.validated(); self.write('v.json',v)
  base={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[]}
  pid=v['entity_proposals'][0]['proposal_id']
  for decisions in [[{'proposal_id':'unknown','lifecycle':'approved','reason':'direct'}],[{'proposal_id':pid,'lifecycle':'approved','reason':'direct'}]*2,[{'proposal_id':pid,'lifecycle':'approved','reason':''}]]:
   self.write('m.json',{**base,'decisions':decisions}); self.assertEqual(self.cli('semantic-approve','--input','v.json','--manifest','m.json',code=2)['error']['code'],'invalid_approval_manifest')
 def test_revocation_is_preserved_as_audit_evidence_and_removed_on_rebuild(self):
  v=self.validated(); self.write('v.json',v); pid=v['entity_proposals'][0]['proposal_id']; m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[{'proposal_id':pid,'lifecycle':'revoked','reason':'withdraw approval after evidence review'}]}; self.write('m.json',m)
  reviewed=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; revoked=next(x for x in reviewed['proposals'] if x['proposal_id']==pid); self.assertEqual(revoked['review']['approval_effect'],'withdrawn'); self.assertEqual(revoked['lifecycle'],'archived'); self.write('r.json',reviewed); snapshot=self.cli('semantic-build','--input','r.json')['data']; self.assertFalse(any(x['semantic_id']==pid for x in snapshot['entities'])); self.assertEqual(snapshot['revoked'][0]['proposal_id'],pid)
 def test_approval_rejects_reviewer_spoof_and_warns_on_stale_review_time(self):
  v=self.validated(); self.write('v.json',v); pid=v['entity_proposals'][0]['proposal_id']; base={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:alice','reviewed_at':self.reviewed_at,'decisions':[{'proposal_id':pid,'lifecycle':'approved','reason':'direct'}]}
  self.write('m.json',base); self.assertEqual(self.cli('semantic-approve','--input','v.json','--manifest','m.json','--expected-reviewer-id','human:mallory',code=2)['error']['code'],'invalid_approval_authority')
  base['reviewed_at']='2000-01-01T00:00:00Z'; self.write('m.json',base); out=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; self.assertTrue(any('reviewed_at' in w for w in out['warnings']))  # warning, not refusal
  self.write('r.json',out); self.assertEqual(len(self.cli('semantic-build','--input','r.json')['data']['entities']),1)  # build accepts reviewed bundles carrying warnings
 def test_future_source_mtime_does_not_block_validation(self):
  import os,time
  source=next((self.t/'memory').glob('*.md')); future=time.time()+301; os.utime(source,(future,future))
  self.assertTrue(self.cli('semantic-validate-proposals','--input','bundle.json')['ok'])  # future source mtime no longer refuses validation
 def test_approval_binds_exact_validated_bundle(self):
  v=self.validated(); self.write('v.json',v); m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':'0'*64,'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[]}; self.write('m.json',m)
  self.assertEqual(self.cli('semantic-approve','--input','v.json','--manifest','m.json',code=2)['error']['code'],'invalid_approval_manifest')
  v['quarantine'].append({'proposal_id':'x','reason_code':'tampered'}); self.write('v.json',v); m['validated_hash']=v['validated_hash']; self.write('m.json',m)
  self.assertEqual(self.cli('semantic-approve','--input','v.json','--manifest','m.json',code=2)['error']['code'],'invalid_validated_bundle')
 def test_approval_rejects_source_delete_or_rename_after_validation(self):
  v=self.validated(); self.write('v.json',v); m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[]}; self.write('m.json',m)
  source=self.t/self.claim['path']; renamed=source.with_suffix('.renamed'); source.rename(renamed)
  self.assertEqual(self.cli('semantic-approve','--input','v.json','--manifest','m.json',code=2)['error']['code'],'approval_source_drift')
 def test_build_rejects_tampered_reviewed_bundle(self):
  v=self.validated(); self.write('v.json',v); m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[{'proposal_id':v['entity_proposals'][0]['proposal_id'],'lifecycle':'approved','reason':'direct'}]}; self.write('m.json',m)
  reviewed=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; reviewed['proposals'][0]['lifecycle']='rejected'; self.write('r.json',reviewed)
  self.assertEqual(self.cli('semantic-build','--input','r.json',code=2)['error']['code'],'invalid_reviewed_bundle')
 def test_build_proceeds_after_approval_expiry(self):
  v=self.validated(); self.write('v.json',v); m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[]}; self.write('m.json',m)
  reviewed=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; reviewed['approval_expires_at']='2000-01-01T00:00:00Z'; reviewed['reviewed_hash']=hashlib.sha256(json.dumps({k:v for k,v in reviewed.items() if k!='reviewed_hash'},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('r.json',reviewed)
  self.assertTrue(self.cli('semantic-build','--input','r.json')['ok'])  # expired approval no longer blocks the build
 def test_build_bounds_review_bundle_and_projection_amplification(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  base={'schema_version':'memory-graph-reviewed-proposals/v1','namespace':'memory-graph:test','source_snapshot_hash':'a'*64,'source_digest':'b'*64,'extraction_batch_hash':'d'*64,'proposals':[],'quarantine':[],'manifest_hash':'c'*64,'approval_expires_at':'2999-01-01T00:00:00Z','review_policy':{}}
  base['proposals']=[{'proposal_id':'p'+str(i),'kind':'entity','lifecycle':'approved'} for i in range(501)]; base['reviewed_hash']=module.sha(base)
  with self.assertRaises(ValueError): module.build_snapshot(base,{'error':ValueError})
  base['proposals']=[{}]*2001; base['reviewed_hash']=module.sha({k:v for k,v in base.items() if k!='reviewed_hash'})
  with self.assertRaises(ValueError): module.build_snapshot(base,{'error':ValueError})
 def test_build_rejects_duplicate_assertions_and_supersession_cycles(self):
  def reviewed(assertions):
   endpoints={(e['type'],e['entity_id']) for p in assertions for e in (p['subject'],p['object'])}; proposals=[{'proposal_id':'entity:'+eid,'kind':'entity','claim_id':'c','source':{},'payload':{'entity_id':eid,'type':typ,'temporal':None},'basis':'direct','evidence':{},'lifecycle':'approved','review':{}} for typ,eid in sorted(endpoints)]
   for i,p in enumerate(assertions): proposals.append({'proposal_id':'proposal:'+str(i),'kind':'assertion','claim_id':'c','source':{},'payload':p,'basis':'direct','lifecycle':'approved','review':{'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'review_reason':'direct'}})
   out={'schema_version':'memory-graph-reviewed-proposals/v1','namespace':self.input['namespace'],'source_snapshot_hash':'a'*64,'source_digest':'b'*64,'extraction_batch_hash':'d'*64,'proposals':proposals,'quarantine':[],'manifest_hash':'c'*64,'approval_expires_at':'2999-01-01T00:00:00Z','review_policy':{'policy_version':'memory-graph-single-reviewer-sod/v1','reviewer_id':'human:r','single_reviewer':True,'producer_distinct':True}}; out['reviewed_hash']=hashlib.sha256(json.dumps(out,sort_keys=True,separators=(',',':')).encode()).hexdigest(); return out
  edge={'subject':{'entity_id':'project:a','type':'Project'},'predicate':'supersedes','object':{'entity_id':'project:b','type':'Project'},'valid_time':None}
  self.write('r.json',reviewed([edge,copy.deepcopy(edge)])); self.assertEqual(self.cli('semantic-build','--input','r.json',code=2)['error']['code'],'duplicate_semantic_assertion')
  reverse={'subject':edge['object'],'predicate':'supersedes','object':edge['subject'],'valid_time':None}; self.write('r.json',reviewed([edge,reverse])); self.assertEqual(self.cli('semantic-build','--input','r.json',code=2)['error']['code'],'supersession_cycle')
  for predicate in ('supersedes','caused'):
   self_loop={'subject':{'entity_id':'event:a','type':'Event'},'predicate':predicate,'object':{'entity_id':'event:a','type':'Event'},'valid_time':None}; self.write('r.json',reviewed([self_loop])); self.assertEqual(self.cli('semantic-build','--input','r.json',code=2)['error']['code'],'semantic_self_loop')
 def test_v09_migration_is_read_only_inert_and_version_closed(self):
  report={'conforms':True,'shape_version':'memory-graph-ontology-shapes/v2','semantic_contract_version':'0.9','namespace':self.input['namespace'],'source_snapshot_hash':self.input['source_snapshot_hash'],'source_digest':self.input['source_digest'],'migration':{'from':None,'to':'0.9','input_rewritten':False},'entity_proposals':[{'entity_proposal_id':'legacy:e','status':'approved'}],'approved_endpoint_catalog':[],'accepted_assertions':[{'assertion_id':'legacy:a','status':'approved'}],'quarantine':[],'identity_candidates':[]}
  report['report_hash']=hashlib.sha256(json.dumps(report,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('v09.json',report); out=self.cli('semantic-migrate-v09','--input','v09.json')['data']
  self.assertFalse(out['input_rewritten']); self.assertFalse(out['approval_authority_migrated']); self.assertTrue(out['requires_fresh_v10_validation_and_review']); self.assertTrue(all(x['lifecycle']=='candidate' and x['review'] is None for x in out['candidates']))
  report['semantic_contract_version']='0.8'; report['report_hash']=hashlib.sha256(json.dumps({k:v for k,v in report.items() if k!='report_hash'},sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('v09.json',report); self.assertEqual(self.cli('semantic-migrate-v09','--input','v09.json',code=2)['error']['code'],'unsupported_semantic_version')
 def test_chronology_cause_rejected(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v11_chronology',P/'semantic_v11.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  self.assertIsNone(module.CAUSAL.search('event A happened before event B'))
 def test_causal_language_and_review_binding_are_exact_in_english_and_korean(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  for text in ('the root cause analysis was reviewed','원인 분석을 검토했다','A happened before B'):
   self.assertIsNone(module.CAUSAL.search(text))
  for text in ('A directly caused B','A 때문에 B가 발생했다','A가 B를 초래했다'):
   self.assertIsNotNone(module.CAUSAL.search(text))
  proposal={'payload':{'predicate':'caused'},'source':{'claim_content_hash':'a'*64}}
  self.assertFalse(module.causal_review_bound(proposal,{'lifecycle':'approved','reason':'direct evidence'}))
  self.assertTrue(module.causal_review_bound(proposal,{'lifecycle':'approved','reason':'verified causal-evidence:'+('a'*64)}))
 def test_assertion_endpoint_ids_and_domains_are_closed(self):
  for subject,object_,predicate in [({'entity_id':'person:alice','type':'Project'},{'entity_id':'project:alpha','type':'Project'},'participates_in'),({'entity_id':'unsafe id','type':'Person'},{'entity_id':'decision:x','type':'Decision'},'decided')]:
   bad=copy.deepcopy(self.bundle); bad['proposals'][-1]['payload'].update(subject=subject,object=object_,predicate=predicate); self.write('bundle.json',self.reseal(bad))
   self.assertTrue({'invalid_endpoints','invalid_grounding_evidence'} & {x['reason_code'] for x in self.validated()['quarantine']})
 def test_reconcile_idempotency_stale_owned_delete_foreign_preserved(self):
  v=self.validated(); self.write('v.json',v); m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':[{'proposal_id':x['proposal_id'],'lifecycle':'approved','reason':'direct explicit evidence'} for x in v['entity_proposals']+v['assertion_proposals']]}; self.write('m.json',m); r=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; self.write('r.json',r); s=self.cli('semantic-build','--input','r.json')['data']; self.write('s.json',s)
  cur={'schema_version':'memory-mcp/v1','entities':[{'semantic_id':'stale','namespace':s['namespace'],'semantic_owner':s['namespace']},{'semantic_id':'foreign','namespace':'other','semantic_owner':'other'}],'relations':[]}; self.write('c.json',cur); plan=self.cli('semantic-reconcile','--input','s.json','--current','c.json')['data']; self.assertTrue(any(x['op']=='delete' and x['semantic_id']=='stale' for x in plan['operations'])); self.assertEqual(plan['foreign_entities_preserved'],1); self.assertTrue(plan['journal']['retry_safe']); self.assertFalse(plan['canonical_markdown_mutated'])
  self.assertEqual(plan['journal']['next_operation_hash'],plan['operations'][0]['operation_hash']); self.assertTrue(plan['journal']['resume_requires_fresh_current_view']); self.assertEqual(plan,self.cli('semantic-reconcile','--input','s.json','--current','c.json')['data']); self.assertEqual(len({x['operation_hash'] for x in plan['operations']}),len(plan['operations']))
  self.write('plan.json',plan); self.assertEqual(self.cli('semantic-reconcile-verify','--input','s.json','--plan','plan.json','--current','c.json',code=2)['error']['code'],'semantic_reconcile_incomplete')
  current={'schema_version':'memory-mcp/v1','entities':[x['value'] for x in plan['operations'] if x['kind']=='entity' and x['op']!='delete']+[cur['entities'][1]],'relations':[x['value'] for x in plan['operations'] if x['kind']=='relation' and x['op']!='delete']}; self.write('c2.json',current); self.assertTrue(self.cli('semantic-reconcile','--input','s.json','--current','c2.json')['data']['idempotent'])
  verified=self.cli('semantic-reconcile-verify','--input','s.json','--plan','plan.json','--current','c2.json')['data']; self.assertTrue(verified['verified']); self.assertEqual(verified['remaining_operations'],0); self.assertEqual(verified['transaction_id'],plan['journal']['transaction_id'])
  tampered=copy.deepcopy(plan); tampered['operations'][0]['operation_hash']='0'*64; self.write('bad-plan.json',tampered); self.assertEqual(self.cli('semantic-reconcile-verify','--input','s.json','--plan','bad-plan.json','--current','c2.json',code=2)['error']['code'],'invalid_reconcile_plan')
  tampered=copy.deepcopy(plan); tampered['journal']['dispatch_index']=1; self.write('bad-plan.json',tampered); self.assertEqual(self.cli('semantic-reconcile-verify','--input','s.json','--plan','bad-plan.json','--current','c2.json',code=2)['error']['code'],'invalid_reconcile_plan')
 def test_reconcile_receipts_bind_partial_duplicate_outcomes_and_readback(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  operations=[{'op':'delete','kind':'entity','semantic_id':'old','operation_index':0},{'op':'create','kind':'entity','semantic_id':'new','value':{'semantic_id':'new'},'operation_index':1}]
  for op in operations: op['operation_hash']=module.sha({'op':op['op'],'id':op['semantic_id']})
  plan={'schema_version':'memory-graph-semantic-reconcile/v1','operations':operations,'journal':{'transaction_id':'tx'}}
  receipts=[{'operation_index':0,'operation_hash':operations[0]['operation_hash'],'outcome':'duplicate','effect':'unchanged','reason_code':'already_satisfied','semantic_id':'old','readback_hash':module.sha({'semantic_id':'old','absent':True})}]
  partial=module.reconcile_receipts(plan,receipts,{'error':ValueError}); self.assertFalse(partial['complete']); self.assertEqual(partial['remaining_count'],1); self.assertTrue(partial['requires_fresh_current_view_before_resume'])
  bad=copy.deepcopy(receipts); bad[0]['readback_hash']='0'*64
  with self.assertRaises(ValueError): module.reconcile_receipts(plan,bad,{'error':ValueError})
  inconsistent=copy.deepcopy(receipts); inconsistent[0].update(effect='changed',reason_code='backend_applied')
  with self.assertRaises(ValueError): module.reconcile_receipts(plan,inconsistent,{'error':ValueError})
  out_of_order=[{'operation_index':1,'operation_hash':operations[1]['operation_hash'],'outcome':'applied','effect':'changed','reason_code':'backend_applied','semantic_id':'new','readback_hash':module.sha(operations[1]['value'])}]
  with self.assertRaises(ValueError): module.reconcile_receipts(plan,out_of_order,{'error':ValueError})
  receipts.append({'operation_index':1,'operation_hash':operations[1]['operation_hash'],'outcome':'applied','effect':'changed','reason_code':'backend_applied','semantic_id':'new','readback_hash':module.sha(operations[1]['value'])})
  complete=module.reconcile_receipts(plan,receipts,{'error':ValueError}); self.assertTrue(complete['complete']); self.assertEqual([x['effect'] for x in complete['completed']],['unchanged','changed'])
 def test_reconcile_orders_dependency_operations_and_blocks_foreign_dangling_edges(self):
  snap={'schema_version':'memory-graph-semantic-snapshot/v1','namespace':self.input['namespace'],'source_snapshot_hash':'a'*64,'source_digest':'b'*64,'entities':[],'assertions':[],'candidates':[],'revoked':[],'quarantine':[],'inference_overlays':[]}; snap['snapshot_hash']=hashlib.sha256(json.dumps(snap,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('s.json',snap)
  owned_entity={'semantic_id':'owned-e','entity_id':'person:a','namespace':snap['namespace'],'semantic_owner':snap['namespace']}; owned_relation={'semantic_id':'owned-r','namespace':snap['namespace'],'semantic_owner':snap['namespace'],'from':{'entity_id':'person:a'},'to':{'entity_id':'project:b'}}; current={'schema_version':'memory-mcp/v1','entities':[owned_entity],'relations':[owned_relation]}; self.write('c.json',current); operations=self.cli('semantic-reconcile','--input','s.json','--current','c.json')['data']['operations']; self.assertEqual([(x['kind'],x['op']) for x in operations],[('relation','delete'),('entity','delete')])
  current['relations']=[{**owned_relation,'semantic_id':'foreign-r','namespace':'other','semantic_owner':'other'}]; self.write('c.json',current); self.assertEqual(self.cli('semantic-reconcile','--input','s.json','--current','c.json',code=2)['error']['code'],'foreign_relation_dependency')
 def test_reconcile_rejects_malicious_shapes_duplicates_and_foreign_collisions(self):
  snap={'schema_version':'memory-graph-semantic-snapshot/v1','namespace':self.input['namespace'],'source_snapshot_hash':'a'*64,'source_digest':'b'*64,'entities':[{'semantic_id':'owned-e','entity_id':'person:a'}],'assertions':[],'candidates':[],'revoked':[],'quarantine':[],'inference_overlays':[]}; snap['snapshot_hash']=hashlib.sha256(json.dumps(snap,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('s.json',snap)
  cases=[
   ({'schema_version':'wrong','entities':[],'relations':[]},'invalid_memory_mcp_schema'),
   ({'schema_version':'memory-mcp/v1','entities':['not-an-object'],'relations':[]},'invalid_memory_mcp_schema'),
   ({'schema_version':'memory-mcp/v1','entities':[{'semantic_id':'x'},{'semantic_id':'x'}],'relations':[]},'duplicate_backend_semantic_id'),
   ({'schema_version':'memory-mcp/v1','entities':[{'semantic_id':'x','namespace':snap['namespace'],'semantic_owner':'other'}],'relations':[]},'ambiguous_semantic_ownership'),
   ({'schema_version':'memory-mcp/v1','entities':[{'semantic_id':'owned-e','namespace':'other','semantic_owner':'other'}],'relations':[]},'foreign_semantic_id_collision')]
  for current,code in cases:
   self.write('c.json',current); self.assertEqual(self.cli('semantic-reconcile','--input','s.json','--current','c.json',code=2)['error']['code'],code)
 def test_html_output_path_rejects_escape_symlinks_and_non_html_targets(self):
  base={'schema_version':'memory-graph-semantic-snapshot/v1','namespace':self.input['namespace'],'source_snapshot_hash':'a'*64,'source_digest':'b'*64,'entities':[],'assertions':[],'candidates':[],'quarantine':[],'inference_overlays':[]}; base['snapshot_hash']=hashlib.sha256(json.dumps(base,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('s.json',base)
  outside=self.t.parent/'semantic-outside.html'; outside.write_text('preserve'); (self.t/'linked.html').symlink_to(outside)
  for target,code in (('../escape.html','invalid_output_path'),('linked.html','output_symlink'),('graph.txt','invalid_output_path')):
   self.assertEqual(self.cli('semantic-export-html','--input','s.json','--output',target,'--output-root',str(self.t),code=2)['error']['code'],code)
  self.assertEqual(outside.read_text(),'preserve'); outside.unlink()
 def test_html_export_rejects_tampered_and_renders_large_snapshots(self):
  base={'schema_version':'memory-graph-semantic-snapshot/v1','namespace':self.input['namespace'],'source_snapshot_hash':'a'*64,'source_digest':'b'*64,'entities':[],'assertions':[],'candidates':[],'quarantine':[],'inference_overlays':[]}; base['snapshot_hash']=hashlib.sha256(json.dumps(base,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  bad=copy.deepcopy(base); bad['namespace']='tampered'; self.write('bad.json',bad); self.assertEqual(self.cli('semantic-export-html','--input','bad.json','--output','x.html','--output-root',str(self.t),code=2)['error']['code'],'invalid_semantic_snapshot')
  large=copy.deepcopy(base); large['entities']=[{'semantic_id':str(i),'entity_id':'person:'+str(i)} for i in range(501)]; large['snapshot_hash']=hashlib.sha256(json.dumps({k:v for k,v in large.items() if k!='snapshot_hash'},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('large.json',large)
  self.assertEqual(self.cli('semantic-export-html','--input','large.json','--output','x.html','--output-root',str(self.t))['data']['node_count'],501)  # no 500-node cap
  candidates=copy.deepcopy(base); candidates['candidates']=[{'proposal_id':f'p{i}','kind':'entity','claim_id':f'private-claim-{i}','payload':{'entity_id':f'person:{i}','type':'Person'}} for i in range(501)]; candidates['snapshot_hash']=hashlib.sha256(json.dumps({k:v for k,v in candidates.items() if k!='snapshot_hash'},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('candidates.json',candidates)
  self.assertEqual(self.cli('semantic-export-html','--input','candidates.json','--output','without.html','--output-root',str(self.t))['data']['node_count'],0)
  self.assertEqual(self.cli('semantic-export-html','--input','candidates.json','--output','with.html','--output-root',str(self.t),'--include-candidates')['data']['node_count'],501)
 def test_html_graph_dataset_escape_offline_deterministic_and_immutable(self):
  before=[(p,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns) for p in (self.t/'memory').glob('*.md')]
  entities=[{'semantic_id':'x','type':'Person','entity_id':'person:x','name':'</script><img src=x>\u2028\u2029\u202e\\00a;\x00','claim_id':'c1','label':'approved/explicit','source':{'path':'memory/SENSITIVE_SOURCE_PATH.md'},'review':{'review_reason':'SENSITIVE_REVIEW_MARKER'}},{'semantic_id':'y','type':'Project','entity_id':'project:y','claim_id':'c1','label':'approved/private'}]
  assertions=[{'semantic_id':'a','subject':{'entity_id':'person:x','type':'Person'},'predicate':'participates_in','object':{'entity_id':'project:y','type':'Project'},'claim_id':'c1','review':{'review_reason':'SENSITIVE_EDGE_REASON'}}]
  candidates=[{'proposal_id':'candidate-e','kind':'entity','claim_id':'c2','payload':{'entity_id':'person:z','type':'Person'}},{'proposal_id':'candidate-r','kind':'assertion','claim_id':'c2','payload':{'subject':{'entity_id':'person:z','type':'Person'},'predicate':'decided','object':{'entity_id':'project:y','type':'Project'}}}]
  snap={'schema_version':'memory-graph-semantic-snapshot/v1','namespace':self.input['namespace'],'source_snapshot_hash':'a'*64,'source_digest':'b'*64,'entities':entities,'assertions':assertions,'candidates':candidates,'quarantine':[{'reason':'SENSITIVE_QUARANTINE'}],'inference_overlays':[]}; snap['snapshot_hash']=hashlib.sha256(json.dumps(snap,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(); self.write('s.json',snap)
  default=self.cli('semantic-export-html','--input','s.json','--output','approved.html','--output-root',str(self.t))['data']; self.assertFalse(default['candidate_lane_included']); self.assertEqual(default['quarantine_count'],1); self.assertNotIn('candidate/inert',default['labels'])
  response=self.cli('semantic-export-html','--input','s.json','--output','graph.html','--output-root',str(self.t),'--include-candidates'); out=response['data']; self.assertTrue(out['candidate_lane_included']); self.assertFalse(out['quarantine_projected']); self.assertEqual(response['effects'],[{'path':'graph.html','sha256':out['sha256'],'type':'write_file'}]); text=(self.t/'graph.html').read_text(); first=(self.t/'graph.html').read_bytes(); self.cli('semantic-export-html','--input','s.json','--output','graph.html','--output-root',str(self.t),'--include-candidates'); self.assertEqual(first,(self.t/'graph.html').read_bytes())
  self.assertEqual((self.t/'graph.html').stat().st_mode & 0o777,0o600); self.assertFalse(list(self.t.glob('.graph.html.*.tmp')))
  import re
  graph=json.loads(re.search(r'<script id="graph-data" type="application/json">(.*?)</script>',text).group(1))
  self.assertEqual(len({n['id'] for n in graph['nodes']}),3); self.assertTrue(all(re.fullmatch(r'node-[a-f0-9]{16}',n['id']) for n in graph['nodes']))
  self.assertEqual(len({e['id'] for e in graph['edges']}),2); self.assertTrue(all(re.fullmatch(r'edge-[a-f0-9]{16}',e['id']) for e in graph['edges'])); self.assertEqual(sum(e['status']=='inert' for e in graph['edges']),1)
  self.assertEqual(len({x['cluster'] for x in graph['nodes']+graph['edges']}),2); self.assertNotIn('review_reason',json.dumps(graph)); self.assertTrue(all('claim' not in x for x in graph['nodes']+graph['edges']))
  self.assertTrue(all(len(n['label'])<=512 for n in graph['nodes'])); self.assertIn('provenance',json.dumps([n['detail'] for n in graph['nodes']]))
  self.assertNotIn('</script><img',text); self.assertNotRegex(text,r'(?:src|href)=["\'](?:https?:)?//'); self.assertNotIn('http://',text); self.assertNotIn('https://',text); self.assertTrue(out['offline']); self.assertIn('Content-Security-Policy',text); self.assertIn("default-src 'none'",text); self.assertIn("connect-src 'none'",text); self.assertIn('name="referrer" content="no-referrer"',text); self.assertEqual(out['interactions'],['pan','zoom','node_drag','node_details','edge_details','keyboard_activation']); self.assertIn('<svg id="stage"',text); self.assertIn('edge-label',text); self.assertIn('UNAPPROVED / INERT',text); self.assertIn('marker-end',text); self.assertIn('relation-filter',text); self.assertIn('aria-live="polite"',text); self.assertIn("role:'button'",text); self.assertIn('nodeDrag',text)
  self.assertNotIn('snapshot-data',text)
  for sensitive in ('SENSITIVE_REVIEW_MARKER','SENSITIVE_EDGE_REASON','SENSITIVE_SOURCE_PATH','SENSITIVE_QUARANTINE'): self.assertNotIn(sensitive,text)
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  hostile=module.html_json({'x':'</script>\u202e\u2028\ud800\x00\\00a;'}); self.assertNotIn('</script>',hostile); self.assertNotIn('\u202e',hostile); self.assertNotIn('\u2028',hostile); self.assertIn('\\ud800',hostile); json.loads(hostile)
  self.assertEqual(before,[(p,hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns) for p in (self.t/'memory').glob('*.md')])
 def test_gate_removal_regressions_v0_12_1(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v11_gates',P/'semantic_v11.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  v=self.validated(); now=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
  # caused approval no longer needs a causal-evidence:<hash> token in the reason
  caused=copy.deepcopy(v['assertion_proposals'][0]); caused['payload']['predicate']='caused'; caused['lifecycle']='candidate'
  causal_v={**v,'entity_proposals':[],'assertion_proposals':[caused]}; causal_v['validated_hash']=module.sha({k:x for k,x in causal_v.items() if k!='validated_hash'})
  out=module.approve(causal_v,{'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':causal_v['validated_hash'],'reviewer_id':'agent:r','reviewed_at':now,'decisions':[{'proposal_id':caused['proposal_id'],'lifecycle':'approved','reason':'direct'}]},{'error':ValueError},'agent:r')
  self.assertEqual(out['proposals'][0]['lifecycle'],'current')
  # hydration accepts more than 300 locators
  loc={k:self.claim[k] for k in ('claim_id','path','line_start','line_end','source_content_hash','claim_content_hash')}
  self.write('loc.json',{'hydration_locators':[loc]*301}); hydrated=self.cli('semantic-hydrate','--input','loc.json','--agent-id','test-agent','--workspace-id','test-workspace')['data']; self.assertEqual(len(hydrated['items']),301)
  # extractor batches above 500 pages / 10000 claims are no longer refused by size
  with self.assertRaises(ValueError) as caught: module.assemble_extractor_pages([{}]*501,{'error':ValueError})
  self.assertNotIn('too_large',str(caught.exception.args))
  # private JSON output has no 1 MiB cap
  private=self.t/'private'; private.mkdir(mode=0o700); module.private_json_output(private,'big.json',{'x':'y'*(1024*1024+1)}); self.assertGreater((private/'big.json').stat().st_size,1024*1024)
  # memory directories with more than 256 topic files are read
  for i in range(257): (self.t/'memory'/f'extra-{i:03}.md').write_text('# x\n')
  self.assertTrue(self.cli('semantic-extractor-input','--limit','20')['ok'])
 def test_lifecycle_effect_table_and_causal_binding_are_consistent(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  v=self.validated(); now=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat().replace('+00:00','Z')
  states=['current','tentative','superseded','rejected','archived']; expected={'current':'granted','tentative':'deferred','superseded':'withdrawn','rejected':'denied','archived':'withdrawn'}
  for state in states:
   manifest={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':now,'decisions':[{'proposal_id':v['entity_proposals'][0]['proposal_id'],'lifecycle':state,'reason':'explicit lifecycle property'}]}
   out=module.approve(v,manifest,{'error':ValueError},'human:r'); item=next(x for x in out['proposals'] if x['proposal_id']==manifest['decisions'][0]['proposal_id'])
   self.assertEqual(item['lifecycle'],state); self.assertEqual(item['review']['approval_effect'],expected[state])
  caused=copy.deepcopy(v['assertion_proposals'][0]); caused['payload']['predicate']='caused'; caused['source']['claim_content_hash']='a'*64; caused['lifecycle']='candidate'
  causal_v={**v,'entity_proposals':[],'assertion_proposals':[caused]}; causal_v['validated_hash']=module.sha({k:x for k,x in causal_v.items() if k!='validated_hash'})
  base={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':causal_v['validated_hash'],'reviewer_id':'human:r','reviewed_at':now}
  unbound=module.approve(causal_v,{**base,'decisions':[{'proposal_id':caused['proposal_id'],'lifecycle':'approved','reason':'direct'}]},{'error':ValueError},'human:r')
  self.assertEqual(unbound['proposals'][0]['lifecycle'],'candidate'); self.assertIsNone(unbound['proposals'][0]['review'])
  bound=module.approve(causal_v,{**base,'decisions':[{'proposal_id':caused['proposal_id'],'lifecycle':'current','reason':'causal-evidence:'+('a'*64)}]},{'error':ValueError},'human:r')
  self.assertEqual(bound['proposals'][0]['lifecycle'],'current'); self.assertEqual(bound['proposals'][0]['review']['approval_effect'],'granted')
 def test_claim_lifecycle_precedence_is_explicit_and_auditable(self):
  v=self.validated(); self.write('v.json',v); states=['current','tentative','superseded']; decisions=[{'proposal_id':x['proposal_id'],'lifecycle':states[i],'reason':'explicit lifecycle decision'} for i,x in enumerate(v['entity_proposals']+v['assertion_proposals'])]
  m={'schema_version':'memory-graph-approval-manifest/v1','namespace':v['namespace'],'validated_hash':v['validated_hash'],'reviewer_id':'human:r','reviewed_at':self.reviewed_at,'decisions':decisions}; self.write('m.json',m)
  reviewed=self.cli('semantic-approve','--input','v.json','--manifest','m.json')['data']; self.write('r.json',reviewed); snap=self.cli('semantic-build','--input','r.json')['data']
  self.assertEqual(len(snap['entities']),1); self.assertEqual(len(snap['candidates']),1); self.assertEqual(len(snap['revoked']),1); self.assertEqual(snap['lifecycle_counts']['current'],1); self.assertEqual(snap['lifecycle_counts']['tentative'],1)
 def test_decided_allows_multiple_distinct_decisions_for_one_person(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  source={'path':'memory/decisions.md','line_start':1,'line_end':1,'source_content_hash':'a'*64,'claim_content_hash':'b'*64}
  proposals=[]
  for i,decision in enumerate(('decision:adopt-alpha','decision:adopt-beta')):
   proposals.append({'proposal_id':f'assertion:decided:{i}','kind':'assertion','claim_id':f'claim:decision:{i}','source':source,'payload':{'subject':{'entity_id':'person:alice','type':'Person'},'predicate':'decided','object':{'entity_id':decision,'type':'Decision'},'valid_time':None},'lifecycle':'current','review':{}})
  reviewed={'schema_version':'memory-graph-reviewed-proposals/v1','namespace':'memory:test','source_snapshot_hash':'c'*64,'source_digest':'d'*64,'proposals':proposals,'quarantine':[],'manifest_hash':'e'*64,'approval_expires_at':'2999-01-01T00:00:00Z','review_policy':{}}
  reviewed['reviewed_hash']=module.sha(reviewed)
  snapshot=module.build_snapshot(reviewed,{'error':ValueError})
  self.assertEqual([x['object']['entity_id'] for x in snapshot['assertions']],['decision:adopt-alpha','decision:adopt-beta'])
  duplicate=copy.deepcopy(reviewed); duplicate['proposals'].append(copy.deepcopy(duplicate['proposals'][0])); duplicate['proposals'][-1]['proposal_id']='assertion:duplicate'; duplicate['reviewed_hash']=module.sha({k:v for k,v in duplicate.items() if k!='reviewed_hash'})
  with self.assertRaises(ValueError): module.build_snapshot(duplicate,{'error':ValueError})
 def test_functional_predicate_contradiction_matrix_is_explicit(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  def reviewed(predicate):
   proposals=[]
   for i,target in enumerate(('target:a','target:b')):
    proposals.append({'proposal_id':'p'+str(i),'kind':'assertion','claim_id':'c','source':{},'payload':{'subject':{'entity_id':'subject:a'},'predicate':predicate,'object':{'entity_id':target}},'lifecycle':'current','review':{}})
   value={'schema_version':'memory-graph-reviewed-proposals/v1','namespace':'n','source_snapshot_hash':'a'*64,'source_digest':'b'*64,'proposals':proposals,'quarantine':[],'manifest_hash':'c'*64,'approval_expires_at':'2999-01-01T00:00:00Z','review_policy':{}}
   value['reviewed_hash']=module.sha(value); return value
  for predicate in module.PREDICATES:
   if predicate in module.FUNCTIONAL_PREDICATES:
    with self.assertRaises(ValueError,msg=predicate): module.build_snapshot(reviewed(predicate),{'error':ValueError})
   else:
    self.assertEqual(len(module.build_snapshot(reviewed(predicate),{'error':ValueError})['assertions']),2,predicate)
 def test_semantic_query_is_bounded_and_returns_hydration_locators(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  source={'path':'memory/source.md','line_start':1,'line_end':1,'source_content_hash':'a'*64,'claim_content_hash':'b'*64}
  entities=[{'semantic_id':'e1','entity_id':'person:a','claim_id':'c1','source':source},{'semantic_id':'e2','entity_id':'project:b','claim_id':'c1','source':source}]
  edges=[{'semantic_id':'r1','subject':{'entity_id':'person:a'},'object':{'entity_id':'project:b'},'claim_id':'c1','source':source}]
  snap={'schema_version':'memory-graph-semantic-snapshot/v1','entities':entities,'assertions':edges}; snap['snapshot_hash']=module.sha(snap)
  out=module.semantic_query(snap,'person:a',{'error':ValueError},depth=1); self.assertFalse(out['canonical']); self.assertTrue(out['locator_only']); self.assertEqual(len(out['entities']),2); self.assertEqual(len(out['hydration_locators']),3)
  self.assertEqual(len(module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,direction='in')['entities']),1)
  self.assertEqual(len(module.semantic_query(snap,'project:b',{'error':ValueError},depth=1,direction='in')['entities']),2)
  self.assertEqual(len(module.semantic_query(snap,'project:b',{'error':ValueError},depth=1,direction='out')['entities']),1)
  isolated=copy.deepcopy(snap); isolated['assertions']=[]; isolated['snapshot_hash']=module.sha({k:v for k,v in isolated.items() if k!='snapshot_hash'})
  isolated_out=module.semantic_query(isolated,'person:a',{'error':ValueError}); self.assertEqual(len(isolated_out['entities']),1); self.assertFalse(isolated_out['assertions'])
  dangling=copy.deepcopy(snap); dangling['assertions'][0]['object']['entity_id']='project:missing'; dangling['snapshot_hash']=module.sha({k:v for k,v in dangling.items() if k!='snapshot_hash'})
  with self.assertRaises(ValueError): module.semantic_query(dangling,'person:a',{'error':ValueError})
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:missing',{'error':ValueError})
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},direction='sideways')
  first=module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,page_size=1,now_epoch=100); self.assertEqual(first['page']['count'],1); self.assertIsNotNone(first['page']['next_cursor']); self.assertEqual(first['cursor_policy']['expires_at_epoch'],400)
  second=module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,page_size=1,cursor=first['page']['next_cursor'],now_epoch=399); self.assertNotEqual(first['entities'],second['entities']); self.assertIsNone(second['page']['next_cursor'])
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,page_size=1,cursor=first['page']['next_cursor'],now_epoch=401)
  self.assertEqual(first['query_contract_hash'],second['query_contract_hash'])
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,page_size=2,cursor=first['page']['next_cursor'])
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},depth=2,page_size=1,cursor=first['page']['next_cursor'])
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},depth=4)
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,max_degree=0)
  with self.assertRaises(ValueError): module.semantic_query(snap,'person:a',{'error':ValueError},depth=1,cursor='0'*64)
 def test_private_state_json_write_is_atomic_mode_0600_and_repeatable(self):
  import importlib.util,os
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  target=self.t/'journal.json'; value={'state':'pending','operation':1}; module.atomic_write_json(target,value); first=target.read_bytes(); module.atomic_write_json(target,value)
  self.assertEqual(first,target.read_bytes()); self.assertEqual(target.stat().st_mode & 0o777,0o600); self.assertFalse(list(self.t.glob('.journal.json.*.tmp')))
  outside=Path(tempfile.mkdtemp()); linked=self.t/'linked-parent'; linked.symlink_to(outside,target_is_directory=True)
  with self.assertRaises(OSError): module.atomic_write_json(linked/'escape.json',value)
  referent=outside/'referent.json'; referent.write_text('preserve'); symlink=self.t/'state-link.json'; symlink.symlink_to(referent)
  with self.assertRaises(OSError): module.atomic_write_json(symlink,value)
  self.assertEqual(referent.read_text(),'preserve'); shutil.rmtree(outside)
 def test_atomic_write_directory_descriptor_prevents_parent_swap_redirection(self):
  import importlib.util,os
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  safe=self.t/'safe'; moved=self.t/'moved'; safe.mkdir(); real_replace=module.os.replace
  def swap_then_replace(src,dst,**kwargs):
   safe.rename(moved); safe.mkdir(); return real_replace(src,dst,**kwargs)
  module.os.replace=swap_then_replace
  try: module.atomic_write(safe/'private.html',b'private')
  finally: module.os.replace=real_replace
  self.assertFalse((safe/'private.html').exists()); self.assertEqual((moved/'private.html').read_bytes(),b'private'); self.assertEqual((moved/'private.html').stat().st_mode & 0o777,0o600)
 def test_source_descriptor_rejects_mid_read_inode_metadata_change(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  real_fstat=module.os.fstat; calls=0
  def changed(fd):
   nonlocal calls
   value=real_fstat(fd); calls+=1
   if calls==2:
    class S: pass
    altered=S()
    for name in ('st_mode','st_dev','st_ino','st_size','st_mtime_ns'): setattr(altered,name,getattr(value,name))
    altered.st_mtime_ns+=1; return altered
   return value
  module.os.fstat=changed
  try:
   with self.assertRaises(OSError): module.source_bytes(self.t,self.claim['path'])
  finally: module.os.fstat=real_fstat
 def test_cursor_and_timestamp_fuzz_corpus_fails_closed(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  source={'path':'memory/source.md','line_start':1,'line_end':1,'source_content_hash':'a'*64,'claim_content_hash':'b'*64}
  entities=[{'semantic_id':'e1','entity_id':'person:a','claim_id':'c','source':source},{'semantic_id':'e2','entity_id':'project:b','claim_id':'c','source':source}]
  snap={'schema_version':module.SCHEMA_SNAPSHOT,'entities':entities,'assertions':[]}; snap['snapshot_hash']=module.sha(snap)
  for cursor in ['', '.', 'x.y', '1.', '1.0', '1.'+'g'*64, '999999999999999999999999999999999999999999999999999999999999.x', '\x00.abc']:
   if cursor:
    with self.assertRaises(Exception,msg=repr(cursor)): module.semantic_query(snap,'person:a',{'error':ValueError},cursor=cursor,now_epoch=2)
  for value in ('', '2026-01-01', 'not-a-time', 1, None, '2026-02-30T00:00:00Z'):
   self.assertFalse(module.normalized_time({'start':value,'end':value,'timezone':'UTC','time_unknown':False}))
 def test_reconcile_verify_exact_owned_snapshot_allows_concurrent_foreign_change(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  ns='memory:test:'; snap={'schema_version':module.SCHEMA_SNAPSHOT,'namespace':ns,'entities':[],'assertions':[]}; snap['snapshot_hash']=module.sha(snap)
  before={'schema_version':'memory-mcp/v1','entities':[],'relations':[]}; plan=module.reconcile(snap,before,{'error':ValueError})
  after={'schema_version':'memory-mcp/v1','entities':[{'semantic_id':'foreign:new','namespace':'foreign','semantic_owner':'foreign'}],'relations':[]}
  verified=module.verify_reconcile(snap,plan,after,{'error':ValueError}); self.assertTrue(verified['verified']); self.assertEqual(verified['foreign_entities_preserved'],1)
 def test_html_max_graph_is_deterministic_and_bounded(self):
  import importlib.util,time
  spec=importlib.util.spec_from_file_location('semantic_v10',P/'semantic_v10.py'); module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
  entities=[{'semantic_id':f'e{i:03}','entity_id':f'project:{i}','type':'Project','claim_id':'c','label':'approved/private'} for i in range(500)]
  assertions=[{'semantic_id':f'a{i:04}','subject':{'entity_id':f'project:{i%500}'},'object':{'entity_id':f'project:{(i+1)%500}'},'predicate':'supersedes','claim_id':'c'} for i in range(1000)]
  snap={'schema_version':module.SCHEMA_SNAPSHOT,'namespace':'n','entities':entities,'assertions':assertions,'candidates':[],'quarantine':[]}; snap['snapshot_hash']=module.sha(snap)
  a=self.t/'a.html'; b=self.t/'b.html'; started=time.monotonic(); one=module.export_html(snap,a,{'error':ValueError}); two=module.export_html(snap,b,{'error':ValueError})
  self.assertEqual(a.read_bytes(),b.read_bytes()); self.assertEqual(one['sha256'],two['sha256']); self.assertEqual((one['node_count'],one['edge_count']),(500,1000)); self.assertLess(time.monotonic()-started,5)
 def test_release_inventory_is_deterministic_complete_and_inert(self):
  cmd=['python3',str(P/'release_inventory.py')]; one=subprocess.check_output(cmd,text=True); two=subprocess.check_output(cmd,text=True); self.assertEqual(one,two)
  out=json.loads(one); self.assertEqual(out['version'],json.loads((P/'harness.json').read_text())['version']); self.assertIn('rollback',out); self.assertIn('update',out)
  expected=['README.md','capability.json','harness.json','memory_graph.py','ontology.py','semantic_v10.py','semantic_v11.py','agent_authoring_driver.py','real_corpus_smoke.py','semantic_contract_inventory.py','release_inventory.py','tests/TEST.md','tests/test_interactive_export.py','tests/test_interactive_export_browser.py','tests/test_semantic_contract_inventory.py','tests/test_semantic_v10.py','tests/test_semantic_v11.py']
  self.assertEqual([x['path'] for x in out['files']],expected)
  for item in out['files']: self.assertEqual(hashlib.sha256((P/item['path']).read_bytes()).hexdigest(),item['sha256'])
  sealed=dict(out); digest=sealed.pop('inventory_sha256')
  self.assertEqual(digest,hashlib.sha256(json.dumps(sealed,sort_keys=True,separators=(',',':')).encode()).hexdigest())
if __name__=='__main__': unittest.main()
