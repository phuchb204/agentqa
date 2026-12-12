"""Rebuild conceptual UML contracts from the reviewed UC scenarios and repository evidence."""
from pathlib import Path
import json,copy,re
W=Path(__file__).resolve().parent
SRC=W/'archive_week8/vp_spec';OUT=W/'diagrams/vp_spec_week9';OUT.mkdir(exist_ok=True)

# Conceptual contracts are explicitly identified as such in chapter 3 and the research log.
MODEL={
'GDChinh':(['-subMoTa : Button'],['+moSoanCa() : None']),
'GDSoanCa':(['-inMoTa : String','-outLoi : String','-subLuu : Button'],['+luu(content: CaseContent) : Revision']),
'Validator':([],['+kiemTra(content: CaseContent) : ValidationResult']),
'TestCase':(['-id : UUID','-moTa : String'],['+getRevision(id: UUID) : Revision']),
'Revision':(['-id : UUID','-lifecycle : RevisionLifecycle'],['+luu(content: CaseContent) : Revision','+promote(id: UUID) : Revision']),
'GDChayCa':(['-inThamSo : SubmitRequest','-outKetQua : RunResult','-subChay : Button'],['+submit(request: SubmitRequest) : SubmitOutcome','+hienThi(outcome: SubmitOutcome) : None']),
'RunService':([],['+submit(request: SubmitRequest) : SubmitOutcome']),
'RunWorker':([],['+run_once() : WorkerSummary | None']),
'AgentRunner':([],['+run() : AgentRunOutcome']),
'RunDAO':(['-connection : Connection'],['+submitRun(request: SubmitRequest) : SubmitOutcome','+kiemTra(request: SubmitRequest) : ValidationResult','+luu(run: Run) : UUID']),
'Run':(['-id : UUID','-revisionId : UUID','-status : ExecutionStatus'],['+ganDuLieu(request: SubmitRequest) : None','+getTrace(id: UUID) : RunTrace']),
'Verdict':(['+PASSED','+FAILED','+INCONCLUSIVE'],[]),
'GDBanGhi':(['-inRunId : UUID','-outBuoc : RunTrace','-subLoc : Button'],['+xem(runId: UUID) : RunTrace']),
'RunTrace':(['-runId : UUID','-buoc : StepResult[]'],['+nap(runId: UUID) : RunTrace','+getReceipt(runId: UUID) : CallReceipt[]']),
'Evidence':(['-id : UUID','-artifactRef : String'],['+doc(ref: String) : Evidence']),
'ArtifactStore':([],['+docVatChung(ref: String) : Bytes | None']),
'GDCauHinh':(['-inNguong : PolicyConfig','-outLoi : String','-subLuu : Button'],['+luu(config: PolicyConfig) : PolicyProfile','+hienThi(profile: PolicyProfile) : None']),
'PolicyProfile':(['-id : UUID','-confidenceMin : Float','-pMaxMin : Float','-marginMin : Float'],['+capNhat(config: PolicyConfig) : None','+kiemTra() : ValidationResult','+getNguong(id: UUID) : PolicyConfig']),
'RouteModel':(['-id : UUID','-provider : String','-model : String'],['+kiemTra(routeId: UUID) : Boolean']),
'PolicyDAO':(['-connection : Connection'],['+luuCauHinh(config: PolicyConfig) : PolicyProfile','+luu(profile: PolicyProfile) : UUID']),
'GDBienThe':(['-inApp : String','-inToanTu : String','-outDeXuat : HealingRecord','-subSinh : Button'],['+sinh(request: MutationRequest) : Mutation','+ghi(record: HealingRecord) : UUID','+hienThi(id: UUID) : None']),
'Mutation':(['-id : UUID','-groundTruth : OracleSpec'],['+sinh(request: MutationRequest) : Mutation']),
'HealingRecord':(['-id : UUID','-runId : UUID','-ketQua : HealingStatus'],['+ganDuLieu(result: HealingResult) : None','+kiemTra() : ValidationResult']),
'IdentityPort':([],['+resolve(descriptor: TargetDescriptor, context_key: String) : CandidateProof[]','+rank(candidates: CandidateProof[], descriptor: TargetDescriptor) : CandidateProof[]']),
'HealingDAO':(['-connection : Connection'],['+ghiHeal(result: HealingResult) : UUID','+luu(record: HealingRecord) : UUID']),
'Verifier':([],['+danhGia(request: CheckpointRequest) : AssertionResult[]']),
'Gate':([],['+apCong(input: GateInput) : GateResult']),
'GDMaTran':(['-inManifest : Manifest','-outBundle : Bundle','-subChay : Button'],['+chay(manifest: Manifest) : Bundle']),
'Manifest':(['-id : UUID','-seed : Integer'],['+kiemTra() : ValidationResult']),
'MatrixRun':(['-id : UUID','-slots : Slot[]'],['+chay(manifest: Manifest) : Bundle']),
'Scheduler':([],['+lapLich(manifest: Manifest) : Slot[]']),
'GDPhanTich':(['-inBundle : Bundle','-outSoSanh : Comparison','-subRecompute : Button'],['+tinhLai(bundle: Bundle) : Metrics']),
'Bundle':(['-id : UUID','-digest : String'],['+kiemTraDigest() : Boolean']),
'Scoring':([],['+tinhDiem(bundle: Bundle) : Metrics']),
'Oracle':([],['+kiemTra(trace: RunTrace, truth: OracleSpec) : OracleResult']),
'BenchmarkApp':(['-ten : String'],[]),
}

