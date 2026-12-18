import argparse, datetime, json, os, subprocess, sys, threading, time
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('--cap-seconds',type=float,required=True)
p.add_argument('--log',type=Path,required=True)
p.add_argument('--status',type=Path,required=True)
p.add_argument('command',nargs=argparse.REMAINDER)
a=p.parse_args(); command=a.command[1:] if a.command[:1]==['--'] else a.command
if not command: p.error('missing command')
if a.log.exists() or a.status.exists(): raise FileExistsError('Refusing to overwrite log or status')
a.log.parent.mkdir(parents=True,exist_ok=True); a.status.parent.mkdir(parents=True,exist_ok=True)
start=datetime.datetime.now(datetime.timezone.utc).isoformat(); begin=time.monotonic(); killed=False
with a.log.open('x',encoding='utf-8') as log:
    proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env=os.environ.copy())
    def pump():
        for line in proc.stdout:
            log.write(line);log.flush();sys.stdout.write(line);sys.stdout.flush()
    reader=threading.Thread(target=pump,daemon=True);reader.start()
    while proc.poll() is None:
        if time.monotonic()-begin>a.cap_seconds:
            killed=True
            subprocess.run(['taskkill','/T','/F','/PID',str(proc.pid)],stdout=log,stderr=log)
            break
        time.sleep(.25)
    code=proc.wait();reader.join(timeout=10)
record={'command':command,'start':start,'end':datetime.datetime.now(datetime.timezone.utc).isoformat(),'wall_seconds':time.monotonic()-begin,'exit_code':code,'killed_at_cap':killed}
with a.status.open('x',encoding='utf-8') as f: json.dump(record,f,indent=2)
print(json.dumps(record),flush=True)
sys.exit(124 if killed else code)
