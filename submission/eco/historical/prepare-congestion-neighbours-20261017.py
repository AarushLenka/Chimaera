"""Release only report-selected retained routes around failed ECO gcells."""
import hashlib
import json
from pathlib import Path
import shutil
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
OLD=ROOT/'runs/cmos5l-load-isolation-decap-slots-20261017'
RUN=ROOT/'runs/cmos5l-load-isolation-neighbours-20261017'
PLAN=OLD/'congestion-diagnostic-official/neighbour-plan.json'
plan=json.loads(PLAN.read_text())
assert plan['summary']['summed_marker_overflow']==525
assert plan['summary']['uncovered_marker_units']==0
assert len(plan['selected_nets'])==200
assert not RUN.exists()
(RUN/'prepared').mkdir(parents=True)
for name in ['original-instances.json','original-route-hashes.json']:
    shutil.copyfile(OLD/'prepared'/name,RUN/'prepared'/name)
manifest=json.loads((OLD/'TRIAL-MANIFEST.json').read_text())
for key in ['launcher_pid','launched_at']:
    manifest.pop(key,None)
db=odb.dbDatabase.create()
source=OLD/'prepared/tt_um_chimaera.odb'
odb.read_db(db,str(source))
block=db.getChip().getBlock()
removed={}
for name in plan['selected_nets']:
    net=block.findNet(name)
    assert net and net.getWire() and not net.isSpecial() and net.getSigType()=='SIGNAL' and not name.startswith(('clk','clock'))
    wire=net.getWire()
    removed[name]=hashlib.sha256(json.dumps([(wire.getOpcode(i),wire.getData(i)) for i in range(wire.length())],sort_keys=True).encode()).hexdigest()
    odb.dbWire.destroy(wire)
odb.write_db(db,str(RUN/'prepared/legalized.odb'))
manifest['parent_trial']=str(OLD)
manifest['parent_manifest_sha256']=hashlib.sha256((OLD/'TRIAL-MANIFEST.json').read_bytes()).hexdigest()
manifest['neighbour_plan_sha256']=hashlib.sha256(PLAN.read_bytes()).hexdigest()
manifest['additional_released_route_hashes']=removed
manifest['neighbour_selection']=plan['summary']
manifest['touched_original_nets']=sorted(set(manifest['touched_original_nets'])|set(plan['selected_nets']))
manifest['policy']='Same 92-cell ECO and fixed original signal-cell placement; additionally release precisely 200 retained signal routes selected by exact failed GRT gcell geometry; no topology, placement, clock/power route or config changes'
manifest['verification']='PENDING independent verification against original routed baseline'
manifest.pop('prepared_odb_sha256',None)
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
shutil.copyfile(PLAN,RUN/'neighbour-plan.json')
shutil.copyfile(ROOT/'.local-cmos5l/cmos5l-load-isolation-decap-slots-20261017.json',ROOT/'.local-cmos5l'/f'{RUN.name}.json')
print(json.dumps({'trial':str(RUN),'additional_released_nets':len(removed),'total_changed_original_nets':len(manifest['touched_original_nets'])},indent=2))