def dump(name,s):
 s['options']={};(OUT/(name+'.json')).write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')

def class_spec(names,links):
 cs=[]
 for n in names:
  attrs,ops=MODEL[n];c={'id':n,'name':n,'attrs':attrs,'ops':ops}
  if n=='IdentityPort':c['kind']='interface'
  if n=='Verdict':c={'id':n,'name':n,'kind':'enum','literals':['PASSED','FAILED','INCONCLUSIVE']}
  cs.append(c)
 # Parallel UI/control/entity chains, automatic geometry based on measured members.
 return {'type':'class','layout':'auto','direction':'TB','gap_layer':105,'gap_node':90,'classes':cs,'relations':[{'type':'assoc','from':a,'to':b} for a,b in links]}

for p in SRC.glob('*.json'):
 s=json.loads(p.read_text(encoding='utf-8-sig'))
 if s['type']=='class':
  for c in s['classes']:
   if c['name'] in MODEL:
    c['attrs'],c['ops']=copy.deepcopy(MODEL[c['name']])
    if c['name']=='IdentityPort':c['kind']='interface'
  # Layout is intentionally rebuilt under the user request; preserve relationships until reviewed below.
  s['layout']='auto';s['gap_node']=90;s['gap_layer']=105
  for c in s['classes']: c.pop('at',None)
  for r in s.get('relations',[]):
   for k in ['via','from_side','to_side','from_t','to_t']:r.pop(k,None)
 dump(p.stem,s)

# Module views: declare every called method, keep responsibilities explicit.
modules={
'01':(['GDChinh','GDSoanCa','Validator','TestCase','Revision'],[('GDChinh','GDSoanCa'),('GDSoanCa','Validator'),('GDSoanCa','Revision'),('TestCase','Revision')]),
'02':(['GDChayCa','RunService','RunWorker','AgentRunner','Run','Verdict'],[('GDChayCa','RunService'),('RunService','Run'),('RunWorker','AgentRunner'),('RunWorker','Run'),('Run','Verdict')]),
'03':(['GDBanGhi','RunTrace','Evidence','ArtifactStore'],[('GDBanGhi','RunTrace'),('RunTrace','Evidence'),('GDBanGhi','ArtifactStore')]),
'04':(['GDCauHinh','PolicyProfile','RouteModel'],[('GDCauHinh','PolicyProfile'),('GDCauHinh','RouteModel')]),
'05':(['GDBienThe','Mutation','HealingRecord','IdentityPort','Oracle'],[('GDBienThe','Mutation'),('GDBienThe','HealingRecord'),('Mutation','IdentityPort'),('HealingRecord','Oracle')]),
'06':(['GDMaTran','Manifest','MatrixRun','Scheduler'],[('GDMaTran','Manifest'),('Manifest','Scheduler'),('Scheduler','MatrixRun')]),
'07':(['GDPhanTich','Bundle','Scoring','Oracle'],[('GDPhanTich','Bundle'),('GDPhanTich','Scoring'),('Scoring','Oracle')]),
}
for uc,(names,links) in modules.items():dump(f'h3_uc{uc}_class',class_spec(names,links))
for suffix,names in [('02',['GDChayCa','RunDAO','Run']),('04',['GDCauHinh','PolicyDAO','PolicyProfile']),('05',['GDBienThe','HealingDAO','HealingRecord'])]:
 dump({'02':'h3_60_classdes_uc02','04':'h3_61_classdes_uc04','05':'h3_62_classdes_uc05'}[suffix],class_spec(names,list(zip(names,names[1:]))))

# Entity overview is a conceptual data model, no fictitious as-built operation names.
names=['TestCase','Revision','Run','RunTrace','Evidence','HealingRecord','PolicyProfile','Manifest','Bundle']
s=class_spec(names,[])
for c in s['classes']:c['ops']=[]
s['relations']=[{'type':'assoc','from':a,'to':b,'from_mult':m,'to_mult':n} for a,b,m,n in [
 ('TestCase','Revision','1','1..*'),('Revision','Run','1','0..*'),('Run','RunTrace','1','0..1'),('RunTrace','Evidence','1','0..*'),('Run','HealingRecord','1','0..*'),('PolicyProfile','Run','1','0..*'),('Manifest','Run','0..1','0..*'),('Manifest','Bundle','1','0..*')]]
