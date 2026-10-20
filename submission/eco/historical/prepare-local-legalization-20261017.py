"""Permit only nearby combinational cells to make room for measured-net ECOs."""
import json
from pathlib import Path
import shutil
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
OLD = ROOT/'runs/cmos5l-load-isolation-v3-20261017'
RUN = ROOT/'runs/cmos5l-load-isolation-local-20261017'
assert not RUN.exists()
(RUN/'prepared').mkdir(parents=True)
for name in ['original-instances.json','original-route-hashes.json']:
    shutil.copyfile(OLD/'prepared'/name,RUN/'prepared'/name)
manifest = json.loads((OLD/'TRIAL-MANIFEST.json').read_text())
db = odb.dbDatabase.create()
odb.read_db(db,str(OLD/'prepared/unlegalized.odb'))
block = db.getChip().getBlock()
targets = [op['requested_xy_dbu'] for op in manifest['operations']]
unlocked = []
for inst in block.getInsts():
    name = inst.getName()
    master = inst.getMaster().getName()
    if name.startswith('eco_load_') or name.startswith(('clk','hold')) or any(s in master for s in ['dfr','dff','latch','antenna','tie','decap','tap']):
        continue
    b = inst.getBBox()
    center = [(b.xMin()+b.xMax())//2,(b.yMin()+b.yMax())//2]
    if any(abs(center[0]-p[0])<=14000 and abs(center[1]-p[1])<=8000 for p in targets):
        inst.setPlacementStatus('PLACED')
        unlocked.append(name)
odb.write_db(db,str(RUN/'prepared/unlegalized.odb'))
manifest['locally_movable_instances'] = sorted(unlocked)
manifest['policy'] = '92 added buffers/delay cells on 67 measured nets; only combinational cells within 14um x 8um of requested insertions may move; sequential/clock/hold/diode cells remain fixed; preserve all unselected routes'
manifest['verification'] = 'PENDING local legalization and connectivity/movement/route invariants'
manifest['predecessor_preparation'] = str(OLD)
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
shutil.copyfile(ROOT/'.local-cmos5l/cmos5l-load-isolation-v3-20261017.json',ROOT/'.local-cmos5l'/f'{RUN.name}.json')
print(json.dumps({'trial':str(RUN),'locally_movable':len(unlocked),'fixed_original':manifest['original_functional_instances']-len(unlocked),
    'buffer4_width_um':db.findMaster('sg13cmos5l_buf_4').getWidth()/1000},indent=2))
