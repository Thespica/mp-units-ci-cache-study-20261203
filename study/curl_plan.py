"""Use measurements from an earlier curl commit to plan this batch."""
from collections import OrderedDict
from itertools import permutations
import json
from pathlib import Path

def plan(history, order, capacity):
    req=history["requests"]; objects=history["objects"]; manifest=history["manifest_bytes_per_result"]
    sizes=[r+manifest for r,ms in objects]
    keys={name:{k for _,k in req[name]} for name in order}
    resident=OrderedDict(); used=0; saved=0; admissions={}
    for i,name in enumerate(order):
        value={}
        for distance,later in enumerate(order[i+1:],1):
            for k in keys[later] & (keys[name] | resident.keys()):
                value[k]=value.get(k,0)+objects[k][1]/distance
        selected=set(); packed=0
        for k in sorted(value,key=lambda k:(-value[k]/sizes[k],k)):
            if packed+sizes[k]<=capacity:
                selected.add(k); packed+=sizes[k]
        admissions[name]=[obj for obj,k in req[name] if k in selected]
        for _,k in req[name]:
            if k in resident:
                saved+=objects[k][1]; resident.move_to_end(k)
            elif k in selected:
                while resident and used+sizes[k]>capacity:
                    victim,_=resident.popitem(last=False); used-=sizes[victim]
                resident[k]=True; used+=sizes[k]
    return saved,admissions

def choose(original, budget, reorder):
    history=json.loads(Path(__file__).with_name("curl-history.json").read_text())
    best=-1
    for order in permutations(original) if reorder else [original]:
        score,admissions=plan(history,order,budget)
        if score>best:
            best=score; result=(list(order),admissions)
    return result