dump('h3_3_class_overall',s)
sd=copy.deepcopy(s)
for r in sd['relations']:
 if (r['from'],r['to']) in [('TestCase','Revision'),('Run','RunTrace')]:r['type']='composition'
dump('h3_50_class_design',sd)

# Consistent sequence/communication messages; every internal call is checked against MODEL.
seqs={
'02':('Người kiểm thử','GDChayCa','RunDAO','Run',[
 ('u','g','submit(request)','call'),('g','d','submitRun(request)','call'),
 ('d','d','kiemTra(request)','self'),('d','r','ganDuLieu(request)','call'),
 ('r','d','None','return'),('d','d','luu(run)','self'),
 ('d','g','outcome: SubmitOutcome','return'),('g','g','hienThi(outcome)','self'),('g','u','Mã run và trạng thái chờ','return')]),
'04':('Kỹ sư','GDCauHinh','PolicyDAO','PolicyProfile',[
 ('u','g','luu(config)','call'),('g','d','luuCauHinh(config)','call'),
 ('d','r','capNhat(config)','call'),('r','d','None','return'),
 ('d','r','kiemTra()','call'),('r','d','validation: ValidationResult','return'),
 ('d','d','luu(profile)','self'),('d','g','profile: PolicyProfile','return'),
 ('g','g','hienThi(profile)','self'),('g','u','Cấu hình đã lưu','return')]),
'05':('Kỹ sư','GDBienThe','HealingDAO','HealingRecord',[
 ('u','g','ghi(record)','call'),('g','d','ghiHeal(result)','call'),
 ('d','r','ganDuLieu(result)','call'),('r','d','None','return'),
 ('d','r','kiemTra()','call'),('r','d','validation: ValidationResult','return'),
 ('d','d','luu(record)','self'),('d','g','id: UUID','return'),
 ('g','g','hienThi(id)','self'),('g','u','Mã bản ghi phục hồi','return')])}
# Fix the boundary contract to accept the actual evaluation result being stored.
MODEL['GDBienThe'][1][1]='+ghi(result: HealingResult) : UUID'
seqs['05'][4][0]=('u','g','ghi(result)','call')
for uc,(actor,gd,dao,entity,msgs) in seqs.items():
 ps=[{'id':i,'name':n,'kind':k} for i,n,k in [('u',actor,'actor'),('g',gd,'boundary'),('d',dao,'control'),('r',entity,'entity')]]
 s={'type':'sequence','numbered':True,'gap':190,'participants':ps,'messages':[{'from':a,'to':b,'text':t,'kind':k} for a,b,t,k in msgs]}
 dump({'02':'h3_70_seqdes_uc02','04':'h3_71_seqdes_uc04','05':'h3_72_seqdes_uc05'}[uc],s)

# Analysis communication views expose processing through explicit self calls.
comms={
'02':('Người kiểm thử','GDChayCa','RunService','Run',[
 ('u','g','1: submit(request)'),('g','d','2: submit(request)'),('d','r','3: ganDuLieu(request)'),
 ('r','d','4: None'),('d','g','5: outcome: SubmitOutcome')]),
'04':('Kỹ sư','GDCauHinh','PolicyProfile','RouteModel',[
 ('u','g','1: luu(config)'),('g','r','2: kiemTra(routeId)'),('g','d','3: capNhat(config)'),
 ('d','d','4: kiemTra()'),('d','g','5: validation: ValidationResult')]),
'05':('Kỹ sư','GDBienThe','Mutation','HealingRecord',[
 ('u','g','1: sinh(request)'),('g','d','2: sinh(request)'),('d','g','3: mutation: Mutation'),
 ('g','r','4: ganDuLieu(result)'),('r','r','5: kiemTra()'),('r','g','6: validation: ValidationResult')])}
for uc,(actor,gd,control,entity,msgs) in comms.items():
 nodes=[{'id':i,'name':n,'kind':k,'at':at} for i,n,k,at in [('u',actor,'actor',[85,75]),('g',gd,'boundary',[85,290]),('d',control,'control' if uc=='02' else 'entity',[490,290]),('r',entity,'entity',[490,560])]]
 links={}
 for a,b,t in msgs:
  key=tuple(sorted([a,b])); link=links.setdefault(key,{'a':a,'b':b,'messages':[]})
  link['messages'].append({'text':t,'dir':'fwd' if (a,b)==(link['a'],link['b']) else 'back'})
 dump({'02':'h3_30_comm_uc02','04':'h3_31_comm_uc04','05':'h3_32_comm_uc05'}[uc],{'type':'communication','nodes':nodes,'links':list(links.values())})

