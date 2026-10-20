"""Read-only: map exact overflow gcells to retained signal-wire occupancy."""
import collections
import hashlib
import json
from pathlib import Path
import re
import odb

ROOT=Path('/home/aarushlenka/GitRepos/Chimaera')
TRIAL=ROOT/'runs/cmos5l-load-isolation-decap-slots-20261017'
REPORT=TRIAL/'congestion-diagnostic-official/congestion.rpt'
assert REPORT.is_file()
pattern=re.compile(r'violation type: (.*?)\n\s*srcs: (.*?)\n\s*comment: capacity:(\d+) usage:(\d+) overflow:(\d+)\n\s*bbox = \((.*?), (.*?)\) - \((.*?), (.*?)\) on Layer (\S+)')
markers=[]
index=collections.defaultdict(list)
for match in pattern.finditer(REPORT.read_text()):
    kind,src,cap,usage,overflow,*rest=match.groups()
    coords=[round(float(v)*1000) for v in rest[:4]]
    layers=['Metal3'] if kind.startswith('Horizontal') else ['Metal2','Metal4']
    m={'kind':kind,'source_nets':re.findall(r'net:(\S+)',src),'capacity':int(cap),'usage':int(usage),'overflow':int(overflow),'bbox_dbu':coords,'candidate_nets':[]}
    mid=len(markers)
    markers.append(m)
    for layer in layers:
        for x in range(coords[0]//7200,coords[2]//7200+1):
            for y in range(coords[1]//7200,coords[3]//7200+1):
                index[layer,x,y].append(mid)
assert markers
db=odb.dbDatabase.create()
odb.read_db(db,str(TRIAL/'prepared/tt_um_chimaera.odb'))
block=db.getChip().getBlock()
candidates={}
for net in block.getNets():
    wire=net.getWire()
    if not wire or net.isSpecial() or net.getSigType()!='SIGNAL' or net.getName().startswith(('clk','clock')):
        continue
    dec=odb.dbWireDecoder()
    dec.begin(wire)
    point=None
    layer=None
    hits=set()
    while True:
        op=dec.next()
        if op==dec.END_DECODE:
            break
        if op in (dec.PATH,dec.JUNCTION,dec.SHORT,dec.VWIRE):
            layer=dec.getLayer()
            point=None
        elif op in (dec.POINT,dec.POINT_EXT):
            current=list(dec.getPoint())
            if point is not None and layer.getName() in {'Metal2','Metal3','Metal4'}:
                name=layer.getName()
                half=layer.getWidth()//2
                rect=[min(point[0],current[0])-half,min(point[1],current[1])-half,max(point[0],current[0])+half,max(point[1],current[1])+half]
                possible=set()
                for x in range(rect[0]//7200,rect[2]//7200+1):
                    for y in range(rect[1]//7200,rect[3]//7200+1):
                        possible.update(index.get((name,x,y),[]))
                for mid in possible:
                    b=markers[mid]['bbox_dbu']
                    if rect[0]<b[2] and b[0]<rect[2] and rect[1]<b[3] and b[1]<rect[3]:
                        hits.add(mid)
            point=current
        elif op in (dec.TECH_VIA,dec.VIA):
            v=dec.getTechVia() if op==dec.TECH_VIA else dec.getVia()
            layer=v.getBottomLayer() if layer.getName()==v.getTopLayer().getName() else v.getTopLayer()
    if hits:
        candidates[net.getName()]={'markers':sorted(hits),'wire_length_um':wire.getLength()/1000,
            'drivers':[(t.getInst().getName(),t.getMTerm().getName()) for t in net.getITerms() if t.getIoType()=='OUTPUT']}
        for mid in hits:
            markers[mid]['candidate_nets'].append(net.getName())

# One extra neighbouring occupancy per marked gcell provides a local repair margin.
need=[m['overflow']+1 for m in markers]
selected=[]
remaining=set(candidates)
while any(need):
    best=None
    for name in sorted(remaining):
        covered=[i for i in candidates[name]['markers'] if need[i]>0]
        score=len(covered)/(1+candidates[name]['wire_length_um']/1000)
        if covered and (best is None or score>best[0]):
            best=(score,name,covered)
    if best is None:
        break
    _,name,covered=best
    selected.append(name)
    remaining.remove(name)
    for i in covered:
        need[i]-=1
out=TRIAL/'congestion-diagnostic-official/neighbour-plan.json'
assert not out.exists()
summary={'report_sha256':hashlib.sha256(REPORT.read_bytes()).hexdigest(),
    'markers':len(markers),'summed_marker_overflow':sum(m['overflow'] for m in markers),
    'candidate_nets':len(candidates),'selected_nets':len(selected),'uncovered_marker_units':sum(need),
    'selected_wire_length_um':sum(candidates[n]['wire_length_um'] for n in selected),
    'method':'Actual retained directional wire intersection with reported 7.2um gcells; Metal3 for horizontal and Metal2/4 for vertical; greedy weighted coverage with one extra neighbouring net per gcell. This is a routing trial selection, not proof of zero congestion.',
    'no_layout_mutation':True}
out.write_text(json.dumps({'summary':summary,'selected_nets':selected,'markers':markers,'candidates':candidates},indent=2)+'\n')
print(json.dumps(summary,indent=2),flush=True)
