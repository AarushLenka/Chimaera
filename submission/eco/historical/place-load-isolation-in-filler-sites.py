"""Place ECO cells into proven vacant baseline filler-site intervals."""
import json
from pathlib import Path
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
RUN = ROOT/'runs/cmos5l-load-isolation-v3-20261017'
PREP = RUN/'prepared'
db = odb.dbDatabase.create()
odb.read_db(db, str(PREP/'unlegalized.odb'))
block = db.getChip().getBlock()
source_db = odb.dbDatabase.create()
odb.read_db(source_db, str(ROOT/'runs/cmos5l-single-wire-20261016/final/odb/tt_um_chimaera.odb'))
source = source_db.getChip().getBlock()
manifest = json.loads((RUN/'TRIAL-MANIFEST.json').read_text())
original = json.loads((PREP/'original-instances.json').read_text())
rows = {}
for inst in source.getInsts():
    if inst.getMaster().getName() in {'sg13cmos5l_fill_1','sg13cmos5l_fill_2'}:
        box = inst.getBBox()
        rows.setdefault((box.yMin(), box.yMax(), inst.getOrient()), []).append((box.xMin(),box.xMax()))
slots = []
for (ymin,ymax,orient), intervals in sorted(rows.items()):
    merged = []
    for lo,hi in sorted(intervals):
        if merged and merged[-1][1] == lo:
            merged[-1][1] = hi
        else:
            merged.append([lo,hi])
    slots.extend({'lo':lo,'hi':hi,'ymin':ymin,'ymax':ymax,'orient':orient} for lo,hi in merged)
print('FILLER_INTERVALS',len(slots),'MAX_WIDTH_UM',max(s['hi']-s['lo'] for s in slots)/1000,flush=True)
placements = []
for op in manifest['operations']:
    inst = block.findInst(op['instance'])
    width = inst.getMaster().getWidth()
    height = inst.getMaster().getHeight()
    site = inst.getMaster().getSite().getWidth()
    target_x,target_y = op['requested_xy_dbu']
    choices = []
    for idx,slot in enumerate(slots):
        if slot['hi']-slot['lo'] < width or slot['ymax']-slot['ymin'] != height:
            continue
        x = slot['lo'] + round((target_x-slot['lo'])/site)*site
        x = max(slot['lo'],min(x,slot['hi']-width))
        distance = abs(x+width//2-target_x)+abs((slot['ymin']+slot['ymax'])//2-target_y)
        choices.append((distance,idx,x))
    assert choices, op
    distance,idx,x = min(choices)
    slot = slots.pop(idx)
    inst.setOrient(slot['orient'])
    inst.setLocation(x,slot['ymin'])
    inst.setPlacementStatus('PLACED')
    b = inst.getBBox()
    assert [b.xMin(),b.yMin(),b.xMax(),b.yMax()] == [x,slot['ymin'],x+width,slot['ymax']], op
    placements.append({'instance':inst.getName(),'bbox':[b.xMin(),b.yMin(),b.xMax(),b.yMax()],
        'orient':inst.getOrient(),'distance_from_request_um':distance/1000,
        'vacant_baseline_filler_interval':[slot['lo'],slot['ymin'],slot['hi'],slot['ymax']]})
    for lo,hi in [(slot['lo'],x),(x+width,slot['hi'])]:
        if hi>lo:
            slots.append(dict(slot,lo=lo,hi=hi))
for name, expected in original.items():
    block.findInst(name).setPlacementStatus(expected['status'])
assert not (PREP/'manual-legalized.odb').exists()
odb.write_db(db,str(PREP/'manual-legalized.odb'))
(PREP/'filler-site-placements.json').write_text(json.dumps(placements,indent=2)+'\n')
print(json.dumps({'placed':len(placements),'max_distance_um':max(p['distance_from_request_um'] for p in placements)},indent=2))
