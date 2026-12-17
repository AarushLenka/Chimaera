"""Check each g7 DEF against the exact g6 terminal sets plus the logged 17 edits.
Connectivity screen only. Count thresholds on single-driver nets, then check
the final signoff reports separately. Run again after step 07 and final.
"""
import re
from pathlib import Path

runs = Path(__file__).resolve().parents[1]
g7 = runs / "g7-fanout-split3"
top = "tt_um_chimaera"
log = (runs/"eco-pre-route7.log").read_text()
parents = dict(re.findall(r"^ECO_SPLIT (\S+) driver=(\S+)",log,re.M))
edges = re.findall(r"^ECO_SPLIT_NEW (\S+) -> (\S+) child=(\S+)",log,re.M)
branches = {pin:loads.split() for pin,loads in
            re.findall(r"^ECO_BRANCH (\S+) count=\d+ loads=(.+)$",log,re.M)}
assert len(parents) == len(edges) == 17 and len(branches) == 34

def netlist(path):
    text=path.read_text()
    diodes=set(re.findall(r"^\s*- (\S+) sg13cmos5l_antennanp\b",text,re.M))
    table=text.split('\nNETS ',1)[1].split('END NETS',1)[0]
    nets={}
    for row in table.split('\n    - ')[1:]:
        name,body=row.split(None,1)
        conn=body.split('+',1)[0]
        pins=re.findall(r"\( (\S+) (\S+) \)",conn)
        assert name not in nets and len(set(pins)) == len(pins),name
        nets[name]=set(pins)
    assert int(table.split(None,1)[0])==len(nets)
    return nets,diodes

def pair(pin):
    return tuple(pin.rsplit('/',1))

baseline,old_diodes=netlist(runs/f'g6-fanout-split2/final/def/{top}.def')
print('g6 regular nets',len(baseline),'diodes',len(old_diodes))
edited=set()
for parent,buf,child in edges:
    direct=set(map(pair,branches[parents[parent]]))|{pair(parents[parent])}
    moved=set(map(pair,branches[buf+'/X']))
    assert (buf,'A') in direct and child not in baseline and not direct & moved
    assert (direct-{(buf,'A')})|moved == baseline[parent]
    baseline[parent]=direct
    baseline[child]=moved|{(buf,'X')}
    edited.update([parent,child])
prev=baseline
for pattern in ['01-*','04-*/1-*','05-*','07-*','final/def']:
    for path in g7.glob(pattern+'/'+top+'.def'):
        nets,diodes=netlist(path)
        assert nets.keys()==baseline.keys()
        assert old_diodes <= diodes
        additions=set()
        for n,terminals in nets.items():
            assert baseline[n] <= terminals,(n,'lost',baseline[n]-terminals)
            diff=terminals-baseline[n]
            for inst,pin in diff:
                assert inst in diodes-old_diodes and pin=='A' and inst not in additions,(n,inst,pin)
                additions.add(inst)
            if terminals!=prev[n]:
                print('  changed',n,'edited' if n in edited else 'other',
                      len(prev[n])-1,'->',len(terminals)-1,sorted(terminals-prev[n]))
        assert additions == diodes-old_diodes
        viol={n:len(p)-1 for n,p in nets.items() if len(p)>9}
        print(path.relative_to(g7),'regular nets',len(nets),'new diode inputs',len(additions),
              'other differences 0','max edited',max(len(nets[n])-1 for n in edited))
        print('over 8',len(viol),'on edited branches',sorted(edited & viol.keys()),'nets',viol)
        prev=nets
