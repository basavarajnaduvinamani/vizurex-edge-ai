"""Display encoding only, using the working system Pillow codec."""
import json
from pathlib import Path
import sys
from PIL import Image
source,target=map(Path,sys.argv[1:3])
with Image.open(source) as image:
    image=image.convert('RGB')
    for side in ((int(sys.argv[3]),) if len(sys.argv)>3 else (960,768,640,512)):
        resized=image.copy();resized.thumbnail((side,side),Image.Resampling.LANCZOS)
        for quality in ((80,) if len(sys.argv)>3 else (80,70,60,50)):
            resized.save(target,'WEBP',quality=quality)
            if target.stat().st_size<=120000:
                print(json.dumps(dict(width=resized.width,height=resized.height,bytes=target.stat().st_size,quality=quality)))
                raise SystemExit(0)
raise RuntimeError('WebP size exceeds120KB')
