"""Inspect saved preferred pin access points, global-route guides and pin stubs."""
import collections
import json
from pathlib import Path
import re
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
RUN=ROOT/'runs/cmos5l-load-isolation-signal-reroute-20261017'
pins=sorted(set(re.findall(r'Pin (\S+) does not have access point',(RUN/'06-openroad-detailedrouting/openroad-detailedrouting.log').read_text())))
result={}
for label,path in [('prepared',RUN/'prepared/tt_um_chimaera.odb'),('grt',RUN/'01-openroad-globalrouting/tt_um_chimaera.odb'),('antenna',Path(json.loads((RUN/'06-openroad-detailedrouting/state_in.json').read_text())['odb']))]:
    db=odb.dbDatabase.create()
    odb.read_db(db,str(path))
    block=db.getChip().getBlock()
    records=[]
    for name in pins:
        inst_name,pin=name.rsplit('/',1)
        inst=block.findInst(inst_name)
        term=inst.findITerm(pin)
        net=term.getNet()
        aps=[]
        for a in term.getPrefAccessPoints():
            point=a.getPoint()
            aps.append(dict(point=list(point),layer=a.getLayer().getName()))
        guide_layers=collections.Counter(g.getLayer().getName() for g in net.getGuides())
        wire=net.getWire()
        records.append(dict(pin=name,index=inst.getPinAccessIdx(),preferred=aps,guide_layers=dict(guide_layers),wire=[(wire.getOpcode(i),wire.getData(i)) for i in range(wire.length())] if wire else []))
    result[label]=records
    print(label,'indices',dict(collections.Counter(x['index'] for x in records)),'example',json.dumps(records[:1]))
    odb.dbDatabase.destroy(db)
out=RUN/'access-point-trace-20261018.json'
assert not out.exists()
out.write_text(json.dumps(result,indent=2)+'\n')
print('Saved',out)