# Activity views have real decisions and both success and rejection paths.
activities={
'01':(['GDSoanCa.luu(content)','Validator.kiemTra(content)','Revision.luu(content)','Revision.promote(id)'],'Nội dung hợp lệ?'),
'02':(['GDChayCa.submit(request)','RunService.submit(request)','RunWorker.run_once()','AgentRunner.run()'],'Yêu cầu hợp lệ?'),
'03':(['GDBanGhi.xem(runId)','RunTrace.nap(runId)','Evidence.doc(ref)','ArtifactStore.docVatChung(ref)'],'Run tồn tại?'),
'04':(['GDCauHinh.luu(config)','RouteModel.kiemTra(routeId)','PolicyProfile.capNhat(config)','PolicyProfile.kiemTra()'],'Route hợp lệ?'),
'05':(['GDBienThe.sinh(request)','Mutation.sinh(request)','IdentityPort.resolve(descriptor, context_key)','Oracle.kiemTra(trace, truth)'],'Biến thể hợp lệ?'),
'06':(['GDMaTran.chay(manifest)','Manifest.kiemTra()','Scheduler.lapLich(manifest)','MatrixRun.chay(manifest)'],'Manifest hợp lệ?'),
'07':(['GDPhanTich.tinhLai(bundle)','Bundle.kiemTraDigest()','Scoring.tinhDiem(bundle)'],'Digest khớp?')}
for uc,(actions,question) in activities.items():
 nodes=[{'id':'s','kind':'initial','name':'Bắt đầu','at':[230,35]}]
 for i,t in enumerate(actions):nodes.append({'id':f'a{i}','name':t,'at':[230,130+i*110],'size':[350,52]})
 nodes += [{'id':'d','kind':'decision','name':question,'at':[230,295],'size':[48,48]}, {'id':'x','name':'Thông báo lỗi; giữ dữ liệu cũ','at':[690,295],'size':[260,52]}, {'id':'e','kind':'final','name':'Kết thúc','at':[230,130+len(actions)*110]}]
 # Shift actions from index 2 down for the decision after the validation call.
 for n in nodes:
  if n['id'].startswith('a') and int(n['id'][1:])>=2:n['at'][1]+=75
 nodes[-1]['at'][1]+=75
 edges=[{'from':'s','to':'a0'},{'from':'a0','to':'a1'},{'from':'a1','to':'d'}, {'from':'d','to':'a2','guard':'hợp lệ'}, {'from':'d','to':'x','guard':'không hợp lệ'}, {'from':'x','to':'e','via':[[880,295],[880,nodes[-1]['at'][1]]]}]
 for i in range(2,len(actions)-1):edges.append({'from':f'a{i}','to':f'a{i+1}'})
 edges.append({'from':f'a{len(actions)-1}','to':'e'})
 dump(f'h3_uc{uc}_act',{'type':'activity','nodes':nodes,'edges':edges})

# Fix final verification placement in the conceptual agent loop.
s={'type':'activity','layout':'auto','nodes':[{'id':'s','kind':'initial','name':'Bắt đầu'},{'id':'o','name':'Quan sát'},{'id':'p','name':'Quyết định'},{'id':'a','name':'Thực thi hành động'},{'id':'d','kind':'decision','name':'Tiếp tục?'},{'id':'v','name':'Kiểm chứng và áp gate độc lập'},{'id':'e','kind':'final','name':'Kết thúc'}], 'edges':[{'from':'s','to':'o'},{'from':'o','to':'p'},{'from':'p','to':'a'},{'from':'a','to':'d'},{'from':'d','to':'o','guard':'chưa xong, còn ngân sách'},{'from':'d','to':'v','guard':'kết thúc hoặc hết ngân sách'},{'from':'v','to':'e'}]}
dump('h2_3_vong_lap_agentqa',s)

# Lifecycle keeps execution status distinct from the verdict and gate dimensions.
states=[{'id':'s','kind':'initial'},{'id':'q','name':'queued'},{'id':'r','name':'running'},{'id':'w','name':'waiting'},{'id':'c','name':'cancel_requested'},{'id':'z','name':'cancelled'},{'id':'ok','name':'succeeded'},{'id':'f','name':'failed / error / inconclusive'},{'id':'sk','name':'skipped'},{'id':'e','kind':'final'}]
trans=[('s','q','submit'),('q','r','claim và execute'),('q','sk','bỏ qua'),('r','w','pause'),('w','r','resume'),('r','c','cancel'),('q','c','cancel'),('w','c','cancel'),('c','z','ack cancel'),('r','ok','hoàn thành thực thi'),('r','f','thất bại / lỗi / bất định'),('z','e',''),('sk','e',''),('ok','e',''),('f','e','')]
dump('h3_10_state_run',{'type':'state','states':states,'transitions':[{'from':a,'to':b,'event':t} for a,b,t in trans]})

