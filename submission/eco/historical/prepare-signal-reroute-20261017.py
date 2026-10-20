"""Same measured ECO; release signal routes after two failed fixed-route GRTs."""
import collections
import hashlib
import json
from pathlib import Path
import shutil
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
OLD=ROOT/'runs/cmos5l-load-isolation-decap-slots-20261017'
RUN=ROOT/'runs/cmos5l-load-isolation-signal-reroute-20261017'
if RUN.exists():
    assert not (RUN/'TRIAL-MANIFEST.json').exists() and not (RUN/'prepared/legalized.odb').exists(), 'Candidate already written'
else:
    (RUN/'prepared').mkdir(parents=True)
for name in ['original-instances.json','original-route-hashes.json']:
    target=RUN/'prepared'/name
    if target.exists():
        assert hashlib.sha256(target.read_bytes()).digest()==hashlib.sha256((OLD/'prepared'/name).read_bytes()).digest()
    else:
        shutil.copyfile(OLD/'prepared'/name,target)
manifest=json.loads((OLD/'TRIAL-MANIFEST.json').read_text())
for key in ['launcher_pid','launched_at','prepared_odb_sha256']:
    manifest.pop(key,None)
db=odb.dbDatabase.create()
odb.read_db(db,str(OLD/'prepared/tt_um_chimaera.odb'))
block=db.getChip().getBlock()
root_clock=block.findBTerm('clk').getNet()
clock_names={root_clock.getName()}
queue=collections.deque([root_clock])
clock_sinks=[]
clock_dummy_loads=[]
while queue:
    net=queue.popleft()
    for t in net.getITerms():
        if t.getIoType()!='INPUT':
            continue
        inst=t.getInst()
        pin=t.getMTerm().getName()
        if inst.getMaster().getName()=='sg13cmos5l_antennanp':
            continue
        if pin=='CLK' and inst.getMaster().getName().startswith('sg13cmos5l_df'):
            clock_sinks.append(inst.getName())
            continue
        assert inst.getMaster().getName().startswith(('sg13cmos5l_buf_','sg13cmos5l_inv_')),('Unexpected clock topology',inst.getName(),pin)
        for output in inst.getITerms():
            if output.getIoType()=='OUTPUT' and output.getSigType()=='SIGNAL':
                next_net=output.getNet()
                if next_net is None:
                    clock_dummy_loads.append(inst.getName())
                    continue
                if next_net.getName() not in clock_names:
                    clock_names.add(next_net.getName())
                    queue.append(next_net)
all_clock_sinks={i.getName() for i in block.getInsts() if i.findITerm('CLK')}
assert set(clock_sinks)==all_clock_sinks,('Untraced clock sinks',sorted(all_clock_sinks-set(clock_sinks)))
clock_names.update(n.getName() for n in block.getNets() if n.getSigType()=='CLOCK' or n.getName().startswith(('clk','clock')))
removed={}
protected={}
for n in block.getNets():
    w=n.getWire()
    if not w:
        continue
    digest=hashlib.sha256(json.dumps([(w.getOpcode(i),w.getData(i)) for i in range(w.length())],sort_keys=True).encode()).hexdigest()
    if n.isSpecial() or n.getSigType() in {'POWER','GROUND'} or n.getName() in clock_names:
        protected[n.getName()]=digest
        continue
    assert n.getSigType()=='SIGNAL',n.getName()
    removed[n.getName()]=digest
    odb.dbWire.destroy(w)
odb.write_db(db,str(RUN/'prepared/legalized.odb'))
manifest['parent_trial']=str(OLD)
manifest['parent_manifest_sha256']=hashlib.sha256((OLD/'TRIAL-MANIFEST.json').read_bytes()).hexdigest()
manifest['signal_route_release_hashes']=removed
manifest['protected_clock_route_hashes']=protected
manifest['traced_clock_nets']=sorted(clock_names)
manifest['traced_sequential_clock_sinks']=len(clock_sinks)
manifest['retained_clock_dummy_loads']=clock_dummy_loads
manifest['touched_original_nets']=sorted(set(manifest['touched_original_nets'])|set(removed))
manifest['policy']='Same measured 92-cell ECO, no original signal-cell movement; release data/signal wiring for official GRT after fixed-route trials failed at overflow 525 and 1616; retain traced clock tree routes, all clock sinks, special power routing and original constraints/config'
manifest['verification']='PENDING independent verification of topology/placement and retained routes'
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
shutil.copyfile(ROOT/'.local-cmos5l/cmos5l-load-isolation-decap-slots-20261017.json',ROOT/'.local-cmos5l'/f'{RUN.name}.json')
print(json.dumps({'trial':str(RUN),'released_signal_routes':len(removed),'protected_routes':len(protected),'clock_nets_traced':len(clock_names),'sequential_clock_sinks':len(clock_sinks)},indent=2))
