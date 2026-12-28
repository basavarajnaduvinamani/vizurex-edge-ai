"""Setup gate: real weights, official wrapper/FAISS parity and cached-path parity."""
import faulthandler
faulthandler.enable()
faulthandler.dump_traceback_later(60,repeat=True)
import argparse, ast, csv, hashlib, importlib.util, json, os, time
from pathlib import Path
import numpy as np
import torch
import faiss
import cv2
from threadpoolctl import threadpool_limits
import run_phaseA as R
import run_cached as C

def official_function(path,name):
    tree=ast.parse(path.read_text());node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns={'np':np,'cv2':cv2};exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),ns);return ns[name]

def main(a):
    torch.set_num_threads(4);torch.manual_seed(0);faiss.omp_set_num_threads(4);cv2.setNumThreads(4);threadpool_limits(4)
    out=R.EXP/'results/gates';out.mkdir(parents=True,exist_ok=True)
    if (out/'setup.json').exists():
        assert json.loads((out/'setup.json').read_text())['passed'];print('SETUP GATE ALREADY PASS');return
    split=json.loads((R.EXP/'splits/visa_split.json').read_text(encoding='utf-8'))
    train,_,test=R.load_visa(a.data_root,'candle',split,'tune');refs,cal=R.reference_and_calibration(train,8,0)
    print('GATE load model',flush=True)
    model=R.Backbone('dinov2_vits14',448,'last','hub',False,'cuda')
    print('GATE prefill',flush=True)
    directory=C.CACHE_ROOT/'candle'/hashlib.sha256(json.dumps(dict(backbone='dinov2_vits14',res=448,fp16=False,angles=R.rotation_angles(45),dual=False),sort_keys=True).encode()).hexdigest()[:12]
    tasks=[(it.path,ang) for it in train[:48] for ang in R.rotation_angles(45)]+[(it.path,0) for it in cal+test]
    meta=C.prefill(model,tasks,directory,16,0,False)
    cached=C.CachedBackbone(model,directory,'last')
    bank=R.build_bank(model,refs,R.rotation_angles(45),0,'cuda',0,False)
    cbank=R.build_bank(cached,refs,R.rotation_angles(45),0,'cuda',0,False)
    bank_difference=float((bank-cbank).abs().max());print('BANK max difference',bank_difference,flush=True)
    original,times,_,_=R.score_items(model,test,bank,True,False,0,torch.cuda.synchronize)
    accelerated,_,_,_=R.score_items(cached,test,cbank,True,False,0,torch.cuda.synchronize)
    maximum=float(np.max(np.abs(original-accelerated)))
    with (out/'candle_original_vs_cached.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['key','original','cached','absolute_difference'])
        w.writerows((it.key,float(x),float(y),float(abs(x-y))) for it,x,y in zip(test,original,accelerated))
    assert maximum<1e-5,('CACHE GATE FAIL; revert original path',maximum)
    spec=importlib.util.spec_from_file_location('official_ad_backbones',a.upstream/'src/backbones.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    official=module.DINOv2Wrapper.__new__(module.DINOv2Wrapper)
    official.model=model.model;official.device='cuda';official.smaller_edge_size=448;official.patch_size=14
    official.layers=None;official.transform=official._dino_transform()
    mean=official_function(a.upstream/'src/post_eval.py','mean_top1p')
    rotate=official_function(a.upstream/'src/utils.py','rotate_image')
    for angle in R.rotation_angles(45):
        rgb=R.read_rgb(refs[0].path);assert np.array_equal(rotate(rgb,angle),R.rotate_image(rgb,angle))
    index=faiss.IndexFlatL2(bank.shape[1]);index.add(bank.cpu().numpy())
    rows=[]
    for it,expected in zip(test[:10],original[:10]):
        rgb=R.read_rgb(it.path);x,grid=official.prepare_image(rgb);x0,grid0=model.prepare(rgb)
        assert grid==grid0 and torch.equal(x,x0)
        features=official.extract_features(x);np.random.seed(0)
        keep=official.compute_background_mask(features,grid,threshold=10,masking_type=True)
        assert np.array_equal(keep,R.background_mask(features,grid))
        full=np.zeros(len(features));query=features[keep].copy();faiss.normalize_L2(query)
        if keep.any():full[keep]=index.search(query,1)[0][:,0]/2
        score=float(mean(full));difference=abs(score-float(expected))
        rows.append(dict(key=it.key,official_faiss_score=score,runner_gpu_score=float(expected),absolute_difference=difference))
        assert difference<1e-5,('OFFICIAL FAISS GATE FAIL',rows[-1])
    result=dict(passed=True,candle_t_n=len(test),cached_max_abs_score_difference=maximum,
        bank_max_abs_element_difference=bank_difference,official_faiss_n=10,official_faiss_max_abs_score_difference=max(r['absolute_difference'] for r in rows),
        official_rows=rows,bar=1e-5,cache=meta,scope='Correctness gate only; no report H images opened; shared exact official weights, independent official wrapper and FAISS scoring',
        completed_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))
    C.save_json(out/'setup.json',result);print(json.dumps(result,indent=2),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);main(p.parse_args())
