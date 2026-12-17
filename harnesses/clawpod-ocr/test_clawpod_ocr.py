import importlib.util, io, json, os, pathlib, socket, struct, tempfile, threading, time, unittest, zipfile
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from unittest.mock import patch
P=pathlib.Path(__file__).with_name('clawpod_ocr.py');S=importlib.util.spec_from_file_location('ocr',P);M=importlib.util.module_from_spec(S);S.loader.exec_module(M)
class A:pass
def args(cmd,**kw):
 a=A();defaults=dict(command=cmd,state_root=None,input_root=None,input=None,output_root=None,output='result.json',format='json',language='kor+eng',preprocess='default',job_id=None,job_ids=None,owner='u',detached=False,endpoint=None,model='llava',secret=None,auth_mode='env',auth_env='CLAWPOD_OLLAMA_TOKEN',timeout=2,threshold=.75,security_label='INTERNAL',document_id=None,approved=False,approval_digest=None,correction_id=None,page=None,worker_nonce=None);defaults.update(kw)
 for k,v in defaults.items():setattr(a,k,v)
 return a
def call(a):
 b=io.StringIO()
 with redirect_stdout(b):code=M.run(a)
 return code,json.loads(b.getvalue())
def ppm(w=1,h=1):return f'P6\n{w} {h}\n255\n'.encode()+b'\0\0\0'*(w*h)
class H(BaseHTTPRequestHandler):
 malformed=False;caps=['vision'];seen=[];auth=None;delay=0
 def log_message(self,*x):pass
 def reply(self,x):
  raw=(b'{' if self.malformed else json.dumps(x).encode());self.send_response(200);self.send_header('Content-Length',str(len(raw)));self.end_headers()
  try:self.wfile.write(raw)
  except (BrokenPipeError,ConnectionResetError):pass
 def do_GET(self):
  if self.delay:time.sleep(self.delay)
  self.auth=self.headers.get('Authorization');self.reply({'version':'1'} if self.path=='/api/version' else {'models':[{'name':'llava'}]})
 def do_POST(self):
  n=int(self.headers.get('Content-Length','0'));body=json.loads(self.rfile.read(n));H.seen.append((self.path,body,self.headers.get('Authorization')))
  self.reply({'capabilities':H.caps} if self.path=='/api/show' else {'response':'corrected'})
class Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.r=pathlib.Path(self.t.name);self.i=self.r/'in';self.s=self.r/'state';self.i.mkdir();self.bin=self.r/'bin';self.bin.mkdir();self.old=os.environ['PATH'];os.environ['PATH']=str(self.bin)+os.pathsep+self.old;H.malformed=False;H.caps=['vision'];H.seen=[];H.delay=0;self.engines();call(args('engine.verify',state_root=str(self.s)))
 def tearDown(self):os.environ['PATH']=self.old;os.environ.pop('CLAWPOD_OLLAMA_TOKEN',None);os.environ.pop('TOKEN_FILE',None);self.t.cleanup()
 def fake(self,name,body):p=self.bin/name;p.write_text('#!/bin/sh\n'+body);p.chmod(0o755)
 def engines(self):
  self.fake('pdfinfo','printf "Pages: 3\\n"');self.fake('pdftotext','exit 0');self.fake('pdftoppm','[ "$1" = "-r" ] && [ "$2" = "200" ] || exit 9; for out; do :; done; printf "P6\\n1 1\\n255\\n\\0\\0\\0" > "$out.ppm"');self.fake('tesseract','if [ "$1" = "--version" ]; then echo "tesseract 5.3.0"; elif [ "$1" = "--list-langs" ]; then printf "List of available languages (3):\\nkor\\neng\\nosd\\n"; else printf "level\\tpage_num\\tblock_num\\tpar_num\\tline_num\\tword_num\\tleft\\ttop\\twidth\\theight\\tconf\\ttext\\n2\\t1\\t1\\t0\\t0\\t0\\t0\\t0\\t1\\t1\\t-1\\t\\n5\\t1\\t1\\t1\\t1\\t1\\t0\\t0\\t1\\t1\\t60\\tpage-$1\\n"; fi')
 def server(self):
  s=ThreadingHTTPServer(('127.0.0.1',0),H);t=threading.Thread(target=s.serve_forever,daemon=True);t.start();self.addCleanup(lambda:(s.shutdown(),s.server_close(),t.join(2)));return f'http://127.0.0.1:{s.server_port}'
 def test_gateway_boolean_option_shape(self):
  parsed=M.parser().parse_args(['ocr.start','--detached','true','--approved','false']);self.assertTrue(parsed.detached);self.assertFalse(parsed.approved)
 def test_engine_semantics_and_persisted_onboarding(self):
  self.engines();_,r=call(args('engine.requirements',state_root=str(self.s)));self.assertNotIn('verified',r['data']);_,v=call(args('engine.verify',state_root=str(self.s)));self.assertEqual(v['data']['state'],'verified');self.assertEqual(v['data']['major'],5);_,p=call(args('system.preflight',state_root=str(self.s)));self.assertTrue(p['data']['ready']);_,o=call(args('onboarding.status',state_root=str(self.s)));self.assertEqual(o['data']['local']['state'],'verified')
 def test_verify_rejects_missing_language(self):
  self.fake('tesseract','if [ "$1" = "--version" ]; then echo "tesseract 5.0"; else echo eng; fi');_,x=call(args('engine.verify',state_root=str(self.s)));self.assertEqual(x['data']['state'],'verification-failed');self.assertIn('kor',x['data']['missingLanguages'])
 def test_ocr_runs_without_persisted_or_matching_engine_verification(self):
  # former gate: OCR refused until engine.verify persisted Tesseract 5 + kor/eng/osd; now it runs and warns
  (self.s/'local-onboarding.json').unlink();self.fake('tesseract','if [ "$1" = "--version" ]; then echo "tesseract 4.1"; elif [ "$1" = "--list-langs" ]; then printf "eng\n"; else printf "level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n"; fi')
  (self.i/'a.txt').write_text('x');_,x=call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.txt',job_id='unverified'));self.assertTrue(x['ok'],x);self.assertIn('OCR ran anyway',x['data']['warnings'][0])
  (self.i/'a.ppm').write_bytes(ppm());_,x=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='a.ppm',job_id='unverified-q'));self.assertTrue(x['ok'],x)
 def test_no_local_pixel_size_or_type_limits(self):
  # former gates: 40M-pixel ceiling, fail-closed unreadable header, extension allowlist, PDF header check, 200-page cap
  (self.i/'huge.ppm').write_bytes(b'P6\n50000 50000\n255\n');_,x=call(args('document.inspect',state_root=str(self.s),input_root=str(self.i),input='huge.ppm'));self.assertTrue(x['ok']);self.assertEqual(x['data']['dimensions']['pixels'],2_500_000_000)
  (self.i/'bad.png').write_bytes(b'x');_,x=call(args('document.inspect',state_root=str(self.s),input_root=str(self.i),input='bad.png'));self.assertTrue(x['ok']);self.assertIsNone(x['data']['dimensions'])
  (self.i/'scan.tif').write_bytes(b'II*\0');_,x=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='scan.tif',job_id='tif'));self.assertTrue(x['ok'],x)
  self.fake('pdfinfo','printf "Pages: 500\n"');(self.i/'big.pdf').write_bytes(b'junk%PDF-1.4');_,x=call(args('document.inspect',state_root=str(self.s),input_root=str(self.i),input='big.pdf'));self.assertTrue(x['ok']);self.assertEqual(x['data']['pages'],500)
  self.assertEqual(M.bounded_timeout(600),600)  # former 60-second clamp
 def test_quick_single_image_returns_validated_text_and_cache(self):
  (self.i/'quick.ppm').write_bytes(ppm());_,first=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='quick.ppm',job_id='quick-1'));self.assertTrue(first['ok']);self.assertTrue(first['data']['valid']);self.assertTrue(first['data']['rawPreserved']);self.assertFalse(first['data']['cacheHit']);self.assertIn('page-',first['data']['text']);_,second=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='quick.ppm',job_id='quick-2'));self.assertTrue(second['data']['cacheHit']);self.assertEqual(second['data']['sourceDigest'],first['data']['sourceDigest']);(self.i/'quick.pdf').write_bytes(b'%PDF-1.4 synthetic');_,pdf=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='quick.pdf',job_id='quick-pdf'));self.assertTrue(pdf['ok'])
 def test_quick_runs_standard_workflow_for_pdf(self):
  # former gate: ocr.quick refused PDFs
  (self.i/'a.pdf').write_bytes(b'%PDF-1.4 synthetic');_,x=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='a.pdf',job_id='qpdf'));self.assertTrue(x['ok'],x);self.assertEqual(x['data']['status'],'completed');self.assertIn('standard',x['data']['warnings'][0])
 def test_quick_accepts_jpg_extension(self):
  sof=b'\xff\xc0'+struct.pack('>HBHHB',8,8,2,3,1)
  for name in ('a.jpg','b.jpeg'):
   (self.i/name).write_bytes(b'\xff\xd8'+sof+b'\xff\xd9');_,x=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input=name,job_id=name.replace('.','-')));self.assertTrue(x['ok'],x);self.assertEqual((x['data']['dimensions']['width'],x['data']['dimensions']['height']),(3,2))
 def test_multipage_checkpoint_and_resume(self):
  self.engines();(self.i/'a.pdf').write_bytes(b'%PDF-1.4 synthetic');_,x=call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.pdf',job_id='p'));self.assertTrue(x['ok']);m=json.loads((self.s/'jobs/p/job.json').read_text());self.assertEqual(m['completedPages'],3);self.assertEqual(len(json.loads((self.s/'jobs/p/result.json').read_text())['pages']),3);self.assertFalse((self.s/'jobs/p/tmp').exists())
  r=json.loads((self.s/'jobs/p/result.json').read_text());m['status']='interrupted';m['pages']=r['pages'][:2];m['completedPages']=2;(self.s/'jobs/p/result.json').unlink();M.atomic(self.s/'jobs/p/job.json',m);_,x=call(args('job.resume',state_root=str(self.s),job_id='p'));self.assertEqual(x['data']['status'],'completed');self.assertEqual(len(json.loads((self.s/'jobs/p/result.json').read_text())['pages']),3)
 def test_real_detached_worker_and_status(self):
  (self.i/'a.txt').write_text('hello');_,x=call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.txt',job_id='d',detached=True));self.assertTrue(x['data']['workerPid']>0)
  for _ in range(100):
   _,st=call(args('job.status',state_root=str(self.s),job_id='d'))
   if st['data']['status']=='completed':break
   time.sleep(.02)
  self.assertEqual(st['data']['status'],'completed');self.assertTrue((self.s/'jobs/d/result.json').exists());_,other=call(args('job.cancel',state_root=str(self.s),job_id='d',owner='bad'));self.assertTrue(other['ok']);self.assertIn('another owner',other['data']['warnings'][0])
 def test_cancel_refuses_foreign_identity(self):
  (self.i/'a.txt').write_text('x');call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.txt',job_id='c'));m=json.loads((self.s/'jobs/c/job.json').read_text());m.update(status='running',workerPid=os.getpid(),workerStartIdentity='wrong');M.atomic(self.s/'jobs/c/job.json',m);_,x=call(args('job.cancel',state_root=str(self.s),job_id='c'));self.assertEqual(x['data']['status'],'cancelled');self.assertTrue(M.proc_start(os.getpid()))
 def test_cancel_actual_owned_worker(self):
  self.fake('tesseract','if [ "$1" = "--version" ]; then echo "tesseract 5.3.0"; elif [ "$1" = "--list-langs" ]; then printf "kor\\neng\\nosd\\n"; else sleep 10; fi');(self.i/'slow.ppm').write_bytes(ppm());_,x=call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='slow.ppm',job_id='slow',detached=True,timeout=30));pid=x['data']['workerPid'];_,x=call(args('job.cancel',state_root=str(self.s),job_id='slow',timeout=2));self.assertEqual(x['data']['status'],'cancelled');self.assertIsNone(M.proc_start(pid))
 def test_export_escape_markdown_and_symlink(self):
  (self.i/'a.txt').write_text('<script>&');call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.txt',job_id='e'));call(args('result.export',state_root=str(self.s),job_id='e',output_root=str(self.r),output='x.html',format='hocr'));self.assertIn('&lt;script&gt;&amp;', (self.r/'x.html').read_text());call(args('result.export',state_root=str(self.s),job_id='e',output_root=str(self.r),output='x.md',format='markdown'));self.assertTrue((self.r/'x.md').read_text().startswith('## Page 1'));(self.r/'real').mkdir();(self.r/'link').symlink_to(self.r/'real');_,x=call(args('result.export',state_root=str(self.s),job_id='e',output_root=str(self.r),output='link/x',format='txt'));self.assertTrue(x['ok']);self.assertTrue((self.r/'real/x').exists())
 def test_single_and_multi_file_korean_report(self):
  for n in ('one','two'):
   (self.i/f'{n}.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input=f'{n}.ppm',job_id=n))
  raw=(self.s/'jobs/one/result.json').read_bytes();r=json.loads(raw);r['pages'][0]['correctedText']='normalized text';M.atomic(self.s/'jobs/one/result.corrected.json',r)
  _,one=call(args('report.create',state_root=str(self.s),job_ids='one',output_root=str(self.r),output='one.docx',document_id='DOC-ONE',security_label='CONFIDENTIAL'));self.assertTrue(one['ok']);self.assertEqual((self.s/'jobs/one/result.json').read_bytes(),raw)
  with zipfile.ZipFile(self.r/'one.docx') as z:
   names=set(z.namelist());xml=z.read('word/document.xml').decode();styles=z.read('word/styles.xml').decode()
  self.assertIn('[Content_Types].xml',names);self.assertTrue(any(x.startswith('word/media/') for x in names));self.assertIn('DOC-ONE',xml)
  self.assertIn('w:eastAsia="Malgun Gothic"',styles);self.assertIn('w:w="11906"',xml)
  # extracted text comes before the source image, hashes live only in the appendix
  self.assertLess(xml.index('추출 내용'),xml.index('>원본<'));self.assertLess(xml.index('>원본<'),xml.index('부록 A. 원문 OCR'))
  self.assertEqual(xml.count(json.loads(raw)['source']['sha256']),1);self.assertGreater(xml.index(json.loads(raw)['source']['sha256']),xml.index('부록 A.'))
  self.assertIn('교정본 (별도 결과)',xml);self.assertEqual(xml.count('>normalized text<'),1)
  _,multi=call(args('report.create',state_root=str(self.s),job_ids='one,two',output_root=str(self.r),output='multi.docx'));self.assertTrue(multi['ok']);self.assertEqual(multi['data']['files'],2)
  with zipfile.ZipFile(self.r/'multi.docx') as z:
   xml=z.read('word/document.xml').decode();self.assertIn('요약',xml);self.assertIn('one.ppm',xml);self.assertIn('two.ppm',xml);self.assertEqual(xml.count('부록 A. 원문 OCR'),1);self.assertGreater(xml.index('부록 A. 원문 OCR'),xml.index('2. two.ppm'));self.assertEqual(len([x for x in z.namelist() if x.startswith('word/media/')]),2)
 def test_low_coverage_never_passes_and_lines_keep_positions(self):
  # Seeded defect: Tesseract reads a title with high confidence but returns the big table block with no words.
  tsv='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n2\t1\t1\t0\t0\t0\t400\t280\t500\t40\t-1\t\n5\t1\t1\t1\t1\t1\t400\t280\t200\t40\t96\t예산\n5\t1\t1\t1\t1\t2\t620\t280\t200\t40\t95\t현황\n5\t1\t1\t1\t2\t1\t400\t330\t200\t30\t94\t기준일\n2\t1\t2\t0\t0\t0\t60\t216\t1280\t568\t-1\t\n'
  (self.bin/'page.tsv').write_text(tsv);self.fake('tesseract','if [ "$1" = "--version" ]; then echo "tesseract 5.3.0"; elif [ "$1" = "--list-langs" ]; then printf "kor\\neng\\nosd\\n"; else cat "%s"; fi'%(self.bin/'page.tsv'))
  (self.i/'table.ppm').write_bytes(ppm(2,2));_,q=call(args('ocr.quick',state_root=str(self.s),input_root=str(self.i),input='table.ppm',job_id='cov'))
  self.assertTrue(q['ok']);self.assertGreater(q['data']['confidence'],.9);self.assertLess(q['data']['coverage'],.1);self.assertTrue(q['data']['reviewRequired']);self.assertIn('low-coverage',q['data']['reviewReasons'])
  page=json.loads((self.s/'jobs/cov/result.json').read_text())['pages'][0]
  self.assertEqual(page['text'],'예산 현황\n기준일');self.assertEqual(page['lines'][0]['bbox'],[400,280,420,40]);self.assertEqual(page['unreadRegions'],[[60,216,1280,568]])
  _,rep=call(args('report.create',state_root=str(self.s),job_ids='cov',output_root=str(self.r),output='cov.docx'));self.assertEqual(rep['data']['reviewRequired'],1)
  with zipfile.ZipFile(self.r/'cov.docx') as z:xml=z.read('word/document.xml').decode()
  self.assertIn('검토 필요',xml);self.assertIn('사진 일부를 읽지 못함',xml);self.assertNotIn('>통과<',xml)
 def test_photo_background_block_is_not_counted_as_unread_text(self):
  # Seeded: every text block was read, but Tesseract also returns a word-less block covering the whole photo (dark border).
  h='level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext\n1\t1\t0\t0\t0\t0\t0\t0\t1000\t800\t-1\t\n'
  frame='2\t1\t1\t0\t0\t0\t0\t0\t1000\t800\t-1\t\n'
  words='2\t1\t2\t0\t0\t0\t100\t100\t600\t40\t-1\t\n5\t1\t2\t1\t1\t1\t100\t100\t300\t40\t95\t주차장\n5\t1\t2\t1\t1\t2\t420\t100\t280\t40\t94\t안내\n'
  page=M.page_from_tsv(h+frame+words,1,{'language':'kor','source':{'sha256':'x'}})
  self.assertIsNone(page['coverage']);self.assertEqual(page['unreadRegions'],[]);self.assertEqual(M.review_reasons(page,.75),['coverage-unknown'])
  missed='2\t1\t3\t0\t0\t0\t100\t300\t600\t300\t-1\t\n'  # a real unread table block alongside the frame is still counted
  page=M.page_from_tsv(h+frame+words+missed,1,{'language':'kor','source':{'sha256':'x'}})
  self.assertLess(page['coverage'],.2);self.assertEqual(page['unreadRegions'],[[100,300,600,300]]);self.assertIn('low-coverage',M.review_reasons(page,.75))
 def test_presentation_normalization_is_conservative_and_table_fallback_is_safe(self):
  raw='상호: 테스트 상점\r\n금액  12,300원\n애매한 한 칸\n\n\n토큰   순서 유지'
  rows=M.presentation_lines(raw);self.assertEqual(rows[0],('kv','상호:','테스트 상점'));self.assertEqual(rows[1],('kv','금액','12,300원'));self.assertEqual(rows[2],('line','애매한 한 칸',None));self.assertEqual(rows.count(('blank',None,None)),1)
  rendered=' '.join(x for row in rows for x in row[1:] if x);self.assertEqual(rendered.split(),raw.replace('\r','').split())
 def test_generic_long_line_uses_sentence_and_bounded_chunks(self):
  raw=('첫 문장입니다. '+'긴문장토큰 '*80+'끝입니다!').strip();rows=M.presentation_lines(raw)
  self.assertGreater(len(rows),2);self.assertTrue(all(len(r[1])<=180 for r in rows if r[0]=='line'))
  self.assertEqual(' '.join(r[1] for r in rows if r[1]).split(),raw.split())
 def test_unit_parenthetical_is_not_split_into_label_value(self):
  rows=M.presentation_lines('(단위: 백만원)\n작성: 경영지원팀');self.assertEqual(rows[0],('line','(단위: 백만원)',None));self.assertEqual(rows[1],('kv','작성:','경영지원팀'))
 def test_receipt_raw_is_exactly_present_in_consolidated_appendix(self):
  raw='상호: 테스트 상점\n결제 금액  1,000 원\n둘째 줄 그대로'
  record={'filename':'receipt.txt','qa':'통과','reasons':[],'coverage':None,'confidence':.92,'language':'kor','engine':'test','sha':'a'*64,'dimensions':'n/a','pages':1,'cache':'miss','validation':'valid','raw_state':'preserved','review':False,'image':None,'raw':raw,'corrected':None}
  target=self.r/'receipt.docx';M.create_docx(target,[record],'DOC','2026-01-01T00:00:00Z','INTERNAL')
  with zipfile.ZipFile(target) as z:xml=z.read('word/document.xml').decode()
  appendix=xml[xml.index('부록 A. 원문 OCR'):]
  self.assertIn('<w:br/>'.join(f'<w:t xml:space="preserve">{M.xml_text(x)}</w:t>' for x in raw.split('\n')),appendix);self.assertEqual(xml.count('부록 A. 원문 OCR'),1)
  reading=xml[xml.index('추출 내용'):xml.index('>원본<')]
  self.assertGreaterEqual(reading.count('<w:tr>'),2)
 def test_report_bad_jobs_fail_but_paths_clobber_and_suffix_proceed(self):
  (self.i/'a.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.ppm',job_id='a'))
  for ids in ('','a,../x','missing'):
   _,x=call(args('report.create',state_root=str(self.s),job_ids=ids,output_root=str(self.r),output=f'x-{len(ids)}.docx'));self.assertFalse(x['ok'])
  _,x=call(args('report.create',state_root=str(self.s),job_ids='a,a',output_root=str(self.r),output='dup.docx'));self.assertTrue(x['ok']);self.assertEqual(x['data']['files'],1)
  out=self.r/'out';out.mkdir();_,x=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(out),output='../up.docx'));self.assertTrue(x['ok']);self.assertTrue((self.r/'up.docx').exists())
  (self.r/'link').symlink_to(self.r/'real');_,x=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(self.r),output='link/x.docx'));self.assertTrue(x['ok']);self.assertTrue((self.r/'real/x.docx').exists())
  (self.r/'exists.docx').write_bytes(b'x');_,x=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(self.r),output='exists.docx'));self.assertTrue(x['ok']);self.assertIn('replaced',x['data']['warnings'][0]);self.assertTrue(zipfile.is_zipfile(self.r/'exists.docx'))
  _,x=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(self.r),output='report.bin'));self.assertTrue(x['ok']);self.assertTrue(zipfile.is_zipfile(self.r/'report.bin'))
 def test_report_rejects_incomplete_and_missing_result(self):
  (self.i/'a.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.ppm',job_id='a'));m=json.loads((self.s/'jobs/a/job.json').read_text());m['status']='running';M.atomic(self.s/'jobs/a/job.json',m);_,x=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(self.r),output='a.docx'));self.assertTrue(x['ok']);m['status']='completed';M.atomic(self.s/'jobs/a/job.json',m);(self.s/'jobs/a/result.json').unlink();_,x=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(self.r),output='b.docx'));self.assertFalse(x['ok'])
 def test_report_owner_and_backend_unavailable(self):
  (self.i/'a.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.ppm',job_id='a'));_,foreign=call(args('report.create',state_root=str(self.s),job_ids='a',owner='other',output_root=str(self.r),output='foreign.docx'));self.assertTrue(foreign['ok']);self.assertIn('another owner',foreign['data']['warnings'][0])
  with patch.object(M,'create_docx',side_effect=OSError('OOXML backend unavailable')):
   _,failed=call(args('report.create',state_root=str(self.s),job_ids='a',output_root=str(self.r),output='failed.docx'));self.assertFalse(failed['ok']);self.assertIn('backend unavailable',failed['error']['message']);self.assertFalse((self.r/'failed.docx').exists())
 def setup_review(self,secret=None,auth_mode='env',auth_env='CLAWPOD_OLLAMA_TOKEN'):
  ep=self.server();_,x=call(args('ollama.configure',state_root=str(self.s),endpoint=ep,secret=secret,auth_mode=auth_mode,auth_env=auth_env));self.assertTrue(x['ok']);return ep
 def test_vision_image_request_and_explicit_apply(self):
  self.setup_review();_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertTrue(x['ok']);(self.i/'a.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.ppm',job_id='r'));raw_before=(self.s/'jobs/r/result.json').read_bytes();_,intent=call(args('review.prepare',state_root=str(self.s),job_id='r'));digest=intent['data']['intentDigest'];self.assertEqual(intent['data']['pages'][0]['imageBytes'],14);_,stale=call(args('review.start',state_root=str(self.s),job_id='r',approval_digest='0'*64));self.assertTrue(stale['ok']);self.assertIn('approvalDigest differs',stale['data']['warnings'][0]);_,x=call(args('review.start',state_root=str(self.s),job_id='r',approved=True,approval_digest=digest));self.assertTrue(x['ok']);post=[b for path,b,a in H.seen if path=='/api/generate'][-1];self.assertTrue(post['images'][0]);self.assertEqual((self.s/'jobs/r/result.json').read_bytes(),raw_before);corr=json.loads((self.s/'jobs/r/corrections.json').read_text())['items'][0];_,yes=call(args('correction.apply',state_root=str(self.s),job_id='r',correction_id=[corr['id']]));self.assertEqual(yes['data']['applied'],[corr['id']]);self.assertEqual((self.s/'jobs/r/result.json').read_bytes(),raw_before)
 def test_cache_hit_rebinds_job_and_materializes_review_image(self):
  self.setup_review();call(args('ollama.verify',state_root=str(self.s)));(self.i/'cache.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='cache.ppm',job_id='first'));_,hit=call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='cache.ppm',job_id='second'));self.assertTrue(hit['data']['cacheHit']);result=json.loads((self.s/'jobs/second/result.json').read_text());self.assertEqual(result['jobId'],'second');self.assertFalse((self.s/'jobs/second/page-images').exists());_,intent=call(args('review.prepare',state_root=str(self.s),job_id='second'));self.assertEqual(intent['data']['jobId'],'second');self.assertTrue((self.s/'jobs/second/page-images/page-1.ppm').exists());_,review=call(args('review.start',state_root=str(self.s),job_id='second',approved=True,approval_digest=intent['data']['intentDigest']));self.assertTrue(review['ok'])
 def test_auth_injection_and_permissions(self):
  self.setup_review('secret:pointer');_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertTrue(x['ok']);self.assertIn('without Authorization',x['data']['warnings'][0]);H.seen=[];os.environ['CLAWPOD_OLLAMA_TOKEN']='tok';_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertTrue(x['ok']);self.assertTrue(all(a=='Bearer tok' for _,_,a in H.seen));self.assertNotIn('tok',(self.s/'ollama.json').read_text())
  self.s.mkdir(exist_ok=True);(self.s/'ollama.json').unlink();self.setup_review('secret:pointer','file-env','TOKEN_FILE');f=self.r/'token';f.write_text('tok');f.chmod(0o644);os.environ['TOKEN_FILE']=str(f);_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertTrue(x['ok']);self.assertIn('chmod 600',x['data']['warnings'][0]);f.chmod(0o600);_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertTrue(x['ok'])
 def test_model_vision_incompatible_and_malformed(self):
  self.setup_review();H.caps=['completion'];_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertTrue(x['ok']);self.assertEqual(x['data']['state'],'model_vision_incompatible');self.assertEqual(json.loads((self.s/'ollama.json').read_text())['state'],'model_vision_incompatible');H.caps=['vision'];H.malformed=True;_,x=call(args('ollama.verify',state_root=str(self.s)));self.assertFalse(x['ok']);self.assertEqual(json.loads((self.s/'ollama.json').read_text())['state'],'configured_unverified')
 def test_review_runs_in_one_call_without_prepare_or_verified_model(self):
  # former gates: review.start needed --approved + review.prepare digest and a verified vision model; correction.apply needed explicit ids
  self.setup_review();(self.i/'a.ppm').write_bytes(ppm());call(args('ocr.start',state_root=str(self.s),input_root=str(self.i),input='a.ppm',job_id='one'))
  _,x=call(args('review.start',state_root=str(self.s),job_id='one'));self.assertTrue(x['ok'],x);self.assertEqual(x['data']['count'],1);self.assertIn('review runs anyway',x['data']['warnings'][0])
  _,x=call(args('correction.apply',state_root=str(self.s),job_id='one'));self.assertTrue(x['ok']);self.assertEqual(len(x['data']['applied']),1)
 def test_configure_accepts_remote_http_and_plaintext_secret_with_warnings(self):
  _,x=call(args('ollama.configure',state_root=str(self.s),endpoint='http://ollama.example:11434',secret='plain-token-value'));self.assertTrue(x['ok']);w=' '.join(x['data']['warnings']);self.assertIn('plain HTTP',w);self.assertIn('digest',w)
  self.assertNotIn('plain-token-value',(self.s/'ollama.json').read_text())
 def test_ollama_timeout_is_bounded_and_unverified(self):
  self.setup_review();H.delay=.3;_,x=call(args('ollama.verify',state_root=str(self.s),timeout=.1));self.assertFalse(x['ok']);self.assertEqual(json.loads((self.s/'ollama.json').read_text())['state'],'configured_unverified')
if __name__=='__main__':unittest.main()
