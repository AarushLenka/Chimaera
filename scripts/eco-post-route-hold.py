"""OpenROAD Python: isolate measured hold pins or fanout logic-load groups.

Creates a new checkpoint, using physical-only filler/decap slots. It does not
route, alter constraints, move existing logic, or declare signoff.
"""
import collections
import hashlib
import json
import math
import os
from pathlib import Path
import re
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
WORK = Path(os.environ['CHIMAERA_ECO_WORK']).resolve()
PARENT = Path(os.environ['CHIMAERA_PARENT_SCREEN']).resolve()
assert WORK.is_relative_to(ROOT / '.local-cmos5l') and PARENT.is_relative_to(ROOT / '.local-cmos5l')
WORK.mkdir(exist_ok=False)
(WORK / 'executed-eco.py').write_bytes(Path(__file__).read_bytes())
summary = json.loads((PARENT / 'SCREEN-RESULT.json').read_text())
state = json.loads(Path(summary['state']).read_text())
source = Path(state['odb'])
def sha(p):
    with p.open('rb') as s: return hashlib.file_digest(s, 'sha256').hexdigest()
def digest(v): return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
assert sha(source) == summary['odb_sha256']
targets = {}
reports = []
kind = os.environ.get('CHIMAERA_ECO_KIND','hold')
assert kind in {'hold','fanout','combined'}
for corner, metrics in summary['corners'].items():
    assert metrics['timing__setup_vio__count'] == 0
    for category in (('fanout','hold') if kind=='combined' else (kind,)):
        report = PARENT / 'estimated-all-corner-screen' / corner / ('violator_list.rpt' if category=='hold' else 'checks.rpt')
        if category=='hold':
            found = re.findall(r'\[hold reg-reg\]\s+\S+\s+->\s+(\S+)\s+:\s+(-?[0-9.]+)', report.read_text())
            assert len(found) == metrics['timing__hold_vio__count']
            assert all(-0.05 < float(slack) < 0 for _,slack in found)
        else:
            found = re.findall(r'^\s*(\S+)\s+8\s+(\d+)\s+[^\n]*\(VIOLATED\)', report.read_text(),re.M)
            assert len(found)==metrics['design__max_fanout_violation__count']
            assert all(8<int(n)<=24 for _,n in found)
        for pin, slack in found:
            key=(category,pin); targets[key] = min(float(slack), targets.get(key, 0))
        reports.append(dict(path=str(report),sha256=sha(report)))
assert 0 < len(targets) <= 32
db=odb.dbDatabase.create(); odb.read_db(db,str(source)); b=db.getChip().getBlock()
def rect(box): return [box.xMin(),box.yMin(),box.xMax(),box.yMax()]
def physical(i): return i.getMaster().getName().startswith(('sg13cmos5l_fill_','sg13cmos5l_decap_')) and all(t.getSigType() in {'POWER','GROUND'} for t in i.getITerms())
def cells(): return {i.getName(): [i.getMaster().getName(),i.getOrigin(),i.getOrient(),i.getPlacementStatus(),{t.getMTerm().getName():t.getNet().getName() if t.getNet() else None for t in i.getITerms()}] for i in b.getInsts()}
def wires(): return {n.getName(): digest([(n.getWire().getOpcode(k),n.getWire().getData(k)) for k in range(n.getWire().length())]) if n.getWire() else None for n in b.getNets()}
original,original_wires=cells(),wires()
assert rect(b.getDieArea()) == [0,0,1289280,710640]
master=db.findMaster('sg13cmos5l_buf_2')
width,height,site=master.getWidth(),master.getHeight(),master.getSite().getWidth()
slots=collections.defaultdict(list); occupants=collections.defaultdict(list)
for i in b.getInsts():
    box=rect(i.getBBox()); occupants[box[1]].append((i.getName(),box,physical(i)))
for row in b.getRows():
    box=rect(row.getBBox()); lo=box[0]
    for _,cell_box,is_physical in sorted(occupants[box[1]],key=lambda c:c[1][0]):
        if is_physical or cell_box[2]<=box[0] or cell_box[0]>=box[2]: continue
        if cell_box[0]>lo: slots[(box[1],box[3])].append([lo,min(cell_box[0],box[2])])
        lo=max(lo,cell_box[2])
    if lo<box[2]: slots[(box[1],box[3])].append([lo,box[2]])
