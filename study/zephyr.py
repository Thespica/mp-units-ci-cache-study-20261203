import json, os, shutil, subprocess, sys, time
from pathlib import Path
out = Path("study-results"); out.mkdir()
def stats(env):
    return {k:int(v) for k,v in (s.split() for s in subprocess.check_output(["ccache","--print-stats"],env=env,text=True).splitlines())}
arms = ["stock","finish"] if sys.argv[1]=="stock-first" else ["finish","stock"]
rows=[]
for arm in arms:
    env=os.environ.copy()
    pool=Path(os.environ["RUNNER_TEMP"])/("zephyr-"+arm);pool.mkdir()
    env.update(CCACHE_DIR=str(pool),CCACHE_MAXSIZE="512M")
    shutil.rmtree("twister-out",ignore_errors=True)
    start=time.monotonic();stages=[]
    for stage in ["app","tests"]:
        if arm=="finish" and stage=="tests":env["CCACHE_READONLY"]="true"
        subprocess.run(["ccache","-z"],env=env,check=True,stdout=subprocess.DEVNULL)
        before=time.monotonic()
        subprocess.run(["west","twister","-T",stage,"-v","--inline-logs","--integration"],env=env,check=True)
        elapsed=time.monotonic()-before
        data=json.loads(Path("twister-out/twister.json").read_text())
        cases=sorted((t["name"],t["platform"],t["status"]) for t in data["testsuites"])
        assert len(cases)==4 and all(t[2] in ("passed","not run") for t in cases),cases
        assert sum(t[2]=="passed" for t in cases)==(2 if stage=="tests" else 0),cases
        stages.append(dict(stage=stage,seconds=elapsed,cases=cases,stats=stats(env)))
        shutil.copyfile("twister-out/twister.json",out/(arm+"-"+stage+".json"))
    rows.append(dict(arm=arm,seconds=time.monotonic()-start,stages=stages))
    (out/"rows.json").write_text(json.dumps(rows,indent=2))
    print("STUDY_ROW",json.dumps(rows[-1]),flush=True)
assert [s["cases"] for s in rows[0]["stages"]]==[s["cases"] for s in rows[1]["stages"]]

