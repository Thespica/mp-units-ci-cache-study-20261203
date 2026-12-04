from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys,time
from curl_plan import choose

root=Path.cwd();src=root/"src";build=root/"build";out=root/"reports";out.mkdir(exist_ok=True)
study=Path(__file__).resolve().parent
seq,threads,capacity,trace=sys.argv[1:5]
opts={"base":[],"no-proxy":["--disable-proxy"],"libssh":["--with-libssh"],"cares":["--enable-ares"]}
base_env=dict(os.environ,CCACHE_COMPILERCHECK="content",CCACHE_BASEDIR=str(root),LC_ALL="C",SOURCE_DATE_EPOCH="1700000000")
if sys.argv[5]=="no-base":base_env.pop("CCACHE_BASEDIR",None)
rows=[]
def run(cmd,env,cwd,log):
    with log.open("ab") as f:
        p=subprocess.run(cmd,env=env,cwd=cwd,stdout=f,stderr=subprocess.STDOUT)
    if p.returncode:
        print(log.read_text(errors="replace")[-6000:],flush=True)
        p.check_returncode()

for arm in seq.split("-"):
    start=time.monotonic()
    pool=root/"pools"/arm;pool.mkdir(parents=True)
    env=dict(base_env,CCACHE_DIR=str(pool),CCACHE_MAXSIZE=capacity)
    order=list(opts);driver="ccache gcc";stages=[]
    if arm=="planned":
        # The intervention stays identical in the roomy negative control.
        order,admission=choose(order,7163*1024,True)
        launch=root/"admission-cc"
        subprocess.run(["gcc","-O2",str(study/"launch.c"),"-o",str(launch)],check=True)
        driver=str(launch)+" gcc"
        for name,objects in admission.items():
            d=root/"allow"/name; d.mkdir(parents=True,exist_ok=True)
            for obj in objects:(d/obj).touch()
    planning=time.monotonic()-start
    for i,name in enumerate(order):
        stage_start=time.monotonic()
        if build.exists():shutil.rmtree(build)
        build.mkdir()
        e=env.copy();log=out/(arm+"-"+name+".log")
        run([str(src/"configure"),"--with-openssl","--disable-unity","--disable-static","--disable-dependency-tracking","--enable-option-checking=fatal",*opts[name]],e,build,log)
        if arm=="finish" and i+1==len(order):e["CCACHE_READONLY"]="true"
        if arm=="planned":e["STUDY_ALLOW"]=str(root/"allow"/name)
        subprocess.run(["ccache","-z"],env=e,check=True,stdout=subprocess.DEVNULL)
        if trace=="yes":e["CCACHE_LOGFILE"]=str(out/(arm+"-"+name+".ccache"))
        t=time.monotonic()
        run(["make","-j"+threads,"CC="+driver],e,build,log)
        compile_s=time.monotonic()-t
        exe=build/"src"/"curl";readme=src/"README.md"
        version=subprocess.check_output([str(exe),"--version"],text=True)
        if name=="libssh":assert "libssh/" in version.lower()
        if name=="cares":assert "c-ares/" in version.lower()
        if name=="no-proxy":assert "HTTPS-proxy" not in version
        assert subprocess.check_output([str(exe),"-q","--silent","--show-error",readme.as_uri()])==readme.read_bytes()
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [build/"src/.libs/curl",*(build/"lib/.libs").glob("libcurl.so.*.*")] if p.is_file() and not p.is_symlink()}
        assert len(hashes)>=2
        if name=="base":
            for binary in [build/"src/.libs/curl",*(build/"lib/.libs").glob("libcurl.so.*.*")]:
                if binary.is_file() and not binary.is_symlink():shutil.copyfile(binary,out/(arm+"-"+binary.name+".elf"))

        stat={k:int(v) for k,v in (s.split() for s in subprocess.check_output(["ccache","--print-stats"],env=e,text=True).splitlines())}
        assert stat["cache_miss"]+stat["direct_cache_hit"]+stat["preprocessed_cache_hit"]>0
        stages.append(dict(config=name,seconds=time.monotonic()-stage_start,build_s=compile_s,hashes=hashes,stats=stat))
        print("STAGE",arm,name,round(compile_s,2),stat["cache_miss"],flush=True)
    r=dict(arm=arm,seconds=time.monotonic()-start,planning_s=planning,stages=stages,jobs=int(threads),capacity=capacity)
    rows.append(r);(out/"rows.json").write_text(json.dumps(rows,indent=2))
    print("ARM",arm,round(r["seconds"],2),flush=True)
expected={s["config"]:s["hashes"] for s in rows[0]["stages"]}
assert len({tuple(sorted(v.items())) for v in expected.values()})==4
for r in rows[1:]:
    print("BIT_IDENTICAL",r["arm"],expected=={s["config"]:s["hashes"] for s in r["stages"]},flush=True)

