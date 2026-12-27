"""Isolated CPU ONNX parity: deliberately imports no PyTorch/CUDA libraries."""
import json
import math
from pathlib import Path
import sys
import numpy as np
import onnxruntime as ort
from threadpoolctl import threadpool_limits

out=Path(sys.argv[1]);request=json.loads(Path(sys.argv[2]).read_text())
bank=np.fromfile(out/'bank.bin',dtype='<f4').reshape(-1,384)
options=ort.SessionOptions();options.intra_op_num_threads=4;options.inter_op_num_threads=1
session=ort.InferenceSession(str(out/'encoder.onnx'),sess_options=options,providers=['CPUExecutionProvider'])

def score(path):
    print('ORT_RUN',Path(path).name,flush=True)
    q=session.run(None,{'images':np.load(path)})[0].reshape(-1,384)
    q=q/np.maximum(np.linalg.norm(q,axis=1,keepdims=True),1e-12)
    best=np.full(len(q),np.inf,dtype=np.float32)
    with threadpool_limits(limits=4):
        qn=np.square(q).sum(1,keepdims=True)
        for start in range(0,len(bank),2048):
            b=bank[start:start+2048]
            values=qn+np.square(b).sum(1)-2*(q@b.T)
            best=np.minimum(best,values.min(1))
    patch=np.maximum(best,0)/2
    return float(np.sort(patch)[-max(1,math.ceil(.01*len(patch))):].mean())

rows=[]
for item in request['samples']:
    value=score(item['input']);served=score(item['served_input'])
    row={k:item[k] for k in ('sample','source','recorded_score')}
    row.update(onnx_score=value,abs_diff=abs(value-item['recorded_score']),
        passed=abs(value-item['recorded_score'])<=.001,
        served_webp_score=served,served_webp_abs_diff=abs(served-item['recorded_score']))
    rows.append(row);print(json.dumps(row),flush=True)
record=dict(rows=rows,all_pass=all(r['passed'] for r in rows),tolerance=.001,
    scope='ONNX Runtime CPU on original PNG tensors versus recorded GPU Python scores; not browser parity',
    served_diagnostic='Lossy WebP inputs use Pillow/torchvision resize; browser Canvas can also differ.',
    versions=request['versions'],execution_commit=request['execution_commit'],command=request['command'],
    runtime_process='isolated NumPy/ONNX Runtime process, no PyTorch/CUDA import')
(out/'parity.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
