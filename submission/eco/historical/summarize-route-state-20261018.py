import collections
import json
from pathlib import Path
import odb
root=Path('/home/aarushlenka/GitRepos/Chimaera')
r=root/'runs/cmos5l-load-isolation-signal-reroute-20261017'
for label,path in [('baseline',root/'runs/cmos5l-single-wire-20261016/final/odb/tt_um_chimaera.odb'),('grt',r/'01-openroad-globalrouting/tt_um_chimaera.odb'),('antenna',Path(json.loads((r/'06-openroad-detailedrouting/state_in.json').read_text())['odb']))]:
    db=odb.dbDatabase.create(); odb.read_db(db,str(path)); b=db.getChip().getBlock()
    print(label, 'wireflags',dict(collections.Counter((n.getSigType(),n.getWire().isGlobalWire() if n.getWire() else None) for n in b.getNets())))
    for name in ['_34157_','_34681_','_45529_']:
        i=b.findInst(name)
        for pin in ['A1','Y']:
            t=i.findITerm(pin)
            if not t: continue
            n=t.getNet(); print(label,name,pin,n.getName(), 'globalwire',n.getWire().isGlobalWire() if n.getWire() else None,'AP',[(a.getPoint(),a.getLayer().getName()) for a in t.getPrefAccessPoints()])
    odb.dbDatabase.destroy(db)
