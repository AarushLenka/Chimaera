from pathlib import Path
import json
import re

runs = Path('scoping/8x4/runs')
base = runs/'g6-fanout-split2'
eco = runs/'eco-pre-route7'
evidence = runs/'g7-investigation'
top = 'tt_um_chimaera'
log = (runs/'eco-pre-route7.log').read_text().splitlines()
for row in ('ECO_DONE', 'ECO_FANOUT_ROWS_BEFORE 51', 'ECO_FANOUT_ROWS_AFTER 0',
            'ECO_APPLIED split=17 failed=0', 'ECO_NEW_INSTANCES 17',
            'ECO_AUDIT after-place overlap_pairs=0 new_pairs=0', 'ECO_NEW_OVERLAPS 0',
            'ECO_ROUTED_NETS 0'):
    assert log.count(row) == 1, row
branches = {}
for line in log:
    if line.startswith('ECO_BRANCH '):
        _, pin, count, names = line.split(maxsplit=3)
        loads = names.removeprefix('loads=').split()
        assert 0 < len(set(loads)) == len(loads) == int(count.split('=')[1]) <= 7
        branches[pin] = loads
assert len(branches) == 34
targets = dict(re.findall(r'^ECO_SPLIT (\S+) driver=(\S+)', '\n'.join(log), re.M))
new = dict(re.findall(r'^ECO_SPLIT_NEW (\S+) -> (\S+)', '\n'.join(log), re.M))
last = (evidence/'odb-steps-v2.log').read_text().rsplit('SNAPSHOT ',1)[1]
assert len(targets) == len(new) == 17
for net,pin in targets.items():
    old = {l.split()[2] for l in last.splitlines() if l.startswith('SINK '+pin+' ')}
    direct,child = set(branches[pin]),set(branches[new[net]+'/X'])
    direct.remove(new[net]+'/A')
    assert direct.isdisjoint(child) and old == direct | child, pin
def sdc(path):
    return [s for s in path.read_text().splitlines() if s.strip() and not s.startswith('#')]
assert sdc(eco/f'{top}.eco.sdc') == sdc(base/f'final/sdc/{top}.sdc')

state = json.loads((base/'37-misc-reportmanufacturability/state_out.json').read_text())
assert state['metrics'] == json.loads((base/'final/metrics.json').read_text())
keys = json.loads((runs/'eco-pre-route6/eco-state.json').read_text()).keys()
state = {key:state[key] for key in keys}
for key in ('odb','sdc'):
    state[key] = f'/work/{eco}/{top}.eco.{key}'
# Point even inherited synthesis headers at the byte-identical g6 copies.
for key in ('json_h','vh'):
    src = Path(state[key].removeprefix('/work/'))
    copy = base/'final'/key/src.name
    assert copy.read_bytes() == src.read_bytes()
    state[key] = '/work/'+str(copy)
for key,val in state.items():
    if key == 'metrics':
        continue
    for path in val.values() if isinstance(val, dict) else (val,):
        expected = eco if key in ('odb','sdc') else base
        assert path.startswith(f'/work/{expected}/') and Path(path[6:]).stat().st_size > 0, path
with (eco/'eco-state.json').open('x') as f:
    json.dump(state, f, indent=2)
    f.write('\n')
print('17 exact disjoint partitions, 34 branches, identical SDC commands and verified g6 state paths')
