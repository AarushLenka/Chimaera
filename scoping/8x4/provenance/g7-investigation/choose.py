"""Rank two-way cuts on g6 instance centres. Wire proxies only, no timing inference."""
import contextlib
import io
import runpy
from pathlib import Path

with contextlib.redirect_stdout(io.StringIO()):
    trace = runpy.run_path(str(Path(__file__).with_name('compare.py')))

def dist(a,b):
    return abs(a[0]-b[0])+abs(a[1]-b[1])

def length(pts):
    # Manhattan spanning tree on instance centres, in DBU.
    rest=set(pts)
    near={p:dist(p,pts[0]) for p in rest}
    wire=0
    while rest:
        a=min(rest,key=near.get)
        wire+=near[a]
        rest.remove(a)
        for b in rest:
            near[b]=min(near[b],dist(a,b))
    return wire

for pin,n in trace['target'].items():
    master,x,y,net,typ=trace['drivers'][pin]
    driver=(int(x),int(y))
    sinks=trace['final'][pin]
    groups={p:[p] for p,v in sinks.items() if v[0]!='sg13cmos5l_antennanp'}
    for q in sorted(sinks.keys()-groups.keys()):
        mate=min(groups,key=lambda p:(dist(sinks[p][1:],sinks[q][1:]),p))
        groups[mate].append(q)
    options=[]
    for mask in range(1,2**len(groups)-1):
        move=[p for i,g in enumerate(sorted(groups)) if mask>>i&1 for p in groups[g]]
        a=n-len(move)+1
        b=len(move)
        if max(a,b)>7: continue
        # Keep the branch serving most of the reported paths on the direct side.
        if 'fanout4107/A' in move: continue
        parent=[driver]+[v[1:] for p,v in sinks.items() if p not in move]
        child=[sinks[p][1:] for p in move]
        centroid=[sum(z)//b for z in zip(*child)]
        for frac in range(1,9):
            target=tuple((d*(8-frac)+c*frac)//8 for d,c in zip(driver,centroid))
            l0,l1=length(parent+[target]),length(child+[target])
            # Prefer short total wire, moderate the longer branch, leave diode headroom.
            score=l0+l1+0.55*max(l0,l1)+18000*abs(a-b)+0.10*max(dist(target,z) for z in child)
            options.append((score,move,target,l0,l1))
    score,move,(tx,ty),l0,l1=min(options)
    print(f'  {pin} {{{net} {n} {tx} {ty} '+'{'+' '.join(move)+'}}')
    print(f'  # {n-len(move)+1} + {len(move)} loads, parent/child wire proxies {l0/1000:.0f}/{l1/1000:.0f} um')
