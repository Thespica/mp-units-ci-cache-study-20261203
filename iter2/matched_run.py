import os,sys,json,subprocess,time,shutil
from pathlib import Path
root=Path(__file__).resolve().parent;w=Path(os.environ['STUDY_WORK']);arm=sys.argv[1];tag=sys.argv[2];mode=sys.argv[3] if len(sys.argv)>3 else 'compile-check'
t=time.monotonic();env=os.environ.copy();env.update(STUDY_ARM='base',STUDY_TAG=tag)
if arm!='stock':
    shim=w/'launcher';shim.mkdir(exist_ok=True)
    subprocess.run(['gcc','-O2',str(root/'matched-selector.c'),'-o',str(shim/'ccache')],check=True)
    mask=w/('allow-'+tag);mask.mkdir(exist_ok=True)
    for cfg,obj in json.loads((root/'dead-mask.json').read_text()):
        f=mask/cfg/obj;f.parent.mkdir(parents=True,exist_ok=True);f.touch()
    raw=shutil.which('ccache');env.update(STUDY_CCACHE=raw,STUDY_MASK=str(mask),STUDY_POLICY='depend' if arm=='depend' else 'bypass',STUDY_COUNT=str(w/'results'/(tag+'-selected.log')),PATH=str(shim)+':'+env['PATH'])
    if arm in ('matched','random'):
        env['STUDY_MATCHED']='1'
        if arm=='random':env['STUDY_RANDOM']='1'
        for cfg,row in json.loads((root/'matched.json').read_text()).items():
            (mask/(cfg+'.plan')).write_text(''.join(map(str,row)))
    if arm=='all':env['STUDY_ALL']='1'
setup=time.monotonic()-t
subprocess.run([sys.executable,str(root/'wolf2.py'),'psk',mode],env=env,check=True)
p=w/'results'/(tag+'.json');v=json.loads(p.read_text());v['setup_s']=setup;v['total_s']=v['restore_s']+v['seconds']+setup
p.write_text(json.dumps(v,indent=2));print(tag,v['seconds'],v['total_s'],flush=True)

