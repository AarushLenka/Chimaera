"""Replace selected physical-only decaps by ECO buffers without moving logic."""
import json
from pathlib import Path
import shutil
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
OLD=ROOT/'runs/cmos5l-load-isolation-v3-20261017'
RUN=ROOT/'runs/cmos5l-load-isolation-decap-slots-20261017'
assert not RUN.exists()
(RUN/'prepared').mkdir(parents=True)
original=json.loads((OLD/'prepared/original-instances.json').read_text())
manifest=json.loads((OLD/'TRIAL-MANIFEST.json').read_text())
db=odb.dbDatabase.create()
odb.read_db(db,str(OLD/'prepared/unlegalized.odb'))
block=db.getChip().getBlock()
source_db=odb.dbDatabase.create()
odb.read_db(source_db,str(ROOT/'runs/cmos5l-single-wire-20261016/final/odb/tt_um_chimaera.odb'))
source=source_db.getChip().getBlock()
byrow={}
for i in source.getInsts():
    if i.getMaster().getName().startswith(('sg13cmos5l_decap_','sg13cmos5l_fill_')):
        assert all(t.getSigType() in {'POWER','GROUND'} for t in i.getITerms()),i.getName()
        b=i.getBBox()
        byrow.setdefault((b.yMin(),b.yMax()),[]).append((b.xMin(),b.xMax(),i.getName() if 'decap' in i.getMaster().getName() else None))
row_orients={r.getBBox().yMin():r.getOrient() for r in source.getRows()}
slots=[]
for (ymin,ymax),intervals in byrow.items():
    merged=[]
    for lo,hi,name in sorted(intervals):
        if merged and merged[-1]['hi']==lo:
            merged[-1]['hi']=hi
            if name:
                merged[-1]['decaps'].append(name)
        else:
            merged.append({'lo':lo,'hi':hi,'ymin':ymin,'ymax':ymax,'orient':row_orients[ymin],'decaps':[name] if name else []})
    slots.extend(merged)
print('AVAILABLE_PHYSICAL_ONLY_INTERVALS',len(slots),'MAX_WIDTH_UM',max(s['hi']-s['lo'] for s in slots)/1000,flush=True)
removed=[]
placements=[]
for op in manifest['operations']:
    i=block.findInst(op['instance'])
    w,h=i.getMaster().getWidth(),i.getMaster().getHeight()
    tx,ty=op['requested_xy_dbu']
    site=i.getMaster().getSite().getWidth()
    choices=[]
    for idx,s in enumerate(slots):
        if s['hi']-s['lo']<w or s['ymax']-s['ymin']!=h:
            continue
        x=s['lo']+round((tx-w//2-s['lo'])/site)*site
        x=max(s['lo'],min(x,s['hi']-w))
        distance=abs(x+w//2-tx)+abs(s['ymin']+h//2-ty)
        choices.append((distance,idx,x))
    assert choices,op
    distance,idx,x=min(choices)
    s=slots.pop(idx)
    for name in s['decaps']:
        old=block.findInst(name)
        assert old
        removed.append({'instance':name,**original.pop(name)})
        odb.dbInst.destroy(old)
    i.setOrient(s['orient'])
    i.setLocation(x,s['ymin'])
    i.setPlacementStatus('PLACED')
    b=i.getBBox()
    assert [b.xMin(),b.yMin(),b.xMax(),b.yMax()]==[x,s['ymin'],x+w,s['ymax']]
    placements.append({'instance':i.getName(),'bbox':[b.xMin(),b.yMin(),b.xMax(),b.yMax()],
        'decap_footprint':s,'distance_from_request_um':distance/1000})
    for lo,hi in [(s['lo'],x),(x+w,s['hi'])]:
        if hi>lo:
            slots.append(dict(s,lo=lo,hi=hi,decaps=[]))
for name,expected in original.items():
    block.findInst(name).setPlacementStatus(expected['status'])
manifest['removed_decaps']=removed
manifest['decap_footprint_placements']=placements
manifest['original_functional_instances']=len(original)
manifest['policy']='92 added cells on 67 measured nets, placed only within removed physical-only decap footprints; every original signal cell master, connectivity modulo buffers, placement/orientation/status stays unchanged; retain all unaffected raw wires and special routes'
manifest['verification']='PENDING independent connectivity/placement/route verification'
manifest['predecessor_preparation']=str(OLD)
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
(RUN/'prepared/original-instances.json').write_text(json.dumps(original,sort_keys=True)+'\n')
shutil.copyfile(OLD/'prepared/original-route-hashes.json',RUN/'prepared/original-route-hashes.json')
shutil.copyfile(ROOT/'.local-cmos5l/cmos5l-load-isolation-v3-20261017.json',ROOT/'.local-cmos5l'/f'{RUN.name}.json')
odb.write_db(db,str(RUN/'prepared/legalized.odb'))
print(json.dumps({'placed':len(placements),'removed_decaps':len(removed),'max_distance_um':max(p['distance_from_request_um'] for p in placements),'trial':str(RUN)},indent=2))
