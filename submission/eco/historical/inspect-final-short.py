"""Inspect saved pin geometry and route connectivity without changing ODB."""
import json
import odb

db = odb.dbDatabase.create()
odb.read_db(db, 'runs/cmos5l-postantenna-cover-20261016/01-openroad-detailedrouting/drt_iter52.odb')
block = db.getChip().getBlock()
result = []
for name in ['_10146_', '_10149_']:
    net = block.findNet(name)
    pins = []
    for term in net.getITerms():
        inst = term.getInst()
        item = dict(inst=inst.getName(), pin=term.getMTerm().getName(),
                    io=term.getIoType(), orient=inst.getOrient(), origin=inst.getOrigin())
        item['pin_geometry'] = [(layer.getName(), [box.xMin(),box.yMin(),box.xMax(),box.yMax()])
                                for layer, box in term.getGeometries()]
        item['master_pins'] = [(g.getTechLayer().getName(), [g.xMin(),g.yMin(),g.xMax(),g.yMax()])
                               for p in term.getMTerm().getMPins() for g in p.getGeometry()]
        pins.append(item)
    result.append(dict(net=name, wire_opcodes=net.getWire().length(), pins=pins))
print(json.dumps(result, indent=2))
