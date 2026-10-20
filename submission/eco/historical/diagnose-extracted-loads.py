"""Map measured electrical violators to actual baseline ODB topology."""
import json
from pathlib import Path
import re
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
BASE = ROOT / 'runs/cmos5l-single-wire-20261016'
db = odb.dbDatabase.create()
odb.read_db(db, str(BASE / 'final/odb/tt_um_chimaera.odb'))
block = db.getChip().getBlock()
selected = {}
for corner in ['nom_fast_1p32V_m40C', 'nom_slow_1p08V_125C', 'nom_typ_1p20V_25C']:
    section = None
    for line in (BASE / '12-openroad-stapostpnr' / corner / 'checks.rpt').read_text().splitlines():
        if line.strip() in {'max slew', 'max capacitance', 'max fanout'}:
            section = line.strip()
        m = re.match(r'^(\S+/\S+)\s+([\d.]+)\s+([\d.]+)\s+(-[\d.]+)\s+\(VIOLATED\)', line)
        if m and section in {'max slew', 'max capacitance'}:
            inst_name, pin = m[1].rsplit('/', 1)
            inst = block.findInst(inst_name)
            assert inst, inst_name
            term = inst.findITerm(pin)
            assert term and term.getNet(), m[1]
            net_name = term.getNet().getName()
            selected.setdefault(net_name, []).append({'corner': corner, 'type': section,
                'pin': m[1], 'limit': float(m[2]), 'actual': float(m[3])})
for name in ['_35950_', '_36356_', '_35040_'] + [f'loaded_runtime.execution_engine.branch_lookahead_{i}/{j}' for i in [0, 1] for j in ['_500_', '_719_', '_802_']]:
    inst = block.findInst(name)
    for term in inst.getITerms():
        if term.getIoType() == 'OUTPUT':
            selected.setdefault(term.getNet().getName(), []).append({'type': 'critical path'})

def endpoint(t):
    i = t.getInst()
    bbox = i.getBBox()
    return {'pin': i.getName() + '/' + t.getMTerm().getName(), 'direction': t.getIoType(),
            'master': i.getMaster().getName(), 'xy': list(i.getOrigin()),
            'bbox': [bbox.xMin(), bbox.yMin(), bbox.xMax(), bbox.yMax()]}

records = []
for name, reasons in sorted(selected.items()):
    net = block.findNet(name)
    terms = [endpoint(t) for t in net.getITerms()]
    wire = net.getWire()
    records.append({'net': name, 'reasons': reasons, 'terms': terms,
                    'bterms': [t.getName() for t in net.getBTerms()],
                    'wire_length_dbu': wire.getLength() if wire else None})
out = ROOT / '.local-cmos5l/extracted-load-diagnosis-20261017.json'
assert not out.exists()
out.write_text(json.dumps(records, indent=2) + '\n')
print(json.dumps({'nets': len(records), 'path': str(out)}))
for r in records:
    drivers = [t for t in r['terms'] if t['direction'] == 'OUTPUT']
    violations = [v for v in r['reasons'] if v['type'] != 'critical path']
    print(r['net'], [(t['pin'],t['master'],t['xy']) for t in drivers],
          'terms',len(r['terms']), 'length_um', (r['wire_length_dbu'] or 0)/1000,
          'worst_slew',max((v['actual'] for v in violations if v['type']=='max slew'), default=0),
          'worst_cap',max((v['actual'] for v in violations if v['type']=='max capacitance'), default=0))
