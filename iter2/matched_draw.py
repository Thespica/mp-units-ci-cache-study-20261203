import hashlib,json,re,shlex
from collections import Counter,defaultdict
from pathlib import Path
root=Path(__file__).resolve().parent
states={};counts=Counter();learned=Counter(cfg for cfg,obj in json.loads((root/'dead-mask.json').read_text()))
for line in (root/'profile/trace.log').open(errors='replace'):
    m=re.match(r'\[\S+\s+(\d+)\]\s(.*)',line)
    if not m:continue
    pid,msg=m.groups()
    if msg.startswith('Command line: '):
        try:c=shlex.split(msg[14:])
        except ValueError:continue
        states[pid]=len(c)>2 and c[1]=='gcc' and '-c' in c and ('-o' in c or any(v=='conftest.c' for v in c))
    if msg.startswith('Working directory: ') and states.get(pid):
        cfg=Path(msg[19:]).name
        if cfg.startswith('build-'):counts[cfg[6:]]+=1
table={}
for cfg,total in counts.items():
    ordering=sorted(range(total),key=lambda i:hashlib.sha256(f'{cfg}/{i}'.encode()).digest())
    table[cfg]=[int(i in set(ordering[:learned[cfg]])) for i in range(total)]
(root/'matched.json').write_text(json.dumps(table));print('eligible',counts,'selected',learned)

