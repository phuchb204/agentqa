from pathlib import Path
import subprocess,sys,json,concurrent.futures,time,os,hashlib
sys.stdout.reconfigure(encoding='utf-8')
W=Path(__file__).resolve().parent
TOOL=Path('C:/Users/HoangPhuc/.config/opencode/skills/vp-uml-diagrams/scripts/vpdraw.py')
OUT=W/'diagrams/week9';OUT.mkdir(exist_ok=True)
def render(p):
    dst=OUT/p.stem
    t=time.time()
    try:
        r=subprocess.run([sys.executable,str(TOOL),str(p),str(dst),'--png','--svg','--strict','--quality-json',str(dst)+'.quality.json','--resolved-spec',str(dst)+'.layout.json'],capture_output=True,encoding='utf-8',errors='replace',timeout=150,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
        log=r.stdout+r.stderr;(OUT/(p.stem+'.render.log')).write_text(log,encoding='utf-8')
        if r.returncode==0:(OUT/(p.stem+'.source.sha256')).write_text(hashlib.sha256(p.read_bytes()).hexdigest(),encoding='ascii')
        return {'name':p.stem,'exit':r.returncode,'seconds':round(time.time()-t,2),'log':log[-4000:]}
    except subprocess.TimeoutExpired:
        return {'name':p.stem,'exit':-1,'log':'timeout'}
ps=[Path(x) for x in sys.argv[1:]] if len(sys.argv)>1 else sorted((W/'diagrams/vp_spec_week9').glob('*.json'))
result=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for r in pool.map(render,ps):
        result.append(r);print(r['name'],r['exit'],flush=True)
        if r['exit']:print(r['log'],flush=True)
(OUT/'render_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