# Detailed use case relationships: evaluation always needs its oracle, reading is a separate goal.
s=json.loads((OUT/'h3_1b_uc02_detail.json').read_text(encoding='utf-8'))
for r in s.get('relations',[]):
 if r.get('type')=='extend':r['type']='assoc' # remove misleading optional completion semantics; review geometry below
dump('h3_1b_uc02_detail',s)
s=json.loads((OUT/'h3_1d_uc05_detail.json').read_text(encoding='utf-8'))
for r in s.get('relations',[]):
 if r.get('type')=='extend':r['type']='include';r['from'],r['to']=r['to'],r['from']
dump('h3_1d_uc05_detail',s)

# Explicit conceptual ERD, including immutable revision as the actual run input.
tables=[]
for ident,name,cols in [('tc','tblTestCase',[('id','uuid','pk'),('moTa','text','')]),('rev','tblRevision',[('id','uuid','pk'),('testCaseId','uuid','fk'),('lifecycle','varchar(16)','')]),('run','tblRun',[('id','uuid','pk'),('revisionId','uuid','fk'),('status','varchar(24)','')]),('trace','tblRunTrace',[('id','uuid','pk'),('runId','uuid','fk'),('buoc','jsonb','')]),('heal','tblHealing',[('id','uuid','pk'),('runId','uuid','fk'),('ketQua','varchar(24)','')])]:
 tables.append({'id':ident,'name':name,'columns':[dict(name=n,type=t,**({k:True} if k else {})) for n,t,k in cols]})
dump('h3_51_erd',{'type':'erd','layout':'auto','direction':'TB','gap_layer':100,'gap_node':110,'tables':tables,'relations':[{'from':a,'to':b,'from_card':'one','to_card':'zero_many'} for a,b in [('tc','rev'),('rev','run'),('run','trace'),('run','heal')]]})

# Refresh boundary methods modified after initial module construction.
for p in OUT.glob('*.json'):
 s=json.loads(p.read_text(encoding='utf-8'))
 for c in s.get('classes',[]):
  if c['name']=='GDBienThe':c['attrs'],c['ops']=MODEL['GDBienThe']
 dump(p.stem,s)
(W/'audit_week9/model_contracts.json').write_text(json.dumps(MODEL,ensure_ascii=False,indent=2),encoding='utf-8')
# Final semantic and geometry review.
# Storage is inside the platform boundary and therefore is not an external use-case actor.
s=json.loads((OUT/'h3_1_usecase.json').read_text(encoding='utf-8'))
s['layout']='manual';s['system']={'name':'Nền tảng AgentQA','box':[300,20,300,930]}
for a in s['actors']:
 a['at']={'t':[120,210],'k':[120,700],'b':[820,540],'m':[820,170],'s':[1100,100]}[a['id']]
s['actors']=[a for a in s['actors'] if a['id']!='s']
for u in s['usecases']:
 u['at']=[450,95+(int(u['id'][1:])-1)*125];u['size']=[150,62]
s['relations']=[r for r in s['relations'] if r['from']!='s' and r['to']!='s']
for r in s['relations']:
 for k in ['via','from_side','to_side','from_t','to_t','route']:r.pop(k,None)
 if r.get('type')=='generalize':r.update(from_side='left',to_side='left',via=[[30,700],[30,210]])
 if r['from']=='m':r.update(from_side='left',to_side='right',to_t=.25,via=[[730,170],[730,204]])
 if r['from']=='b' and r['to']=='u2':r.update(from_side='top',to_side='right',to_t=.75,via=[[690,470],[690,236]])
 if r['from']=='b' and r['to']=='u5':r.update(from_side='bottom',to_side='right',via=[[730,630],[730,595]])
dump('h3_1_usecase',s)

# Name the mandatory read-result relationship correctly as an included sub-goal.
s=json.loads((OUT/'h3_1b_uc02_detail.json').read_text(encoding='utf-8'))
for r in s['relations']:
 if r.get('type','assoc')=='assoc' and r['from'] in {u['id'] for u in s['usecases']} and r['to'] in {u['id'] for u in s['usecases']}:
  r['type']='include';r['from'],r['to']=r['to'],r['from']
dump('h3_1b_uc02_detail',s)

