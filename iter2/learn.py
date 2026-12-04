import json,re,sys
from collections import defaultdict,Counter
from pathlib import Path
p=Path(sys.argv[1]);q=Path(sys.argv[2]);states={};calls=[]
for line in p.open(errors='replace'):
    m=re.match(r'\[\S+\s+(\d+)\]\s(.*)',line)
    if not m:continue
    pid,msg=m.groups()
    if msg.startswith('Command line:'):states[pid]={}
    a=states.get(pid)
    if a is None:continue
    if msg.startswith('Working directory: '):a['cfg']=Path(msg[19:]).name
    if msg.startswith('Object file: '):a['obj']=msg[13:]
    k=re.search(r'(?:Stored|Retrieved) ([a-z0-9]+) (?:in|from) (?:primary|local) storage \(.*R\)$',msg)
    if k:a['key']=k[1]
    if msg in ('Result: cache_miss','Result: direct_cache_hit','Result: preprocessed_cache_hit'):
        a['kind']=msg[8:]
        if 'obj' in a and a.get('cfg','').startswith('build-'):calls.append(dict(a))
counts=Counter((x.get('key'),x['kind']) for x in calls)
group=defaultdict(list)
for x in calls:group[x['cfg'][6:],x['obj']].append(x)
out=[]
for (cfg,obj),events in sorted(group.items()):
    if 'conftest' in obj or obj.startswith('/') or '..' in obj.split('/'):continue
    if all(x['kind']=='cache_miss' and x.get('key') and not (counts[x['key'],'preprocessed_cache_hit']+counts[x['key'],'direct_cache_hit']) for x in events):out.append([cfg,obj])
q.write_text(json.dumps(out));print(len(calls),len(group),len(out),Counter(x['kind'] for x in calls))

