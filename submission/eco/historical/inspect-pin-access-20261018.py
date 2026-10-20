"""Read-only comparison of failed DRT pins with the archived routed source."""
import collections
import json
from pathlib import Path
import re
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
RUN=ROOT/'runs/cmos5l-load-isolation-signal-reroute-20261017'
log=(RUN/'06-openroad-detailedrouting/openroad-detailedrouting.log').read_text()
pins=sorted(set(re.findall(r'Pin (\S+) does not have access point',log)))
print('API', {c.__name__:[s for s in dir(c) if any(x in s for x in ['Access','Pref','PinAccess'])] for c in [odb.dbITerm,odb.dbMPin,odb.dbInst]})
result={}
for label,path in [('baseline',ROOT/'runs/cmos5l-single-wire-20261016/final/odb/tt_um_chimaera.odb'),('failed_input',Path(json.loads((RUN/'06-openroad-detailedrouting/state_in.json').read_text())['odb']))]:
    db=odb.dbDatabase.create()
    odb.read_db(db,str(path))
    block=db.getChip().getBlock()
    records=[]
    for name in pins:
        inst_name,pin=name.rsplit('/',1)
        inst=block.findInst(inst_name)
        term=inst.findITerm(pin)
        net=term.getNet()
        record=dict(pin=name,master=inst.getMaster().getName(),origin=inst.getOrigin(),orient=inst.getOrient(),net=net.getName(),
                    geometry=[(layer.getName(),[box.xMin(),box.yMin(),box.xMax(),box.yMax()]) for layer,box in term.getGeometries()],
                    wire_opcodes=net.getWire().length() if net.getWire() else 0,
                    master_geometry=[(g.getTechLayer().getName(),[g.xMin(),g.yMin(),g.xMax(),g.yMax()]) for p in term.getMTerm().getMPins() for g in p.getGeometry()])
        for method in ['getAccessPoints','getPrefAccessPoints']:
            if hasattr(term,method):
                try:
                    values=getattr(term,method)()
                    record[method]=str(values) if not hasattr(values,'__len__') else len(values)
                except Exception as e:
                    record[method]=str(e)
        records.append(record)
    result[label]=records
    print(label,'masters',dict(collections.Counter(r['master'] for r in records)), 'wire_opcodes',dict(collections.Counter(bool(r['wire_opcodes']) for r in records)))
    print(label,'example',json.dumps(records[:3]))
    odb.dbDatabase.destroy(db)
out=RUN/'pin-access-diagnostic-20261018.json'
assert not out.exists()
out.write_text(json.dumps(result,indent=2)+'\n')
print('Saved',out)
