"""OpenROAD Python: bounded in-process antenna/fanout ECO, never signoff.

The calling LibreLane step supplies the pinned, unchanged Tcl environment.
Keep the router alive across antenna insertion and fanout edits, avoiding a
full reroute or guide-reload between those dependent operations.
"""
import collections
import hashlib
import json
import math
import os
from pathlib import Path
import odb
from openroad import Design, Tech

tech=Tech()
design=Design(tech)
def tcl(command):
    response=design.evalTclString('set chimaera_code [catch {\n'+command+'\n} chimaera_result]; format "%d\\n%s" $chimaera_code $chimaera_result')
    code,result=response.split('\n',1)
    if code!='0': raise RuntimeError(result)
    return result
tcl('source $::env(_TCL_ENV_IN)')
tcl('source $::env(SCRIPTS_DIR)/openroad/common/io.tcl')
tcl('read_current_odb')
b=design.getBlock()
work=Path(os.environ['STEP_DIR'])
def rect(box): return [box.xMin(),box.yMin(),box.xMax(),box.yMax()]
def cells(): return {i.getName():dict(master=i.getMaster().getName(),origin=list(i.getOrigin()),orient=i.getOrient(),pins={p.getMTerm().getName():p.getNet().getName() if p.getNet() else None for p in i.getITerms()}) for i in b.getInsts()}
original=cells()
assert rect(b.getDieArea())==[0,0,1289280,710640]
assert float(tcl('set ::env(CLOCK_PERIOD)'))==20 and tcl('set ::env(GRT_ALLOW_CONGESTION)')=='0'
assert not any(i.getMaster().getName().startswith(('sg13cmos5l_fill_','sg13cmos5l_decap_')) for i in b.getInsts())
tcl('set_propagated_clock [all_clocks]')
tcl('source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl')
tcl('source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl')
tcl('set_macro_extension $::env(GRT_MACRO_EXTENSION)')
tcl('global_route -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -verbose')
parents={}; operations=[]; progress=[]
master=next(i.getMaster() for i in b.getInsts() if i.getMaster().getName()=='sg13cmos5l_buf_2')
width,height,site=master.getWidth(),master.getHeight(),master.getSite().getWidth()
orients={r.getBBox().yMin():r.getOrient() for r in b.getRows()}
def xy(pin):
    box=rect(pin.getInst().getBBox()); return [(box[0]+box[2])//2,(box[1]+box[3])//2]
def write_record(status):
    (work/'COUPLED-ECO.json').write_text(json.dumps(dict(boundary='BOUNDED_ESTIMATED_ECO_NOT_SIGNOFF',status=status,progress=progress,operations=operations,new_net_parents=parents),indent=2)+'\n')
previous=10**9
for iteration in range(4):
    tcl('repair_antennas sg13cmos5l_antennanp -iterations $::env(GRT_ANTENNA_REPAIR_ITERS) -ratio_margin $::env(GRT_ANTENNA_REPAIR_MARGIN)')
    targets=[]
    for net in b.getNets():
        if net.isSpecial(): continue
        sinks=[p for p in net.getITerms() if p.getIoType()=='INPUT']
        if len(sinks)>8:
            assert net.getSigType()=='SIGNAL', 'Clock fanout changed'
            targets.append((net,sinks))
    progress.append(dict(iteration=iteration,fanout_nets=len(targets),max_loads=max([len(p) for _,p in targets],default=0)))
    write_record('MEASURED')
    if not targets: break
    assert len(targets)<previous and iteration<3, 'Stop at progress or three-repair bound'
    previous=len(targets)
    # Build free intervals from legal rows. Existing functional cells and
    # newly inserted diodes are obstacles; no original cell is moved here.
    occupants=collections.defaultdict(list)
    for inst in b.getInsts():
        box=rect(inst.getBBox()); occupants[box[1]].append(box)
    slots=collections.defaultdict(list)
    for row in b.getRows():
        box=rect(row.getBBox()); lo=box[0]
        for cell in sorted(occupants[box[1]]):
            if cell[2]<=box[0] or cell[0]>=box[2]: continue
            if cell[0]>lo: slots[(box[1],box[3])].append([lo,min(cell[0],box[2])])
            lo=max(lo,cell[2])
        if lo<box[2]: slots[(box[1],box[3])].append([lo,box[2]])
    tcl('global_route -start_incremental -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -verbose')
    for net,sinks in sorted(targets,key=lambda item:item[0].getName()):
        drivers=[p for p in net.getITerms() if p.getIoType()=='OUTPUT']
        assert len(drivers)==1 and not list(net.getBTerms()) and len(sinks)<=32
        diodes=[p for p in sinks if p.getInst().getMaster().getName()=='sg13cmos5l_antennanp']
        retained=sorted(diodes,key=lambda p:(sum(abs(x-y) for x,y in zip(xy(p),xy(drivers[0]))),p.getInst().getName()))[:2]
        remaining=[p for p in sinks if p not in retained]
        axis=max((0,1),key=lambda k:max(xy(p)[k] for p in remaining)-min(xy(p)[k] for p in remaining))
        ordered=sorted(remaining,key=lambda p:(xy(p)[axis],xy(p)[1-axis],p.getInst().getName(),p.getMTerm().getName()))
        count=math.ceil(len(ordered)/4)
        assert count+len(retained)<=8
        for idx in range(count):
            group=ordered[idx*len(ordered)//count:(idx+1)*len(ordered)//count]
            center=[sum(xy(p)[k] for p in group)//len(group) for k in (0,1)]
            options=[]
            for (y,top),spans in slots.items():
                if top-y!=height: continue
                for si,(lo,hi) in enumerate(spans):
                    if hi-lo<width: continue
                    x=max(lo,min(lo+round((center[0]-width//2-lo)/site)*site,hi-width))
                    distance=abs(x+width//2-center[0])+abs(y+height//2-center[1])
                    if distance<=100000: options.append((distance,y,top,si,x))
            assert options, 'No legal unoccupied slot within 100 um'
            distance,y,top,si,x=min(options); lo,hi=slots[(y,top)].pop(si)
            slots[(y,top)].extend([[a,z] for a,z in ((lo,x),(x+width,hi)) if z>a])
            name=f'eco_coupled_20261020_{len(operations)}'
            assert b.findInst(name) is None
            inst=odb.dbInst.create(b,master,name); inst.setOrient(orients[y]); inst.setLocation(x,y); inst.setPlacementStatus('PLACED')
            new=odb.dbNet.create(b,name+'_net'); new.setSigType('SIGNAL')
            inst.findITerm('A').connect(net); inst.findITerm('X').connect(new)
            inst.findITerm('VDD').connect(b.findNet('VPWR')); inst.findITerm('VSS').connect(b.findNet('VGND'))
            pins=[p.getInst().getName()+'/'+p.getMTerm().getName() for p in group]
            for pin in group: pin.connect(new)
            parents[new.getName()]=net.getName()
            operations.append(dict(instance=name,master=master.getName(),source_net=net.getName(),sinks=pins,origin=list(inst.getOrigin()),orient=inst.getOrient(),displacement_dbu=distance))
            assert len(operations)<=128
    tcl('check_placement -verbose')
    tcl('global_route -end_incremental -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -verbose')
else: raise AssertionError('Finite repair bound exceeded')
def logical(name):
    while name in parents: name=parents[name]
    return name
after=cells()
for name,cell in original.items():
    assert name in after and cell['master']==after[name]['master']
    assert {p:logical(n) for p,n in after[name]['pins'].items()}==cell['pins'],name
assert all(i in original or after[i]['master']=='sg13cmos5l_antennanp' or i in {o['instance'] for o in operations} for i in after)
tcl('check_placement -verbose')
tcl('source $::env(SCRIPTS_DIR)/openroad/common/set_rc.tcl')
tcl('estimate_parasitics -global_routing')
tcl('write_views')
write_record('FANOUT_ZERO_REQUIRES_INDEPENDENT_STA_ANTENNA_AND_SIGNOFF')