orients={r.getBBox().yMin():r.getOrient() for r in b.getRows()}
removed=set(); operations=[]; parents={}; touched=set()
jobs=[]
for (category,pin),slack in sorted(targets.items()):
    name,port=pin.rsplit('/',1); terminal=b.findInst(name).findITerm(port)
    net=terminal.getNet(); assert net.getSigType()=='SIGNAL'
    if category=='hold':
        assert port=='D' and terminal.getInst().getMaster().getName()=='sg13cmos5l_dfrbpq_1'
        groups=[[terminal]]
    else:
        assert terminal.getIoType()=='OUTPUT'
        all_sinks=[t for t in net.getITerms() if t.getIoType()=='INPUT']
        def xy(t):
            box=rect(t.getInst().getBBox()); return [(box[0]+box[2])//2,(box[1]+box[3])//2]
        if os.environ.get('CHIMAERA_FANOUT_STRATEGY')=='headroom':
            if os.environ.get('CHIMAERA_KEEP_SOURCE_DIODES')=='1':
                diodes=[t for t in all_sinks if t.getInst().getMaster().getName()=='sg13cmos5l_antennanp']
                retained=sorted(diodes,key=lambda t:(sum(abs(x-y) for x,y in zip(xy(t),xy(terminal))),t.getInst().getName()))[:2]
                all_sinks=[t for t in all_sinks if t not in retained]
            else: retained=[]
            axis=max((0,1),key=lambda a:max(xy(t)[a] for t in all_sinks)-min(xy(t)[a] for t in all_sinks))
            ordered=sorted(all_sinks,key=lambda t:(xy(t)[axis],xy(t)[1-axis],t.getInst().getName(),t.getMTerm().getName()))
            count=math.ceil(len(ordered)/4)
            groups=[ordered[i*len(ordered)//count:(i+1)*len(ordered)//count] for i in range(count)]
            assert all(len(g)<=4 for g in groups) and len(groups)+len(retained)<=8
        else:
            logic=[t for t in all_sinks if t.getInst().getMaster().getName()!='sg13cmos5l_antennanp']
            count=len(all_sinks)-7
            assert 2<=count<=5 and len(logic)>=count, (pin,len(all_sinks),len(logic))
            choices=[sorted(logic,key=lambda t:(sum(abs(x-y) for x,y in zip(xy(t),xy(seed))),t.getInst().getName(),t.getMTerm().getName()))[:count] for seed in logic]
            groups=[min(choices,key=lambda g:(sum(max(xy(t)[axis] for t in g)-min(xy(t)[axis] for t in g) for axis in (0,1)),sorted(t.getInst().getName()+'/'+t.getMTerm().getName() for t in g)))]
    jobs.extend((category,pin,slack,group,net) for group in groups)
for category,pin,slack,group,net in jobs:
    if category=='hold': net=group[0].getNet()
    master=db.findMaster('sg13cmos5l_dlygate4sd1_1' if category=='hold' else 'sg13cmos5l_buf_2')
    width,height,site=master.getWidth(),master.getHeight(),master.getSite().getWidth()
    centers=[]
    for sink in group:
        box=rect(sink.getInst().getBBox()); centers.append(((box[0]+box[2])//2,(box[1]+box[3])//2))
    cx,cy=[sum(p[axis] for p in centers)//len(centers) for axis in (0,1)]
    options=[]
    for (y,top),spans in slots.items():
        if top-y != height: continue
        for idx,(lo,hi) in enumerate(spans):
            if hi-lo<width: continue
            x=max(lo,min(lo+round((cx-width//2-lo)/site)*site,hi-width))
            dist=abs(x+width//2-cx)+abs(y+height//2-cy)
            if dist<=100000: options.append((dist,y,top,idx,x))
    assert options, f'No unoccupied or physical-only slot within 100 um of {pin}'
    dist,y,top,idx,x=min(options); lo,hi=slots[(y,top)].pop(idx)
    slots[(y,top)].extend([[a,z] for a,z in ((lo,x),(x+width,hi)) if z>a])
    for old,bb,is_physical in occupants[y]:
        if old not in removed and bb[0]<x+width and bb[2]>x:
            assert is_physical,old
            removed.add(old); odb.dbInst.destroy(b.findInst(old))
    cell_name=f'eco_routed_{category}_{summary["odb_sha256"][:8]}_{len(operations)}'
    assert b.findInst(cell_name) is None,cell_name
    inst=odb.dbInst.create(b,master,cell_name); inst.setOrient(orients[y]); inst.setLocation(x,y); inst.setPlacementStatus('PLACED')
    new=odb.dbNet.create(b,cell_name+'_net'); new.setSigType('SIGNAL')
    inst.findITerm('A').connect(net); inst.findITerm('X').connect(new)
    for sink in group: sink.connect(new)
    for t in inst.getITerms():
        if t.getSigType() in {'POWER','GROUND'}: t.connect(b.findNet('VPWR' if t.getSigType()=='POWER' else 'VGND'))
    parents[new.getName()]=net.getName(); touched.add(net.getName())
    operations.append(dict(instance=cell_name,master=master.getName(),source_net=net.getName(),sinks=[t.getInst().getName()+'/'+t.getMTerm().getName() for t in group],origin=list(inst.getOrigin()),orient=inst.getOrient(),measured_pin=pin,measured_slack_ns=slack if category=='hold' else None,displacement_dbu=dist))
for net in touched:
    n=b.findNet(net)
    if n.getWire(): odb.dbWire.destroy(n.getWire())
after=cells()
def logical(name):
    while name in parents: name=parents[name]
    return name
for name,attrs in original.items():
    if name in removed: continue
    actual=after[name]; assert actual[:4]==attrs[:4],name
    assert {p:logical(n) for p,n in actual[4].items()}==attrs[4],name
after_wires=wires()
for n,h in original_wires.items():
    if n not in touched: assert after_wires.get(n)==h,n
if os.environ.get('CHIMAERA_REMOVE_PHYSICAL_ONLY')=='1':
    # The pinned antenna-repair contract requires filler instances removed.
    # The ordinary flow's later FillInsertion step restores them after DRT.
    for inst in list(b.getInsts()):
        if physical(inst):
            removed.add(inst.getName()); odb.dbInst.destroy(inst)
assert all(len([t for t in n.getITerms() if t.getIoType()=='INPUT'])<=8 for n in b.getNets() if not n.isSpecial())
prepared=WORK/'prepared'; prepared.mkdir()
odb.write_db(db,str(prepared/'tt_um_chimaera.odb')); odb.write_def(b,str(prepared/'tt_um_chimaera.def'))
(WORK/'PLAN.json').write_text(json.dumps(dict(boundary='UNROUTED_MEASURED_'+kind.upper()+'_ECO',source_state=summary['state'],source_odb_sha256=sha(source),prepared_odb_sha256=sha(prepared/'tt_um_chimaera.odb'),operations=operations,reports=reports,removed_physical_only=sorted(removed),new_net_parents=parents),indent=2)+'\n')
assert sha(source)==summary['odb_sha256']
print(json.dumps(dict(added_cells=len(operations),kind=kind,removed_physical_cells=len(removed))))