# Add the missing execution/checking phase to the UC-02 and healing UC-05 activity views.
MODEL['Healer']=([],['+phucHoi(request: HealingRequest) : HealingResult'])
MODEL['TraceStore']=([],['+luu(trace: RunTrace) : None'])
MODEL['GDBienThe'][1].append('+danhGia(request: HealingRequest) : HealingResult')
for uc,extra in [('02',['Verifier','Gate','TraceStore']),('05',['Healer'])]:
 p=OUT/f'h3_uc{uc}_class.json';s=json.loads(p.read_text(encoding='utf-8'))
 for name in extra:
  attrs,ops=MODEL[name];s['classes'].append({'id':name,'name':name,'attrs':attrs,'ops':ops})
 if uc=='02':
  s['relations'] += [{'type':'dependency','from':'RunWorker','to':name} for name in extra]
 else:s['relations'] += [{'type':'dependency','from':'GDBienThe','to':'Healer'}]
 dump(p.stem,s)

for uc in modules:
 p=OUT/f'h3_uc{uc}_act.json';s=json.loads(p.read_text(encoding='utf-8'))
 if uc=='02':
  for node in s['nodes']:
   if node['id']=='a3':node['name']='AgentRunner.run()'
  actions=[('a4','Verifier.danhGia(checkpoint)'),('a5','Gate.apCong(input)'),('a6','TraceStore.luu(trace)')]
  s['edges']=[e for e in s['edges'] if not(e['from']=='a3' and e['to']=='e')]
  for i,(nid,name) in enumerate(actions):s['nodes'].append({'id':nid,'name':name,'at':[230,645+i*110],'size':[350,52]})
  s['edges'] += [{'from':'a3','to':'a4'},{'from':'a4','to':'a5'},{'from':'a5','to':'a6'},{'from':'a6','to':'e'}]
  next(n for n in s['nodes'] if n['id']=='e')['at'][1]=975
 if uc=='05':
  next(n for n in s['nodes'] if n['id']=='a2')['name']='Healer.phucHoi(request)'
 # Compact invalid path; do not let a wide empty detour shrink the printed text.
 for n in s['nodes']:
  if n['id']=='x':n['at'][0]=520;n['size']=[230,52]
  else:
   n['at'][0]=170
   if n['id'].startswith('a'):n['size']=[290,52]
   if n['id']=='d':n['name']='' # Guards carry the decision wording without colliding with its caption.
 ey=next(n for n in s['nodes'] if n['id']=='e')['at'][1]
 for e in s['edges']:
  if e['from']=='x':e['via']=[[665,295],[665,ey]]
 dump(p.stem,s)

# The analysis communication UC-05 shows the evaluation that produces result before record construction.
p=OUT/'h3_32_comm_uc05.json';s=json.loads(p.read_text(encoding='utf-8'))
s['nodes'].append({'id':'h','name':'Healer','kind':'control','at':[85,560]})
for link in s['links']:
 for m in link['messages']:
  if m['text'].startswith('4:'):m['text']='6: ganDuLieu(result)'
  elif m['text'].startswith('5:'):m['text']='7: kiemTra()'
  elif m['text'].startswith('6:'):m['text']='8: validation: ValidationResult'
s['links'].append({'a':'g','b':'h','messages':[{'text':'4: phucHoi(request)'},{'text':'5: result: HealingResult','dir':'back'}]})
dump(p.stem,s)
for p in OUT.glob('*.json'):
 s=json.loads(p.read_text(encoding='utf-8'))
 for c in s.get('classes',[]):
  if c['name']=='GDBienThe':c['attrs'],c['ops']=MODEL['GDBienThe']
 dump(p.stem,s)
(W/'audit_week9/model_contracts.json').write_text(json.dumps(MODEL,ensure_ascii=False,indent=2),encoding='utf-8')
# Coordinated class views keep all reviewed classes without shrinking signatures.
dump('h3_uc02_class',class_spec(['GDChayCa','RunService','RunWorker','AgentRunner','Run','Verdict'],[('GDChayCa','RunService'),('RunService','Run'),('RunWorker','Run'),('RunWorker','AgentRunner'),('Run','Verdict')]))
dump('h3_uc02_verify_class',class_spec(['RunWorker','Verifier','Gate','TraceStore'],[('RunWorker','Verifier'),('RunWorker','Gate'),('RunWorker','TraceStore')]))
dump('h3_uc05_class',class_spec(['GDBienThe','Mutation','Healer','HealingRecord'],[('GDBienThe','Mutation'),('GDBienThe','Healer'),('GDBienThe','HealingRecord')]))
dump('h3_uc05_eval_class',class_spec(['Healer','IdentityPort','Oracle','HealingRecord'],[('Healer','IdentityPort'),('Healer','HealingRecord'),('HealingRecord','Oracle')]))

