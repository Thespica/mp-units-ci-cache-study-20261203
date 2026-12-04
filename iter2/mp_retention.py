import hashlib,json,os,shlex,shutil,subprocess,sys,time
from pathlib import Path
root=Path.cwd();w=root/'mp-budget';w.mkdir(exist_ok=True);out=w/'results';out.mkdir(exist_ok=True);src=root/'src';pool=w/'cache'
base,head='38492bcbfd57b9c4ff025179637ff54226effd75','af5f4736abcf3c4cba8b875203dc37271186ee56'
settings=next(r for r in json.loads((root/'matrix-46895172595.json').read_text()) if r['toolchain']['compiler']['type']=='GCC' and r['toolchain']['compiler']['version']==13 and str(r['std'])=='20')
opts=shlex.split(settings['conan-settings'])+['-c','tools.cmake.cmaketoolchain:generator=Ninja Multi-Config','-c','user.mp-units.build:all=True','-c','tools.build:jobs=4']+shlex.split(settings['conan-args'])
env=dict(os.environ,CC='gcc-13',CXX='g++-13',CCACHE_DIR=str(pool),CCACHE_MAXSIZE='50M',CCACHE_COMPILERCHECK='content',SOURCE_DATE_EPOCH='1700000000',CMAKE_BUILD_PARALLEL_LEVEL='4')
def call(args,env,log):
    with (out/log).open('a') as fp:subprocess.run(args,cwd=src,env=env,stdout=fp,stderr=subprocess.STDOUT,check=True)
for tag in sys.argv[1:]:
    seed=tag=='seed'
    subprocess.run(['git','-C',str(src),'checkout','--detach','-q',base if seed else head],check=True)
    subprocess.run(['git','-C',str(src),'clean','-fdxq'],check=True)
    if seed:call(['conan','install','.','-b','missing',*opts],dict(env,CCACHE_DISABLE='1'),'dependency-prep.log')
    if pool.exists():shutil.rmtree(pool)
    pool.mkdir()
    t=time.monotonic()
    if not seed:subprocess.run(['tar','--zstd','-xf',str(w/'seed.tar.zst'),'-C',str(pool)],check=True)
    t1=time.monotonic();n=0
    if tag=='protect':
        stamp=time.time()+86400
        for f in pool.rglob('*'):
            if f.is_file() and f.name.endswith(('R','M')):os.utime(f,(stamp,stamp));n+=1
    t2=time.monotonic()
    subprocess.run(['ccache','-z'],env=env,check=True)
    call(['conan','install','.','-b','missing',*opts],env,tag+'.log')
    call(['conan','build','.',*opts],env,tag+'.log')
    now=time.time()
    if tag=='protect':
        for f in pool.rglob('*'):
            if f.is_file() and f.stat().st_mtime>now:os.utime(f,(now,now))
    subprocess.run(['tar','--zstd','-cf',str(w/(tag+'.tar.zst')),'-C',str(pool),'.'],check=True)
    sec=time.monotonic()-t
    stats={p[0]:int(p[1]) for p in (l.split() for l in subprocess.check_output(['ccache','--print-stats'],env=env,text=True).splitlines())}
    dig={}
    for f in (src/'build').rglob('*'):
        if not f.is_file() or f.is_symlink() or not os.access(f,os.X_OK) or 'CMakeFiles' in f.parts:continue
        with f.open('rb') as fp:
            if fp.read(4)!=b'\x7fELF':continue
            fp.seek(0);dig[str(f.relative_to(src))]=hashlib.file_digest(fp,'sha256').hexdigest()
    assert len(dig)>0 and '100% tests passed' in (out/(tag+'.log')).read_text()
    (out/(tag+'.json')).write_text(json.dumps(dict(seconds=sec,stats=stats,hashes=dig,setup_s=t2-t1,pinned=n,revision=base if seed else head),indent=2))
    print(tag,sec,stats['cache_miss'],stats['direct_cache_hit'],len(dig),flush=True)
if (out/'stock.json').exists() and (out/'protect.json').exists():
    assert json.loads((out/'stock.json').read_text())['hashes']==json.loads((out/'protect.json').read_text())['hashes']

