import json,os,shutil,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
work=Path(os.environ['GITHUB_WORKSPACE'])/'study'
src=work/'src'
cache=work/'cache'
results=work/'results'
results.mkdir(exist_ok=True)
os.environ['STUDY_WORK']=str(work)
action=sys.argv[1]
if action=='prepare':
    if cache.exists():shutil.rmtree(cache)
    subprocess.run(['git','-C',str(src),'clean','-fdxq'],check=True)
    (work/'restore-start').write_text(str(time.time()))
elif action=='seed':
    os.environ.update(STUDY_TAG='seed')
    subprocess.run([sys.executable,str(root/'wolf2.py'),'psk','cold'],check=True)
elif action=='build':
    arm=sys.argv[2]
    assert cache.is_dir() and any(cache.rglob('*R')), 'empty seed'
    restore=time.time()-float((work/'restore-start').read_text())
    os.environ['STUDY_RESTORED']='1'
    subprocess.run([sys.executable,str(root/'matched_run.py'),arm,arm,'full'],check=True)
    p=results/(arm+'.json');v=json.loads(p.read_text());v['actions_restore_s']=restore
    v['selected']=len((results/(arm+'-selected.log')).read_text().splitlines()) if (results/(arm+'-selected.log')).exists() else 0
    p.write_text(json.dumps(v,indent=2))
    print(arm,v['total_s'],v['selected'],len(v['hashes']),flush=True)
elif action=='audit':
    rows=[json.loads((results/(arm+'.json')).read_text()) for arm in sys.argv[2:] if arm!='end']
    print('Batch seconds',[(v['configs'],round(v['total_s'],2)) for v in rows])
    assert all(r['hashes']==rows[0]['hashes'] for r in rows),'binaries differ'

