import ast, csv, datetime as dt, json, math, pathlib, re, subprocess
from decimal import Decimal

R=pathlib.Path(__file__).resolve().parent
ROOT=R.parents[2]
A=ROOT/'artifacts/2026-12-14/p3'
def read(p): return p.read_text(encoding='utf-8-sig', errors='replace') if p.exists() else 'not run (file unavailable)'
def mdtable(rows, cols):
    return '\n'.join(['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']+['| '+' | '.join(str(r.get(c,'not run (not printed)')).replace('|','/') for c in cols)+' |' for r in rows])

gpu=[]
for line in read(A/'gpu_mem.csv').splitlines():
    try:
        parts=line.split(',')
        t=dt.datetime.strptime(parts[0].strip(),'%Y/%m/%d %H:%M:%S.%f').replace(tzinfo=dt.timezone(dt.timedelta(hours=5,minutes=30))).astimezone(dt.timezone.utc)
        gpu.append((t,re.search(r'\d+',parts[1]).group()))
    except (ValueError,IndexError,AttributeError): pass

records=json.loads(read(R/'runs.json')) if (R/'runs.json').exists() else []
rows=[]
xlsx_checks=[]
for rec in records:
    text=read(pathlib.Path(rec['log'])) if 'log' in rec else ''
    missing=rec['status'] if rec['status']!='ran' else 'not run (not printed)'
    row={'method':'MuSc','backbone':rec.get('backbone',missing),'img size':rec.get('img_size',missing),'batch':rec.get('batch',missing),'category':rec['category'],'status':rec['status'],'config':rec.get('config',''),'log path':rec.get('log',missing)}
    for col in ['image AUROC (%)','image F1 (%)','image AP (%)','pixel AUROC (%)','AUPRO (%)','ms/image as printed','peak GPU MB','wall s']: row[col]=missing
    image=re.search(r'image-level, auroc:([^,\r\n]+), f1:([^,\r\n]+), ap:([^\r\n]+)',text)
    pixel=re.search(r'pixel-level, auroc:([^,\r\n]+), f1:([^,\r\n]+), ap:([^,\r\n]+), aupro:([^\r\n]+)',text)
    if image:
        row.update(zip(['image AUROC (%)','image F1 (%)','image AP (%)'],image.groups()))
    if pixel:
        row.update(zip(['pixel AUROC (%)','AUPRO (%)'],[pixel[1],pixel[4]]))
    timing=re.search(r'^MuSc: ([^\r\n]+)ms per image',text,re.M)
    if timing: row['ms/image as printed']=timing[1]
    if 'wall_s' in rec: row['wall s']=str(rec['wall_s'])
    if 'end_utc' in rec:
        start,end=map(dt.datetime.fromisoformat,[rec['start_utc'],rec['end_utc']])
        values=[v for t,v in gpu if start<=t<=end]
        row['peak GPU MB']=max(values,key=int) if values else 'not run (no GPU samples in window)'
    if 'output_dir' in rec:
        for p in pathlib.Path(rec['output_dir']).rglob('results.xlsx'):
            from openpyxl import load_workbook
            wb=load_workbook(p,read_only=True,data_only=True)
            vals=list(wb.active.values)
            checks={}
            if len(vals)>1 and vals[1][0]==rec['category'] and image and pixel:
                for key,index in [('image AUROC (%)',5),('image F1 (%)',6),('image AP (%)',7),('pixel AUROC (%)',1),('AUPRO (%)',4)]:
                    checks[key]=math.isclose(float(row[key]),float(vals[1][index]),rel_tol=1e-12,abs_tol=1e-12)
                if not all(checks.values()): raise AssertionError('Log/workbook mismatch: '+str(p))
            xlsx_checks.append({'path':str(p),'rows':vals,'matches_log':checks})
            wb.close()
    rows.append(row)

