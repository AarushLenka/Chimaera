"""Audit changes from g5 through g6. Run from any directory after tracing all ODBs."""
from pathlib import Path
import re
import hashlib

here = Path(__file__).resolve().parent
runs = here.parent
g6 = runs / 'g6-fanout-split2'
stages = ['g5', 'eco6', 'grt', 'antenna', 'rsz', 'drt0', 'drt1', 'drt2', 'final']
snapshots = []
drivers = {}
paths = []
trace = (here/'odb-steps-v2.log').read_text()
assert trace.count('TRACE_DONE') == len(stages)
for line in trace.splitlines():
    parts = line.split()
    if not parts:
        continue
    if parts[0] == 'SNAPSHOT':
        assert parts[-1] == '1000'
        paths.append(runs / parts[1])
        cur = {}
        snapshots.append(cur)
    if parts[0] == 'DRIVER':
        _, p, cell, x, y, net, sig = parts
        cur[p] = {}
        drivers[p] = (cell, x, y, net, sig)
    if parts[0] == 'SINK':
        _, p, q, cell, x, y = parts
        assert q not in cur[p]
        cur[p][q] = cell, int(x), int(y)
assert len(snapshots) == len(stages)
g5, eco, grt, ant, rsz, drt0, drt1, drt2, final = snapshots
assert len(g5) == 44 and all(len(s) == 71 for s in snapshots[1:])
log = (runs/'eco-pre-route6.log').read_text()
splits = re.findall(r'ECO_SPLIT \S+ driver=(\S+) .*?\nECO_SPLIT_NEW \S+ -> (\S+)',log)
assert len(splits) == 27
for p, buf in splits:
    q = buf + '/X'
    assert buf+'/A' in eco[p]
    assert set(g5[p]) == (set(eco[p]) - {buf+'/A'}) | set(eco[q])
    assert not (eco[p].keys() & eco[q].keys())
    for stage in snapshots[1:]:
        for branch in (p, q):
            assert eco[branch].keys() <= stage[branch].keys()
            assert len(stage[branch]) <= 8
            assert all(stage[branch][pin][0] == 'sg13cmos5l_antennanp'
                       for pin in stage[branch].keys() - eco[branch].keys())
target = {p:int(n) for p,n in re.findall(r'pin=(\S+).*?type=SIGNAL\s+limit=8 fanout=(\d+)', (here/'g6-reproduced.log').read_text())}
assert len(target) == 17 and target.keys().isdisjoint({p for p,b in splits})
checks = sorted(g6.glob('18-openroad-stapostpnr/nom_*/checks.rpt'))
assert len(checks) == 3
for rpt in checks:
    t = rpt.read_text()
    assert re.search(r'^max fanout violation count 17$', t, re.M)
    table = t.split('\nmax fanout\n',1)[1].split('\n\n',1)[0]
    assert {p:int(n) for p,n in re.findall(r'^(\S+)\s+8\s+(\d+).*?\(VIOLATED\)', table,re.M)} == target
print('27/27 splits retained, both branches at or below 8. All three signoff tables agree.')
print('pin net master', *stages, 'new_diode_pins')
for p,n in target.items():
    assert len(final[p]) == n and drivers[p][-1] == 'SIGNAL'
    assert g5[p].keys() == grt[p].keys() == eco[p].keys()
    assert ant[p].keys() == rsz[p].keys() == drt0[p].keys()
    assert drt2[p].keys() == final[p].keys()
    for a,b in zip(snapshots, snapshots[1:]):
        assert a[p].keys() <= b[p].keys()
    new = final[p].keys() - g5[p].keys()
    assert all(final[p][pin][0] == 'sg13cmos5l_antennanp' for pin in new)
    print(p,drivers[p][3],drivers[p][0],*[len(s[p]) for s in snapshots],*sorted(new))
for label, a,b in zip(stages[1:],snapshots,snapshots[1:]):
    print(label, 'added', sum(len(b[p])-len(a[p]) for p in target),
          'over8', sum(len(b[p])>8 for p in target))
print('over10',*[p for p,n in target.items() if n>10])
for path in paths:
    with path.open('rb') as f:
        print(hashlib.file_digest(f,'sha256').hexdigest(),path.relative_to(runs))