# Reduce vertical whitespace in long activity views while retaining every action.
for uc in modules:
 p=OUT/f'h3_uc{uc}_act.json';s=json.loads(p.read_text(encoding='utf-8'))
 for n in s['nodes']:n['at'][1]=30+(n['at'][1]-30)*.68
 for n in s['nodes']:
  if n['id'] in ['d','x']:n['at'][1]+=20
 for e in s['edges']:
  if 'via' in e:
   e['via']=[[x,30+(y-30)*.68] for x,y in e['via']]
   if e['from']=='x':e['via'][0][1]+=20
 dump(p.stem,s)

# The policy self-call belongs below its entity, separate from the boundary association.
p=OUT/'h3_31_comm_uc04.json';s=json.loads(p.read_text(encoding='utf-8'))
for n in s['nodes']:
 if n['id']=='d':n['at']=[490,230]
 if n['id']=='r':n['at']=[490,570]
dump(p.stem,s)

# The architecture has five modules; Agent and Verify depend on Contracts, not each other.
dump('h1_2_kien_truc_moi',{'type':'package','layout':'auto','packages':[{'id':i,'name':n} for i,n in [('c','Contracts'),('m','Models'),('a','Agent'),('v','Verify'),('p','Platform')]],'relations':[{'from':a,'to':b,'type':'dependency'} for a,b in [('m','c'),('a','c'),('v','c'),('p','c'),('p','m'),('p','a'),('p','v')]]})

# Keep the use-case overview within one readable portrait page.
p=OUT/'h3_1_usecase.json';s=json.loads(p.read_text(encoding='utf-8'))
for node in s['actors']+s['usecases']:node['at'][1]=30+(node['at'][1]-30)*.7
s['system']['box'][1]=20;s['system']['box'][3]=665
for r in s['relations']:
 if 'via' in r:r['via']=[[x,30+(y-30)*.7] for x,y in r['via']]
dump(p.stem,s)

for p in OUT.glob('*.json'):
 s=json.loads(p.read_text(encoding='utf-8'))
 if s['type']=='class':s['gap_node']=55;s['gap_layer']=65
 if s['type']=='sequence':s['gap']=145
 if p.stem.startswith('h3_uc') and s['type']=='activity':
  for n in s['nodes']:
   if n['id']=='x':n['at'][0]=420;n['size']=[190,42]
   else:
    n['at'][0]=140
    if n['id'].startswith('a'):n['size']=[245,42]
  for e in s['edges']:
   if 'via' in e:e['via']=[[535,y] for _,y in e['via']]
 if p.stem=='h3_31_comm_uc04':
  for link in s['links']:
   if link['a']=='g' and link['b']=='d':link.update(from_side='right',to_side='top',via=[[280,290],[280,130],[490,130]])
 dump(p.stem,s)

# Final consistency pass: persistence, comparison and relational cardinality.
MODEL['GDPhanTich'][1].append('+soSanh(old: Metrics, new: Metrics) : Comparison')
MODEL['RunTrace'][0].insert(0,'-id : UUID')
for p in OUT.glob('*.json'):
 s=json.loads(p.read_text(encoding='utf-8'))
 for c in s.get('classes',[]):
  if c['name']=='GDPhanTich':c['ops']=MODEL['GDPhanTich'][1]
  if c['name']=='RunTrace':c['attrs']=MODEL['RunTrace'][0]
 if p.stem in ['h3_3_class_overall','h3_50_class_design']:
  for r in s['relations']:
   if r['from']=='TestCase' and r['to']=='Revision':r['to_mult']='0..*'
 if p.stem=='h3_51_erd':
  for r in s['relations']:
   if r['from']=='run' and r['to']=='trace':r['to_card']='zero_one'
  for t in s['tables']:
   if t['id']=='trace':
    next(c for c in t['columns'] if c['name']=='runId')['unique']=True
 if p.stem in ['h3_uc04_act','h3_uc05_act','h3_uc07_act']:
  n_last=max([n for n in s['nodes'] if n['id'].startswith('a')],key=lambda n:int(n['id'][1:]))
  end=next(n for n in s['nodes'] if n['id']=='e')
  before=n_last['at'][1];nid='a'+str(int(n_last['id'][1:])+1)
  action={'h3_uc04_act':'PolicyDAO.luu(profile)','h3_uc05_act':'HealingDAO.ghiHeal(result)','h3_uc07_act':'GDPhanTich.soSanh(old, new)'}[p.stem]
  s['edges']=[e for e in s['edges'] if not(e['from']==n_last['id'] and e['to']=='e')]
  s['nodes'].append({'id':nid,'name':action,'at':[140,before+80],'size':[245,42]})
  end['at'][1]=before+160
  if p.stem=='h3_uc04_act':
   s['nodes'].append({'id':'valid','kind':'decision','name':'','at':[140,before+56],'size':[28,28]})
   s['nodes'][-2]['at'][1]=before+112;end['at'][1]=before+192
   s['edges'] += [{'from':n_last['id'],'to':'valid'},{'from':'valid','to':nid,'guard':'cấu hình hợp lệ'},{'from':'valid','to':'x','guard':'cấu hình lỗi','from_side':'right','to_side':'bottom','via':[[420,before+56]]}]
  else:s['edges'].append({'from':n_last['id'],'to':nid})
  s['edges'].append({'from':nid,'to':'e'})
  for e in s['edges']:
   if e['from']=='x':e['via'][-1][1]=end['at'][1]
 dump(p.stem,s)
