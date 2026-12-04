import concurrent.futures,hashlib,json,os,re,shutil,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
work=Path(os.environ['STUDY_WORK']).resolve();work.mkdir(parents=True,exist_ok=True)
src=work/'src';pool=work/'cache';out=work/'results';out.mkdir(exist_ok=True)
workflow,phase=sys.argv[1:3]
order=sys.argv[3:] or None
env=dict(os.environ,CCACHE_DIR=str(pool),CCACHE_MAXSIZE='100M',CCACHE_BASEDIR=str(src),CCACHE_NOHASHDIR='1',LC_ALL='C')
def run(cmd,cwd,env,log):
    t=time.monotonic()
    with (out/log).open('wb') as stream:
        cp=subprocess.run(cmd,cwd=cwd,env=env,stdout=stream,stderr=subprocess.STDOUT)
    if cp.returncode:raise RuntimeError((cmd,cp.returncode,log))
    return time.monotonic()-t
def confs():
    t=(src/'.github/workflows'/f'{workflow}.yml').read_text()
    s=re.search(r'<<\x27EOF\x27\s*\n(.*?)\n\s*EOF',t,re.S)
    data=json.loads(s[1])
    if isinstance(data,dict):
        base=data['base']
        data=[dict(base,**r) for r in data['configs']] if not any(k in r for r in data['configs'] for k in ('configure','prepare','run') if k in base) else [{**base,**r,**{k:base.get(k,[])+r.get(k,[]) for k in ('configure','prepare','run')}} for r in data['configs']]
    assert isinstance(data,list)
    if order:data=[r for r in data if r['name'] in order]
    assert data and (order is None or len(data)==len(order))
    return data
def save(tag,obj):
    (out/(tag+'.json')).write_text(json.dumps(obj,indent=2))
def stats():
    return {s.split()[0]:int(s.split()[1]) for s in subprocess.check_output(['ccache','--print-stats'],env=env,text=True).splitlines()}
def snap(label):
    path=work/(label+'.tgz');t=time.monotonic()
    subprocess.run(['tar','czf',str(path),'-C',str(pool),'.'],check=True)
    return {'seconds':time.monotonic()-t,'bytes':path.stat().st_size}
def fingerprint():
    hashes={}
    for f in sorted(src.glob('build-*/**/*')):
        if f.is_symlink() or not f.is_file() or not(os.access(f,os.X_OK) or f.suffix=='.a') or f.name.endswith(('.o','.lo')):continue
        with f.open('rb') as h:
            if h.read(8)[:4] not in (b'\x7fELF',b'!<ar'):continue
            h.seek(0);hashes[str(f.relative_to(src))]=hashlib.file_digest(h,'sha256').hexdigest()
    assert hashes
    return hashes
def configs_run(tag,mode):
    x=confs()
    if mode=='compile-check':
        for r in x:
            if r.get('check',True):r['run']=[['make','check','TESTS=']]
            else:r['run']=[c for c in r.get('run',[]) if c[0] in ('make','gcc','cc')]
            r['check']=False
    if os.environ.get('STUDY_ORDER'):
        ranked=json.loads(os.environ['STUDY_ORDER'])
        for r in x:r['minutes']=(len(ranked)-ranked.index(r['name']))/10 if r['name'] in ranked else .01
    fn=work/'configs.json';fn.write_text(json.dumps(x))
    cmd=['python3',str(src/'.github/scripts/parallel-make-check.py'),'--threads',os.environ.get('STUDY_THREADS','4'),'--private-dir=certs','--timeout=10','--deadline=10']
    if mode=='stock-seed':cmd+=['--build-only']
    local=env.copy()
    if mode=='stock-seed' and os.environ.get('STUDY_NATIVE_REUSE')!='1':local['CCACHE_RECACHE']='1'
    subprocess.run(['ccache','-z'],env=local,check=True,stdout=subprocess.DEVNULL)
    sec=run(cmd+[str(fn)],src,local,tag+'.log')
    o={'seconds':sec,'stats':stats(),'hashes':fingerprint(),'configs':[r['name'] for r in x]}
    save(tag,o);return o
if phase=='cold':
    if pool.exists():shutil.rmtree(pool)
    pool.mkdir()
    configs_run(os.environ['STUDY_TAG'],'stock-seed')
elif phase=='seed':
    assert not pool.exists()
    pool.mkdir()
    o=configs_run('seed','stock-seed');o['archive']=snap('base');save('seed',o)
    names=[r['name'] for r in confs() if r.get('check',True)]
    def pre(name):
        return run(['make','check','TESTS='],src/('build-'+name),env,'prime-'+name+'.log')
    t=time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:timings=dict(zip(names,ex.map(pre,names)))
    o={'seconds':time.monotonic()-t,'stages':timings,'stats':stats(),'archive':snap('primed')}
    save('prime',o)
else:
    arm=os.environ['STUDY_ARM'];tag=os.environ.get('STUDY_TAG',arm)
    restore=0.0
    if not os.getenv('STUDY_RESTORED'):
        if pool.exists():shutil.rmtree(pool)
        pool.mkdir();t=time.monotonic()
        subprocess.run(['tar','xzf',str(work/(arm+'.tgz')),'-C',str(pool)],check=True)
        restore=time.monotonic()-t
    o=configs_run(tag,phase);o['restore_s']=restore;save(tag,o)

