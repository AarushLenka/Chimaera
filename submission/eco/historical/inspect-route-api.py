import odb
import openroad

print('ODB_INSPECTION_API')
for name in ['dbWireShapeItr', 'dbShape', 'dbWireDecoder', 'dbWire', 'dbGuide']:
    value = getattr(odb, name, None)
    print(name, [x for x in dir(value) if not x.startswith('_')])
print('OPENROAD', [x for x in dir(openroad) if not x.startswith('_')])
db = odb.dbDatabase.create()
odb.read_db(db, 'runs/cmos5l-m2-reserve40-20261015/07-openroad-detailedrouting/drt_iter45.odb')
block = db.getChip().getBlock()
print('UNITS', block.getDbUnitsPerMicron())
net = block.findNet('net1457')
print('NET_API', [x for x in dir(net) if not x.startswith('_')])
wire = net.getWire()
dec = odb.dbWireDecoder()
dec.begin(wire)
for i in range(30):
    op = dec.next()
    print('OP', op, 'LAYER', dec.getLayer().getName() if op == dec.PATH else '',
          'POINT', dec.getPoint() if op in (dec.POINT, dec.POINT_EXT) else '',
          'VIA', dec.getTechVia().getName() if op == dec.TECH_VIA else '')
    if op == dec.END_DECODE:
        break
via = db.getTech().findVia('VIA23')
print('VIAS', [(v.getName(), [(b.getTechLayer().getName(), b.xMin(), b.yMin(), b.xMax(), b.yMax()) for b in v.getBoxes()]) for v in list(db.getTech().getVias())[:2]])
print('HELP', wire.getShape.__doc__, wire.getSegment.__doc__, wire.getViaBoxes.__doc__)
for method in ['length', 'getOpcode', 'getData']:
    try:
        value = getattr(wire, method)()
        print('WIRE_ENCODING', method, type(value).__name__, str(value)[:180])
    except TypeError as e:
        print('WIRE_ENCODING', method, str(e))
for swire in block.findNet('VGND').getSWires():
    for box in swire.getWires():
        if box.xMin() <= 916900 and box.xMax() >= 916700 and box.yMin() <= 555805 and box.yMax() >= 555515:
            print('PDN_BOX_API', [v for v in dir(box) if 'Via' in v])
            print('PDN_BOX', box.isVia(), box.getViaXY() if box.isVia() else '',
                  box.getTechVia().getName() if box.getTechVia() else '')
