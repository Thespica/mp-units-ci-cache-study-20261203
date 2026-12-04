"""Replay one original eight-instance day under the upstream 512 MB limit."""
import json,math,os,subprocess,sys,time
from pathlib import Path
policy,day=sys.argv[1:]
out=Path("study-results");out.mkdir(exist_ok=True)
cache=Path(os.environ["CCACHE_DIR"])
def sizes():
    totals={"M":0,"R":0};counts={"M":0,"R":0}
    for p in cache.rglob("*"):
        if p.is_file() and p.name[-1:] in totals:
            k=p.name[-1];totals[k]+=512*p.stat().st_blocks;counts[k]+=1
    return {"bytes":totals,"files":counts}
def stats():
    return {k:int(v) for k,v in (s.split() for s in subprocess.check_output(["ccache","--print-stats"],text=True).splitlines())}
cache.mkdir(parents=True,exist_ok=True)
subprocess.run(["ccache","-M","512MB"],check=True)
before=sizes();t0=time.time(); stages=[]
for stage in ("app","tests"):
    subprocess.run(["ccache","-z"],check=True,stdout=subprocess.DEVNULL)
    t=time.monotonic()
    subprocess.run(["west","twister","-T",stage,"-v","--inline-logs","--integration"],check=True)
    elapsed=time.monotonic()-t
    data=json.loads(Path("twister-out/twister.json").read_text())
    cases=sorted((x["name"],x["platform"],x["status"]) for x in data["testsuites"])
    assert len(cases)==4 and all(x[2] in ("not run","passed") for x in cases),cases
    assert sum(x[2]=="passed" for x in cases)==(2 if stage=="tests" else 0),cases
    stages.append(dict(stage=stage,seconds=elapsed,cases=cases,stats=stats()))
t1=time.monotonic()
if policy=="retain":
    # ccache refreshes the use time of accessed entries. Keep an extra second at
    # the boundary so entries touched at the start of this batch are retained.
    age=math.ceil(time.time()-t0)+1
    subprocess.run(["ccache","--evict-older-than",str(age)+"s"],check=True)
policy_s=time.monotonic()-t1
r=dict(policy=policy,day=day,stages=stages,policy_s=policy_s,before=before,after=sizes(),zephyr=subprocess.check_output(["git","-C","../zephyr","rev-parse","HEAD"],text=True).strip())
(out/"rows.json").write_text(json.dumps(r,indent=2))
print("DAILY_RESULT",json.dumps(r,separators=(",",":")),flush=True)

