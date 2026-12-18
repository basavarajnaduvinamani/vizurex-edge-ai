import csv, datetime as dt, json, pathlib, subprocess, sys

R=pathlib.Path(__file__).resolve().parent
ROOT=R.parents[2]
def cmd(args):return subprocess.check_output(args,cwd=ROOT,text=True)
branch=cmd(['git','branch','--show-current']).strip()
head=cmd(['git','rev-parse','HEAD']).strip()
main=cmd(['git','rev-parse','main']).strip()
diff=cmd(['git','diff','--name-only'])
staged=cmd(['git','diff','--cached','--name-only'])
status=cmd(['git','status','--porcelain','--untracked-files=all'])
(R/'git_status_end.txt').write_text(status)
raw=(R/'preflight.txt').read_bytes()
preflight=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
assert branch=='exp/2026-12-14-gpu-eval'
assert not diff and not staged
assert head in preflight and main in preflight
assert all(line.startswith('?? experiments/2026-12-14/') for line in status.splitlines())
with (R/'pip_freeze.txt').open('w') as f:subprocess.run([sys.executable,'-m','pip','freeze'],stdout=f,check=True)
end=dt.datetime.now(dt.timezone.utc)
anchor=dt.datetime.fromisoformat('2026-12-13T23:26:01+00:00')
observed=dt.datetime.fromisoformat('2026-12-13T23:26:16+00:00')
timing=dict(conservative_deadline_anchor_utc=anchor.isoformat(),first_explicit_clock_observation_utc=observed.isoformat(),exact_first_command_timestamp='unavailable; anchor is conservatively earlier',end_utc=end.isoformat(),total_minutes_from_conservative_anchor=(end-anchor).total_seconds()/60,measured_minutes_from_first_clock_observation=(end-observed).total_seconds()/60,limit_minutes=90,time_box_hit=(end-anchor).total_seconds()>=5400)
(R/'timing.json').write_text(json.dumps(timing,indent=2))
with (R/'timeline.txt').open('a') as f:f.write(end.isoformat()+' Finalization and report generation\n')
with (R/'summary_generation.log').open('w',encoding='utf-8') as f:subprocess.run([sys.executable,str(R/'summarize.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
rows=list(csv.DictReader((R/'summary.csv').open(newline='',encoding='utf-8')))
records=json.loads((R/'runs.json').read_text())
checks=json.loads((R/'xlsx_crosscheck.json').read_text())
completed=[r for r in records if r['status']=='ran']
assert len(checks)==len(completed)
assert all(all(r['matches_log'].values()) and r['matches_log'] for r in checks)
assert all(r.get('end_utc') for r in records if 'pid' in r)
assert all(r['image AUROC (%)'] and r['pixel AUROC (%)'] for r in rows if r['method']=='MuSc' and r['status']=='ran')
validation=dict(branch=branch,head=head,main=main,tracked_diff_empty=not diff,staged_diff_empty=not staged,completed_musc_categories=len(completed),workbook_checks=checks,baseline_source=str(ROOT/'docs/sprint/S2_RESULTS/per_seed.csv'),passed=True)
(R/'validation.json').write_text(json.dumps(validation,indent=2))
manifest=json.loads((R/'dataset_manifest.json').read_text())
facts=['| fact | number | source file |','| --- | --- | --- |']
for row in rows:
    if row['method']=='MuSc' and row['status']=='ran':
        cat=row['category']
        facts.extend([f"| MuSc {cat} image AUROC (%) | {row['image AUROC (%)']} | {row['log path']} |",f"| MuSc {cat} sampled peak total GPU MiB | {row['peak GPU MB']} | {R/'summary.csv'}; {ROOT/'artifacts/2026-12-14/p3/gpu_mem.csv'} |",f"| {cat} test images evaluated | {manifest['categories'][cat]['test_n']} | {R/'dataset_manifest.json'}; {row['log path']} |"])
facts.append(f"| Completed MuSc category evaluations | {len(completed)} | {R/'runs.json'} |")
for row in rows:
    if row['method']=='INP-Former' and row['status']=='ran':
        facts.append(f"| INP-Former {row['category']} image AUROC (%), explicit conversion from printed fractions | {row['image AUROC (%)']} | {R/'summary.csv'}; {R/'inp_printed_metrics.json'}; {row['log path']} |")
text='\n'.join(['# Resume facts: VisureX P3',end.date().isoformat(),'','\n'.join(facts),'','APM: Evaluated MuSc hardware feasibility across the completed MVTec categories listed in the facts table.','Pre-doc: Reproduced official MuSc inference and documented per-category image AUROC with dataset sizes and transductive evaluation limits.','SDE: No additional quantified SDE resume claim established by this experiment.','','Confidence intervals: not estimated; these are single-protocol smoke-test results. Minimum sample size for a comparative superiority claim was not established.','','Do not say: production-ready; real-screw validation; faster or better than k-NN; statistically superior; novel method; the retracted historical claims. Do not describe an uncompleted INP-Former evaluation as a successful reproduction.','','Interview questions and honest answers:','- What was measured? Official MuSc inference on the completed MVTec test categories, with printed metrics, process wall time and sampled GPU memory.','- Is this a fair comparison with k-NN? No. MuSc scores each test image against other test images, while the requested k-NN references use normal reference images. Preprocessing differs.','- What remains unverified? Real production lots, confidence intervals, deployment behavior, and any checkpoint test marked unsuccessful in the report.'])
text+='\n\nTiming caveat: known overlapping P2 jobs are recorded in concurrency.json. Do not claim isolated latency or exclusive per-model GPU allocation from shared samples.\n'
(R/'RESUME_FACTS_vizurex-edge-ai.md').write_text(text,encoding='utf-8')
status=cmd(['git','status','--porcelain','--untracked-files=all'])
(R/'git_status_end.txt').write_text(status)
assert all(line.startswith('?? experiments/2026-12-14/') for line in status.splitlines())
end=dt.datetime.now(dt.timezone.utc)
timing.update(end_utc=end.isoformat(),total_minutes_from_conservative_anchor=(end-anchor).total_seconds()/60,measured_minutes_from_first_clock_observation=(end-observed).total_seconds()/60,time_box_hit=(end-anchor).total_seconds()>=5400)
(R/'timing.json').write_text(json.dumps(timing,indent=2))
with (R/'timeline.txt').open('a') as f:f.write(end.isoformat()+' End; verification passed; final report write\n')
with (R/'summary_generation.log').open('w',encoding='utf-8') as f:subprocess.run([sys.executable,str(R/'summarize.py')],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
print(json.dumps({'timing':timing,'validation_passed':True,'summary':str(R/'summary.md')},indent=2))
