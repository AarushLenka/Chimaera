"""Insert into rows by consuming nearby whitespace, with pinned cell boundaries."""
import bisect
import json
from pathlib import Path
import shutil
import odb

ROOT = Path('/home/aarushlenka/GitRepos/Chimaera')
OLD = ROOT/'runs/cmos5l-load-isolation-v3-20261017'
RUN = ROOT/'runs/cmos5l-load-isolation-packed-20261017'
assert not RUN.exists()
(RUN/'prepared').mkdir(parents=True)
for name in ['original-instances.json','original-route-hashes.json']:
    shutil.copyfile(OLD/'prepared'/name,RUN/'prepared'/name)
original = json.loads((RUN/'prepared/original-instances.json').read_text())
manifest = json.loads((OLD/'TRIAL-MANIFEST.json').read_text())
db = odb.dbDatabase.create()
odb.read_db(db,str(OLD/'prepared/unlegalized.odb'))
block = db.getChip().getBlock()
added = {o['instance'] for o in manifest['operations']}

def movable(i):
    name = i.getName()
    return name not in added and not name.startswith(('clk','hold')) and not any(s in i.getMaster().getName() for s in ['dfr','dff','latch','antenna','tie','decap','tap'])

def box(i):
    b = i.getBBox()
    return [b.xMin(),b.yMin(),b.xMax(),b.yMax()]

row_specs = []
for row in block.getRows():
    b = row.getBBox()
    row_specs.append((b.xMin(),b.yMin(),b.xMax(),b.yMax(),row.getOrient(),row.getSite().getWidth()))
row_specs = sorted(set(row_specs))
rows = {r[1]: [] for r in row_specs}
for i in block.getInsts():
    if i.getName() in added:
        continue
    b = box(i)
    assert b[1] in rows and b[3]-b[1] == 3780, (i.getName(),b)
    rows[b[1]].append(i)
for cells in rows.values():
    cells.sort(key=lambda i:box(i)[0])

records = []
for op in manifest['operations']:
    inst = block.findInst(op['instance'])
    w,h = inst.getMaster().getWidth(),inst.getMaster().getHeight()
    tx,ty = op['requested_xy_dbu']
    choices = []
    for row in row_specs:
        xmin,ymin,xmax,ymax,orient,site = row
        if abs(ymin+h//2-ty)>16000:
            continue
        cells = rows[ymin]
        segments = []
        start = xmin
        group = []
        for c in cells:
            b = box(c)
            if movable(c):
                group.append(c)
            else:
                segments.append((start,b[0],group))
                group = []
                start = b[2]
        segments.append((start,xmax,group))
        for lo,hi,group in segments:
            if tx<lo-40000 or tx>hi+40000:
                continue
            widths = [c.getMaster().getWidth() for c in group]
            starts = [box(c)[0] for c in group]
            total = sum(widths)
            if hi-lo-total < w:
                continue
            for split in range(len(group)+1):
                minx=lo+sum(widths[:split])
                maxx=hi-sum(widths[split:])-w
                x=lo+round((tx-w//2-lo)/site)*site
                x=max(minx,min(x,maxx))
                if abs(x+w//2-tx)>40000:
                    continue
                positions = starts.copy()
                boundary=x
                for j in range(split-1,-1,-1):
                    positions[j]=min(starts[j],boundary-widths[j])
                    boundary=positions[j]
                boundary=x+w
                for j in range(split,len(group)):
                    positions[j]=max(starts[j],boundary)
                    boundary=positions[j]+widths[j]
                changed=[(c,nx) for c,ox,nx in zip(group,starts,positions) if ox!=nx]
                valid=True
                for c,nx in changed:
                    old=original[c.getName()]
                    # Original bbox x may differ from origin on mirrored cells.
                    initial=block.findInst(c.getName())
                    currentbox=box(initial)
                    original_left=currentbox[0]+old['origin'][0]-initial.getOrigin()[0]
                    if abs(nx-original_left)>12000 or abs((currentbox[0]+currentbox[2])//2-tx)>60000:
                        valid=False
                        break
                if not valid:
                    continue
                distance=abs(x+w//2-tx)+abs(ymin+h//2-ty)
                movement=sum(abs(nx-ox) for ox,nx in zip(starts,positions))
                choices.append((distance+movement/4,len(changed),ymin,x,orient,group,positions,split))
    assert choices, ('No bounded row insertion',op)
    _,_,y,x,orient,group,positions,split=min(choices,key=lambda c:c[:4])
    changed=[]
    for c,nx in zip(group,positions):
        b=box(c)
        if b[0]!=nx:
            changed.append({'instance':c.getName(),'from_bbox':b,'to_x':nx})
            c.setLocation(nx,b[1])
    inst.setOrient(orient)
    inst.setLocation(x,y)
    inst.setPlacementStatus('PLACED')
    rows[y].append(inst)
    rows[y].sort(key=lambda i:box(i)[0])
    records.append({'insertion':inst.getName(),'bbox':box(inst),'shifted_cells':changed})
    print('PACKED',inst.getName(),'at',x/1000,y/1000,'shifted',len(changed),flush=True)
for name,old in original.items():
    block.findInst(name).setPlacementStatus(old['status'])
movable_names=[name for name in original if movable(block.findInst(name))]
manifest['locally_movable_instances']=movable_names
manifest['policy']='92 added cells on 67 measured nets; deterministic row insertion borrows nearby whitespace with <=12um original combinational x displacement, no y/orientation change; sequential/clock/hold/diode cells pinned; retain all unaffected routes'
manifest['verification']='PENDING independent placement/connectivity/route verification'
manifest['predecessor_preparation']=str(OLD)
manifest['packing_insertions']=records
(RUN/'TRIAL-MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
odb.write_db(db,str(RUN/'prepared/legalized.odb'))
shutil.copyfile(ROOT/'.local-cmos5l/cmos5l-load-isolation-v3-20261017.json',ROOT/'.local-cmos5l'/f'{RUN.name}.json')
print('PACKING_COMPLETE',len(records),flush=True)
