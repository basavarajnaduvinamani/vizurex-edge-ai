import csv,json,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];EXP=Path(__file__).parent;OUT=ROOT/'artifacts/2026-12-14/p2'
cats=['screw','metal_nut','bottle'];methods=['dinov2_vits14','dinov2_vits14_masked'];seeds=[0,1,2]
baseline=ROOT/'docs/sprint/S2_RESULTS/per_seed.csv';oldmasked=ROOT/'docs/results/FEWSHOT_2026-10-30/masked/results.json'
rows=[];cost=[];new=[]
metrics=['image_auroc','defect_recall','false_alarm_rate','pixel_auroc','pixel_aupro']
for r in csv.DictReader(baseline.open()):
    if r['category'] in cats and r['method']=='dinov2_vits14' and r['k']=='8' and int(r['seed']) in seeds:
        row={**r,'seed':int(r['seed']),'resize/crop':'256/224','source':str(baseline.relative_to(ROOT)),'origin':'existing','memory_bank_patches':'not found'}
        for key in metrics:row[key]=float(row[key])
        rows.append(row)
if oldmasked.exists():
    o=json.loads(oldmasked.read_text())
    for r in o['runs']:
        if r['category']=='bottle' and str(r['k'])=='8' and r['method']=='dinov2_vits14_masked' and r['seed'] in seeds:
            rows.append({**r,'resize/crop':str(o['resize'])+'/'+str(o['imagesize']),'source':str(oldmasked.relative_to(ROOT)),'origin':'existing'})
for path in sorted(OUT.glob('*/*/results.json')):
    o=json.loads(path.read_text());source=str(path.relative_to(ROOT));tag=path.parent.parent.name;cat=path.parent.name;res=str(o['resize'])+'/'+str(o['imagesize'])
    for r in o.get('runs',[]):
        if str(r['k'])=='8' and r['seed'] in seeds:
            row={**r,'resize/crop':res,'source':source,'origin':'new'};rows.append(row);new.append(row)
    statuspath=OUT/f'logs/{tag}_{cat}.status.json';status=json.loads(statuspath.read_text()) if statuspath.exists() else {}
    for t in o.get('timings',[]):
        cost.append({'category':cat,'resize/crop':res,**{k:t.get(k,'not found') for k in ['embed_ms_median','embed_ms_p95','images_embedded','embed_seconds_total']},'category_wall_seconds':o.get('category_wall_seconds',{}).get(cat,'not found'),'run_capped_wall_seconds':status.get('wall_seconds','not found'),'source':source,'timing_status':'contaminated (P3 running in parallel)'})
def mean(rs,key):
    return statistics.mean(r[key] for r in rs) if len(rs)==3 and {r['seed'] for r in rs}==set(seeds) and all(isinstance(r.get(key),(int,float)) for r in rs) else 'incomplete'
summary=[]
for origin in ['existing','new']:
  for cat in cats:
    for method in methods:
      for res in (['256/224'] if origin=='existing' else ['256/224','512/448']):
        rs=[r for r in rows if (r['origin'],r['category'],r['method'],r['resize/crop'])==(origin,cat,method,res)]
        if origin=='existing' and not rs:continue
        old=[r for r in rows if r['origin']=='existing' and r['category']==cat and r['method']=='dinov2_vits14'];m=mean(rs,'image_auroc');oldm=mean(old,'image_auroc')
        summary.append({'category':cat,'method':method,'resize/crop':res,'origin':origin,'mean_image_auroc':m,'mean_defect_recall':mean(rs,'defect_recall'),'mean_false_alarm_rate':mean(rs,'false_alarm_rate'),'mean_pixel_aupro':mean(rs,'pixel_aupro'),'delta_vs_existing':m-oldm if isinstance(m,(int,float)) and isinstance(oldm,(int,float)) else 'incomplete','source_paths':'; '.join(sorted({r['source'] for r in rs})) or 'not run'})