b=json.loads(read(R/'stage_b.json')) if (R/'stage_b.json').exists() else {'status':'not run (pending time eligibility)'}
inp_raw={}
inp_source=pathlib.Path(r'C:\visurex-ext\INP-Former\INP_Former_Few_Shot_3cat.py')
protocol={}
if inp_source.exists():
    for node in ast.walk(ast.parse(inp_source.read_text())):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='add_argument' and node.args:
            if isinstance(node.args[0],ast.Constant):
                for kw in node.keywords:
                    if kw.arg=='default':
                        try:protocol[node.args[0].value]=ast.literal_eval(kw.value)
                        except (ValueError,TypeError):pass
    (R/'inp_protocol.json').write_text(json.dumps({'source':str(inp_source),'defaults':protocol,'command':b.get('run',{}).get('command')},indent=2))
for cat in ['bottle','metal_nut','screw']:
    missing='not run (not printed)' if b['status']=='ran' else b['status']
    row={c:missing for c in ['backbone','img size','batch','image AUROC (%)','image F1 (%)','image AP (%)','pixel AUROC (%)','AUPRO (%)','ms/image as printed','peak GPU MB','wall s','log path']}
    row.update(method='INP-Former',category=cat,status=missing,config='checkpoint')
    if 'log' in b: row['log path']=b['log']
    if 'run' in b:
        argv=b['run']['command']
        row.update(backbone=protocol.get('--encoder',missing),batch=argv[argv.index('--batch_size')+1],**{'img size':str(protocol.get('--input_size',missing))+' / crop '+str(protocol.get('--crop_size',missing)),'wall s':str(b['run']['wall_s'])})
        start,end=map(dt.datetime.fromisoformat,[b['run']['start_utc'],b['run']['end_utc']])
        values=[v for t,v in gpu if start<=t<=end]
        row['peak GPU MB']=max(values,key=int) if values else 'not run (no GPU samples in window)'
        text=read(pathlib.Path(b['log']))
        pattern=re.escape(cat)+r': I-Auroc:([\d.]+), I-AP:([\d.]+), I-F1:([\d.]+), P-AUROC:([\d.]+), P-AP:([\d.]+), P-F1:([\d.]+), P-AUPRO:([\d.]+)'
        match=re.search(pattern,text)
        if match:
            keys=['image AUROC (%)','image AP (%)','image F1 (%)','pixel AUROC (%)','pixel AP (%)','pixel F1 (%)','AUPRO (%)']
            inp_raw[cat]=dict(zip(keys,match.groups()))
            for key,value in inp_raw[cat].items():
                if key in row:row[key]=str(Decimal(value).scaleb(2))
            row['status']='ran'
    rows.append(row)
(R/'inp_printed_metrics.json').write_text(json.dumps({'source':b.get('log'),'printed_scale':'0-1','percent_conversion':'Decimal(printed value) * 100; no extra precision recovered','categories':inp_raw},indent=2))

