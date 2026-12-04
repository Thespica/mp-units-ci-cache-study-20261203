"""Pair native and cost-aware admission in one fixed Conan source workspace."""
from pathlib import Path
import hashlib,json,os,re,shutil,subprocess,sys,time
root=Path.cwd();src=root/"src";study=root/"study";out=root/"mp-results";out.mkdir(exist_ok=True)
base="1ce469ac799f7ec5ebcdb19ecc58c2ecf4399fd6";head="f2d8a918527b80bee9874ef6c9c173a5a88e84ac"
std,seq=sys.argv[1:3]
if sys.argv[3:]==['earlier']:
    base,head='8cba6ba89c96982b0c13ba101ace54d348d932b0',base
configs=json.loads((root/"matrix-46895172595.json").read_text())
r=next(v for v in configs if v["toolchain"]["compiler"]["type"]=="GCC" and v["toolchain"]["compiler"]["version"]==13 and str(v["std"])==std)
import shlex
settings=shlex.split(r["conan-settings"])+["-c","tools.cmake.cmaketoolchain:generator=Ninja Multi-Config","-c","user.mp-units.build:all=True","-c","tools.build:jobs=4"]+shlex.split(r["conan-args"])
env0=dict(os.environ,CC="gcc-13",CXX="g++-13",CCACHE_DIR=str(root/"active"),CCACHE_COMPILERCHECK="content",CCACHE_MAXSIZE="50M",SOURCE_DATE_EPOCH="1700000000",CMAKE_BUILD_PARALLEL_LEVEL="4")
def logged(args,env,label):
    log=out/(label+".log")
    with log.open("wb") as f:p=subprocess.run(args,cwd=src,env=env,stdout=f,stderr=subprocess.STDOUT)
    if p.returncode:print(log.read_text(errors="replace")[-6000:],flush=True);p.check_returncode()
def checkout(rev):
    subprocess.run(["git","-C",str(src),"checkout","-q","--detach",rev],check=True)
def cleanbuild():
    p=src/"build"
    if p.exists():shutil.rmtree(p)
def snapshot():
    build=src/"build"; files={}
    for f in sorted(build.rglob("*")):
        if not (f.is_file() and os.access(f,os.X_OK)) or "CMakeFiles" in f.parts or "generators" in f.parts:continue
        with f.open("rb") as h:
            if h.read(4)!=b"\x7fELF":continue
            h.seek(0); files[str(f.relative_to(build))]=hashlib.sha256(h.read()).hexdigest()
    assert files
    return files
def section_audit(arm,phase,hashes):
    import struct
    records={}
    for name in hashes:
        data=(src/"build"/name).read_bytes()
        assert data[:6]==b"\x7fELF\x02\x01"
        off=struct.unpack_from("<Q",data,40)[0]
        stride,count,strings=struct.unpack_from("<HHH",data,58)
        headers=[struct.unpack_from("<IIQQQQIIQQ",data,off+j*stride) for j in range(count)]
        names=data[headers[strings][4]:headers[strings][4]+headers[strings][5]]
        h={}
        for n,typ,flags,address,offset,size,link,info,align,entsize in headers[1:]:
            section=names[n:names.index(0,n)].decode()
            payload=b"" if typ==8 else data[offset:offset+size]
            h[section]=[flags,size,hashlib.sha256(payload).hexdigest()]
        records[name]=h
        if name.endswith("hello_units-headers"):
            shutil.copyfile(src/"build"/name,out/(arm+"-"+phase+"-hello.elf"))
    (out/(arm+"-"+phase+"-sections.json")).write_text(json.dumps(records))
checkout(base)
warm=dict(env0,CCACHE_DISABLE="1")
logged(["conan","install",".","-b","missing",*settings],warm,"prepare-dependencies")
rows=[];work=root/"active"
for phase,rev in [("seed",base),("next",head)]:
    checkout(rev)
    for arm in seq.split("-"):
        cleanbuild()
        if work.exists():shutil.rmtree(work)
        work.mkdir()
        t=time.monotonic();e=env0.copy()
        if phase=="next":subprocess.run(["tar","--zstd","-xf",str(root/(arm+"-seed.tar.zst")),"-C",str(work)],check=True)
        restore=time.monotonic()-t
        t1=time.monotonic()
        if arm in ("planned","shuffle"):
            hist=json.loads((study/"mp-history.json").read_text()); keep=root/("eligible-"+arm);keep.mkdir(exist_ok=True)
            used=0
            rank=(lambda x:hashlib.sha256(x[0].encode()).digest()) if arm=="shuffle" else (lambda x:(-x[1]/x[2],x[0]))
            for obj,ms,n in sorted(hist,key=rank):
                if used+n<=50_000_000:
                    entry=keep/obj;entry.parent.mkdir(parents=True,exist_ok=True);entry.touch();used+=n
            shim=root/"shim";shim.mkdir(exist_ok=True)
            subprocess.run(["gcc","-O2",str(study/"mp-launch.c"),"-o",str(shim/"ccache")],check=True)
            e["PATH"]=str(shim)+":"+e["PATH"];e["STUDY_ALLOW"]=str(keep)
        planning=time.monotonic()-t1
        subprocess.run(["/usr/bin/ccache","-z"],env=e,check=True,stdout=subprocess.DEVNULL)
        logged(["conan","install",".","-b","missing",*settings],e,arm+phase+"-install")
        t2=time.monotonic()
        logged(["conan","build",".",*settings],e,arm+phase+"-build")
        build_s=time.monotonic()-t2
        stats={k:int(v) for k,v in (l.split() for l in subprocess.check_output(["/usr/bin/ccache","--print-stats"],env=e,text=True).splitlines())}
        assert stats["cache_miss"]+stats["direct_cache_hit"]+stats["preprocessed_cache_hit"]>0
        log=(out/(arm+phase+"-build.log")).read_text(errors="replace")
        passed=re.findall(r"100% tests passed out of (\d+)",log);assert passed
        if arm in ("planned","shuffle"):
            assert any(str(shim/"ccache") in f.read_text(errors="replace") for pat in ("CMakeCache.txt","*.ninja") for f in (src/"build").rglob(pat)), "compiler shim was not selected"
        archive=root/(arm+"-"+phase+".tar.zst");t3=time.monotonic()
        subprocess.run(["tar","--zstd","-cf",str(archive),"-C",str(work),"."],check=True)
        pack_s=time.monotonic()-t3;elapsed=time.monotonic()-t
        hashes=snapshot()
        if os.getenv("STUDY_SECTIONS"):section_audit(arm,phase,hashes)
        row=dict(arm=arm,phase=phase,revision=rev,std=std,seconds=elapsed,planning_s=planning,restore_s=restore,pack_s=pack_s,build_s=build_s,stats=stats,tests=passed,hashes=hashes,archive_bytes=archive.stat().st_size)
        rows.append(row);(out/"rows.json").write_text(json.dumps(rows,indent=2))
        print("MP",arm,phase,round(elapsed,2),stats["cache_miss"],stats["direct_cache_hit"],flush=True)
    assert rows[-1]["tests"]==rows[-2]["tests"]
    if rows[-1]["hashes"]!=rows[-2]["hashes"]:print("ELF DIGEST DIFFERENCES",phase,flush=True)

