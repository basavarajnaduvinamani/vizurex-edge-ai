import argparse, datetime as dt, json, os, pathlib, subprocess, time

def now(): return dt.datetime.now(dt.timezone.utc).isoformat()

def run(command, cwd, log, cap_seconds):
    log = pathlib.Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    if log.exists(): raise FileExistsError(log)
    start = now()
    t = time.monotonic()
    env = os.environ.copy()
    env.update(PYTHONUNBUFFERED='1', TORCH_HOME=r'C:\visurex-ext\torch-cache', TORCH_FORCE_WEIGHTS_ONLY_LOAD='1', PIP_CACHE_DIR=r'C:\visurex-ext\pip-cache')
    with log.open('w', encoding='utf-8') as f:
        p = subprocess.Popen(command, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, env=env)
        status = dict(command=command, cwd=str(cwd), pid=p.pid, start_utc=start, cap_seconds=cap_seconds)
        status_path = pathlib.Path(str(log)+'.status.json')
        status_path.write_text(json.dumps(status, indent=2))
        try:
            p.wait(timeout=max(1, cap_seconds))
            status['capped'] = False
        except subprocess.TimeoutExpired:
            subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'], stdout=f, stderr=subprocess.STDOUT)
            p.wait()
            status['capped'] = True
        status.update(end_utc=now(), wall_s=time.monotonic()-t, returncode=p.returncode)
        status_path.write_text(json.dumps(status, indent=2))
    return status

if __name__ == '__main__':
    a=argparse.ArgumentParser()
    a.add_argument('--cap-seconds', type=float, required=True)
    a.add_argument('--cwd', required=True)
    a.add_argument('--log', required=True)
    a.add_argument('command', nargs=argparse.REMAINDER)
    x=a.parse_args()
    print(json.dumps(run(x.command[1:] if x.command[0]=='--' else x.command,x.cwd,x.log,x.cap_seconds)))