cols=['method','backbone','img size','batch','category','image AUROC (%)','image F1 (%)','image AP (%)','pixel AUROC (%)','AUPRO (%)','ms/image as printed','peak GPU MB','wall s','log path','status','config']
with (R/'summary.csv').open('w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,cols);w.writeheader();w.writerows(rows)
(R/'xlsx_crosscheck.json').write_text(json.dumps(xlsx_checks,indent=2))

ref=ROOT/'docs/sprint/S2_RESULTS/per_seed.csv'
refs=[]
with ref.open(newline='') as f:
    for r in csv.DictReader(f):
        if r['method']=='dinov2_vits14' and r['k']=='8' and r['category'] in ['bottle','metal_nut','screw']:
            refs.append({'method':r['method'],'img size':'224','category':r['category'],'k':r['k'],'seed':r['seed'],'image AUROC (0-1)':r['image_auroc'],'source':str(ref)})
p2=ROOT/'experiments/2026-12-14/p2_res448/comparison.csv'
p2text=read(p2)
if p2.exists():
    with p2.open(newline='') as f:
        p2rows=[r for r in csv.DictReader(f) if r.get('resize/crop','').endswith('/448') and r.get('method')=='dinov2_vits14' and r.get('category') in ['bottle','metal_nut','screw']]
    (R/'p2_reference_rows.json').write_text(json.dumps(p2rows,indent=2))
    p2view=[{'method':r['method'],'resize/crop':r['resize/crop'],'category':r['category'],'seed':r['seed'],'image AUROC (0-1)':r['image_auroc'],'source':str(p2)} for r in p2rows]
    p2text=mdtable(p2view,list(p2view[0])) if p2view else 'not run (no matching unmasked resolution rows): '+str(p2)
else: p2text='not run (P2 comparison.csv absent): '+str(p2)
with (R/'reference_rows.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,list(refs[0]));w.writeheader();w.writerows(refs)

env=read(R/'environment.json')
freeze={}
for l in read(R/'pip_freeze.txt').splitlines():
    if '==' in l:
        k,v=l.split('==',1);freeze[k.lower().replace('_','-')]=v
deviations=[]
for l in read(R/'musc_requirements.txt').splitlines():
    if '==' in l:
        k,v=l.split('==',1); actual=freeze.get(k.lower().replace('_','-'),'missing')
        if actual!=v: deviations.append(f'{k}: official {v}; installed {actual}')
deviations+=['Python and torch/torchvision versions intentionally differ from the upstream environment; see environment.json and pip_freeze.txt.','All installed versions, including transitive dependencies: '+str(R/'pip_freeze.txt'),read(R/'deviations.txt')]
if (R/'inp_requirements.txt').exists():
    for line in read(R/'inp_requirements.txt').splitlines():
        line=line.split('#',1)[0].strip()
        if '==' in line:
            k,v=line.split('==',1);actual=freeze.get(k.lower().replace('_','-'),'not installed')
            if actual!=v:deviations.append(f'INP-Former {k}: official {v}; installed {actual}. Source: '+str(R/'inp_requirements.txt'))
status=[]
for m in ['MuSc','INP-Former']:
    rr=[r for r in records if r['method']==m]
    if m=='INP-Former': s='not run (evaluation '+b['status']+')' if b['status'].startswith('failed:') else b['status']
    elif any(r['status'].startswith('did not fit') for r in rr):s='did not fit'
    elif any(r['status']=='ran' for r in rr):
        cfg=rr[-1].get('config','C0');s='ran' if cfg=='C0' else 'ran with fallback '+cfg
        if any(r['status']!='ran' for r in rr):s+=' (see category attempts and failures)'
    else:s='not run (no completed category; see failures)'
    status.append(m+': '+s)
caveat="MuSc is zero-shot and uses no reference images; it scores each test image against the other test images of the same category, so scores depend on batch composition (MVTec test sets are mostly defective; a real lot is mostly good). INP-Former used the authors' released 4-shot checkpoint (shots chosen by the authors, trained multi-class on all 15 categories), not our k=8 references. Preprocessing differs from our pipeline. Not a like-for-like comparison with our DINOv2 k=8 rows. MVTec only, not the real screws."
timing=json.loads(read(R/'timing.json')) if (R/'timing.json').exists() else {'status':'in progress'}
report='\n\n'.join(['# P3 smoke test','## A. Timeline',read(R/'timeline.txt'),'Timing record: '+str(R/'timing.json')+'\n```json\n'+json.dumps(timing,indent=2)+'\n```','## B. Environment','```json\n'+env+'\n```','MuSc HEAD: '+read(R/'musc_head.txt')+' Source: '+str(R/'musc_head.txt'),'INP-Former: '+json.dumps(b,indent=2),'Deviations:\n'+'\n'.join('- '+d for d in deviations),'Code edits: '+read(R/'code_edits.txt'),'## C. Results',mdtable(rows,cols),'Metrics copied from logs as printed; xlsx cells separately extracted and checked against logs in '+str(R/'xlsx_crosscheck.json')+'. GPU memory is sampled total GPU memory during each process window, not exclusive model allocation. Printed MuSc timing excludes backbone initialization and metric computation; process wall time includes them. Each MuSc category is a single run; confidence intervals were not estimated. Minimum sample size for a superiority claim was not established; this smoke test makes no such claim. No winner is declared.','Available dataset counts (not a claim that every method evaluated them): '+str(R/'dataset_manifest.json')+'\n```json\n'+read(R/'dataset_manifest.json')+'\n```','## D. Reference rows',mdtable(refs,list(refs[0])),p2text,'## E. Method status','\n'.join(status),'## F. Caveats',caveat,'Applicability of the requested caveat: '+('Stage B was not successfully evaluated; the checkpoint sentence above describes the specified protocol, not a completed result.' if b['status']!='ran' else 'See Stage B status.'),'Existing tracked files were not edited. Final Git status: '+str(R/'git_status_end.txt')])
notes='The requested peak GPU MB column contains nvidia-smi MiB values verbatim; no unit conversion was applied. INP-Former wall time and GPU peak, when available, cover its shared checkpoint-test invocation, not individual categories. INP-Former prints metrics on the 0-1 scale (see official utils.py); percentages above are explicitly Decimal(printed value) * 100. Raw printed values and conversion provenance: '+str(R/'inp_printed_metrics.json')+'. Model defaults and command provenance: '+str(R/'inp_protocol.json')+'.'
report=report.replace('## D. Reference rows',notes+'\n\n## D. Reference rows')
overlaps=[]
run_windows=[r for r in records if 'start_utc' in r]
if 'run' in b:run_windows.append(dict(method='INP-Former',category='shared checkpoint invocation',**b['run']))
for p in (ROOT/'artifacts/2026-12-14/p2/logs').glob('*.status.json'):
    ps=json.loads(p.read_text())
    if not ps.get('start') or not ps.get('end'):continue
    pstart,pend=map(dt.datetime.fromisoformat,[ps['start'],ps['end']])
    for s in run_windows:
        start,end=map(dt.datetime.fromisoformat,[s['start_utc'],s['end_utc']])
        if start<pend and pstart<end:
            overlaps.append({'method':s['method'],'category':s['category'],'overlapping P2 window':p.name,'P2 start UTC':ps['start'],'P2 end UTC':ps['end'],'source':str(p)})
(R/'concurrency.json').write_text(json.dumps(overlaps,indent=2))
if overlaps:
    report+='\n\nAdditional caveat: separate P2 jobs overlapped the following MuSc runs. Their printed timings, process wall times and total-GPU memory samples are contaminated by concurrent work and must not be interpreted as isolated model benchmarks. No P2 overlap was found for other recorded run windows; that does not establish isolation from all possible work. Source: '+str(R/'concurrency.json')+'\n\n'+mdtable(overlaps,list(overlaps[0]))
windows=[]
for p in sorted((A/'logs').glob('*.status.json')):
    s=json.loads(p.read_text())
    windows.append({'step':p.name.removesuffix('.log.status.json'),'start UTC':s['start_utc'],'end UTC':s.get('end_utc','in progress'),'wall s':s.get('wall_s','in progress'),'exit':s.get('returncode','in progress'),'source':str(p)})
windows.sort(key=lambda r:r['start UTC'])
if windows:
    with (R/'timeline_windows.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,list(windows[0]));w.writeheader();w.writerows(windows)
    report=report.replace('## B. Environment','Recorded subprocess windows (including failed import and retry):\n\n'+mdtable(windows,list(windows[0]))+'\n\nInitial torch-install exact start/end timestamps were not captured; environment-ready time is recorded above.\n\n## B. Environment')
report+='\n\nOfficial sources verified: [MuSc](https://github.com/xrli-U/MuSc), [INP-Former](https://github.com/luow23/INP-Former). Saved upstream README and requirements files are in this report directory.\n'
(R/'summary.md').write_text(report,encoding='utf-8')
print(report)
