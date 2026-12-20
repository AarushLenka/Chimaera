"""Audit g7b regular nets and cells against the exact g6 design.
Independently undo just the recorded signal-buffer insertions and subtract
only the new antenna loads in memory. Check all endpoints including old diodes.
This is a structural complement to extraction, gate simulation and LVS.
"""
from pathlib import Path
import hashlib
import re
import sys

runs = Path(__file__).resolve().parents[1]
g6 = runs / 'g6-fanout-split2'
run = runs / 'g7b-fanout-antenna'
drt = run / '07-openroad-detailedrouting'


def read_def(path):
    data = path.read_bytes()
    print(path.relative_to(runs), hashlib.sha256(data).hexdigest())
    t = data.decode()
    assert 'DIEAREA ( 0 0 ) ( 1724160 710640 ) ;' in t
    components = t.split('\nCOMPONENTS ', 1)[1].split('END COMPONENTS', 1)[0]
    cells = dict(re.findall(r'^    - (\S+) (\S+)', components, re.M))
    assert len(cells) == int(components.split(None, 1)[0])
    cells = {i:c for i,c in cells.items() if not c.startswith(('sg13cmos5l_fill_', 'sg13cmos5l_decap_'))}
    table = t.split('\nNETS ', 1)[1].split('END NETS', 1)[0]
    nets = {}
    for row in table.split('\n    - ')[1:]:
        name, body = row.split(None, 1)
        conn = body.split('+', 1)[0]
        pins = re.findall(r'\( (\S+) (\S+) \)', conn)
        assert name not in nets and len(set(pins)) == len(pins), name
        nets[name] = set(pins)
    assert int(table.split(None, 1)[0]) == len(nets)
    return cells, nets


def antenna_splits():
    text = (drt/'openroad-detailedrouting.log').read_text()
    splits = re.findall(r'^ANT_ECO_NEW parent=(\S+) buf=(\S+) child=(\S+)',text,re.M)
    passes = re.findall(r'^ANT_ECO_BEGIN pass=(\d+) rows=(\d+)',text,re.M)
    assert passes and sum(int(n) for i,n in passes) == len(splits)
    for i,n in passes:
        cut = sorted(re.findall(rf'^ANT_ECO_SPLIT pass={i} driver=(\S+) net=\S+ inputs=(\d+)',text,re.M))
        assert len(cut) == int(n)
        reports = sorted((drt/f'drt-run-{i}').glob('before.*.rpt'))
        assert len(reports) == 3
        for report in reports:
            rows = sorted(re.findall(r'^(\S+)\s+8\s+(\d+).*?\(VIOLATED\)', report.read_text(), re.M))
            assert cut == rows
            if cut:
                assert '(VIOLATED)' not in report.with_name(report.name.replace('before.', 'after.')).read_text()
        print('pass', i, 'new splits', n, cut)
    return splits


def check(stage):
    path = run/stage/'tt_um_chimaera.def'
    cells, nets = read_def(path)
    cuts = list(eco)
    if stage in ('07-openroad-detailedrouting','final/def'):
        cuts += antenna_splits()
    bufs = {buf for parent,buf,child in cuts}
    assert len(bufs) == len(cuts) and all(cells[b]=='sg13cmos5l_buf_2' for b in bufs)
    new = cells.keys() - original_cells.keys() - bufs
    assert all(cells[d]=='sg13cmos5l_antennanp' for d in new)
    assert original_cells.items() <= cells.items()
    print('nets',len(nets),'buffers added',len(bufs),'diodes added',len(new))
    high = {net:len(pins)-1 for net,pins in nets.items() if len(pins)>9}
    print('nets with more than nine terminals',high)
    if stage in ('07-openroad-detailedrouting','final/def'):
        assert not high, high
    for parent,buf,child in reversed(cuts):
        sinks = nets.pop(child)
        sinks.remove((buf,'X'))
        nets[parent].remove((buf,'A'))
        assert sinks and not (sinks & nets[parent])
        nets[parent].update(sinks)
    assert nets.keys()==original.keys()
    seen = set()
    for name,pins in nets.items():
        assert original[name] <= pins, (name,original[name]-pins)
        for diode,term in pins-original[name]:
            assert term=='A' and diode in new and diode not in seen, (name,diode,term)
            seen.add(diode)
    assert new == seen
    print('PASS: original non-filler masters and regular net endpoints preserved after collapsing logged buffers')


if __name__ == '__main__':
    assert sys.flags.optimize == 0
    original_cells, original = read_def(g6/'final/def/tt_um_chimaera.def')
    log = (runs/'eco-pre-route7.log').read_text()
    eco = re.findall(r'^ECO_SPLIT_NEW (\S+) -> (\S+) child=(\S+)',log,re.M)
    assert len(eco)==17
    for stage in sys.argv[1:] or ('final/def',):
        check(stage)