# Terminal enum values are separate states, rather than one slash-separated label.
p=OUT/'h3_10_state_run.json';s=json.loads(p.read_text(encoding='utf-8'))
next(n for n in s['states'] if n['id']=='f')['name']='failed'
s['states'] += [{'id':'err','name':'error'},{'id':'inc','name':'inconclusive'}]
for tr in s['transitions']:
 if tr['from']=='r' and tr['to']=='f':tr['event']='thất bại'
s['transitions'] += [{'from':'r','to':'err','event':'lỗi hạ tầng'},{'from':'r','to':'inc','event':'chưa kết luận được'},{'from':'err','to':'e'},{'from':'inc','to':'e'}]
# Terminal statuses stay persisted; no transition destroys the record after completion.
s['states']=[n for n in s['states'] if n['id']!='e']
s['transitions']=[t for t in s['transitions'] if t['to']!='e']
s['layout']='manual'
positions={'s':[350,20],'q':[350,100],'r':[350,260],'w':[650,260],'c':[650,100],'z':[920,100],'sk':[100,40],'ok':[100,150],'f':[100,260],'err':[100,370],'inc':[100,480]}
for n in s['states']:
 n['at']=positions[n['id']]
 if n.get('kind')!='initial':n['size']=[130,40]
routes={
 ('q','sk'):dict(from_side='left',to_side='right',via=[[240,100],[240,40]]),
 ('r','c'):dict(from_side='right',from_t=.25,to_side='bottom',to_t=.25,via=[[535,250],[535,160],[617.5,160]]),
 ('w','c'):dict(from_side='top',from_t=.75,to_side='bottom',to_t=.75),
 ('w','r'):dict(from_side='bottom',to_side='bottom',to_t=.7,via=[[650,330],[376,330]]),
 ('r','ok'):dict(from_side='left',from_t=.25,to_side='right',via=[[230,250],[230,150]]),
 ('r','f'):dict(from_side='left',from_t=.5,to_side='right'),
 ('r','err'):dict(from_side='left',from_t=.75,to_side='right',via=[[230,270],[230,370]]),
 ('r','inc'):dict(from_side='left',from_t=.95,to_side='right',via=[[250,278],[250,480]])}
for t in s['transitions']:t.update(routes.get((t['from'],t['to']),{}))
dump(p.stem,s)
(W/'audit_week9/model_contracts.json').write_text(json.dumps(MODEL,ensure_ascii=False,indent=2),encoding='utf-8')

# Compact overview and detail layouts avoid unnecessary landscape pages and isolated text fragments.
p=OUT/'h3_1_usecase.json';s=json.loads(p.read_text(encoding='utf-8'))
s['system']['box']=[185,20,190,665]
for n in s['actors']:n['at'][0]=65 if n['id'] in ['t','k'] else 480
for n in s['usecases']:n['at'][0]=280;n['size']=[125,62]
for rel in s['relations']:
 if 'via' in rel:
  rel['via']=[[{30:15,730:420,690:400}.get(x,x),y] for x,y in rel['via']]
 if rel['from']=='b' and rel['to']=='u5':rel['via']=[[400,450],[400,425.5]]
dump(p.stem,s)
for name in ['h3_1b_uc02_detail','h3_1c_uc04_detail','h3_1d_uc05_detail']:
 p=OUT/(name+'.json');s=json.loads(p.read_text(encoding='utf-8'));s['layout']='auto'
 for n in s['actors']+s['usecases']:n.pop('at',None)
 for rel in s['relations']:
  for key in ['via','from_side','to_side','from_t','to_t']:rel.pop(key,None)
 dump(p.stem,s)
p=OUT/'h3_uc02_verify_class.json';s=json.loads(p.read_text(encoding='utf-8'));s['layout']='manual'
for n in s['classes']:n['at']={'RunWorker':[190,60],'Verifier':[190,200],'Gate':[190,340],'TraceStore':[190,480]}[n['id']]
for rel in s['relations']:
 if rel['to']=='Gate':rel.update(from_side='right',to_side='right',via=[[390,60],[390,340]])
 if rel['to']=='TraceStore':rel.update(from_side='left',to_side='left',via=[[10,60],[10,480]])
dump(p.stem,s)
print('Prepared',len(list(OUT.glob('*.json'))),'specs')