repro=[]
for seed in seeds:
    old=next(r for r in rows if r['origin']=='existing' and r['category']=='screw' and r['seed']==seed and r['method']=='dinov2_vits14')
    nr=next((r for r in new if r['category']=='screw' and r['seed']==seed and r['method']=='dinov2_vits14' and r['resize/crop']=='256/224'),None)
    repro.append({'seed':seed,'existing':old['image_auroc'],'new':nr['image_auroc'] if nr else 'not run','abs_diff':abs(nr['image_auroc']-old['image_auroc']) if nr else 'not run','source_paths':old['source']+'; '+(nr['source'] if nr else 'not run')})
def table(data,keys):
    return '\n'.join(['| '+' | '.join(keys)+' |','| '+' | '.join(['---']*len(keys))+' |']+['| '+' | '.join(str(r.get(k,'not found')) for k in keys)+' |' for r in data])
lines=[]
if any(isinstance(r['abs_diff'],float) and r['abs_diff']>1e-4 for r in repro):lines.append('224 REPRODUCTION MISMATCH')
lines+=['# P2 resolution and masking comparison','','## Reproduction check',table(repro,['seed','existing','new','abs_diff','source_paths']),'','## Table 1 per seed',table(rows,['category','method','resize/crop','origin','seed',*metrics,'memory_bank_patches','source']),'','## Table 2 means',table(summary,['category','method','resize/crop','origin','mean_image_auroc','mean_defect_recall','mean_false_alarm_rate','mean_pixel_aupro','delta_vs_existing','source_paths']),'','## Table 3 cost',table(cost,['category','resize/crop','embed_ms_median','embed_ms_p95','images_embedded','embed_seconds_total','category_wall_seconds','run_capped_wall_seconds','timing_status','source']),'','## Macro means']
for method in methods:
  for res in ['256/224','512/448']:
    rs=[r for r in new if r['method']==method and r['resize/crop']==res]
    complete=len(rs)==9 and {(r['category'],r['seed']) for r in rs}=={(cat,s) for cat in cats for s in seeds}
    lines.append(method+' '+res+': '+str(statistics.mean(r['image_auroc'] for r in rs) if complete else 'incomplete'))
lines+=['','## Run statuses']
statuses=[]
for p in sorted((OUT/'logs').glob('*.status.json')):
    s=json.loads(p.read_text());statuses.append({'run':p.name.removesuffix('.status.json'),'exit_code':s['exit_code'],'wall_seconds':s['wall_seconds'],'killed_at_cap':s['killed_at_cap'],'source':str(p.relative_to(ROOT))})
lines.append(table(statuses,['run','exit_code','wall_seconds','killed_at_cap','source']))
lines+=['','## Not run']
for tag,cat in [('r224','screw'),('r448','screw'),('r448','metal_nut'),('r448','bottle'),('r224','metal_nut'),('r224','bottle')]:
    for method in methods:
        for seed in seeds:
            if not any(r['category']==cat and r['method']==method and r['seed']==seed and r['resize/crop']==('256/224' if tag=='r224' else '512/448') for r in new):lines.append(f'{tag}/{cat}/{method}/seed{seed}: not run (missing result; see invocation status and stop rule).')
lines+=['','Repo masking = first-principal-component foreground mask (ForegroundMask in src/visurex_fewshot/detector.py), a simplification of AnomalyDINO; no rotation augmentation; so this is not a reproduction of AnomalyDINO\'s published 98.0 at 8 shots. 3 categories x 3 seeds only. CPU timings, 4 threads. MVTec only, not the real screws.']
for path in [EXP/'comparison.md',EXP/'comparison.csv']:
    if path.exists():raise FileExistsError('Refusing to overwrite '+str(path))
(EXP/'comparison.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
with (EXP/'comparison.csv').open('x',newline='',encoding='utf-8') as f:
    keys=['category','method','resize/crop','origin','seed',*metrics,'memory_bank_patches','source'];w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(rows)
print('Comparison written; new rows:',len(new))
