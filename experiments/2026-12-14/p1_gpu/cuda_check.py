import json, sys
from pathlib import Path
import torch
out = Path(__file__).parent / 'cuda_check.json'
assert not out.exists()
torch.manual_seed(0)
torch.backends.cuda.matmul.allow_tf32 = False
a, b = torch.randn(2048, 2048), torch.randn(2048, 2048)
r = {'torch':torch.__version__, 'cuda':torch.version.cuda, 'cudnn':torch.backends.cudnn.version(), 'available':torch.cuda.is_available()}
try:
    r.update(device=torch.cuda.get_device_name(0), compute_capability=list(torch.cuda.get_device_capability(0)), total_memory_MB=torch.cuda.get_device_properties(0).total_memory/1024**2)
    r['max_abs_diff'] = ((a@b)-(a.cuda()@b.cuda()).cpu()).abs().max().item()
    try:
        z=a.cuda().half()@b.cuda().half(); torch.cuda.synchronize(); r['float16_matmul_ran']=True
    except Exception as e: r.update(float16_matmul_ran=False, float16_error=str(e).splitlines()[0])
    r['passed']=r['available'] and '1650' in r['device'] and r['max_abs_diff']<1e-2
except Exception as e: r.update(passed=False,error=str(e).splitlines()[0])
out.write_text(json.dumps(r,indent=2),encoding='utf-8')
print(json.dumps(r)); sys.exit(0 if r['passed'] else 1)
