"""Check the first extracted max/min paths directly and match them to STA metrics."""
import re
from pathlib import Path
import json
import math

dirpath = Path(__file__).resolve().parent.parent
jobs = ['g4-eco4','g6-fanout-split2','g7b-fanout-antenna']
buffers = set(re.findall(r'^ECO_SPLIT_NEW \S+ -> (\S+) child=', (dirpath/'eco-pre-route7.log').read_text(), re.M))
buffers.update(re.findall(r'^ANT_ECO_NEW parent=\S+ buf=(\S+)', (dirpath/jobs[2]/'07-openroad-detailedrouting/openroad-detailedrouting.log').read_text(), re.M))
assert len(buffers) == 33
print('G7b added buffers',len(buffers))
for corner in ['nom_slow_1p08V_125C','nom_typ_1p20V_25C','nom_fast_1p32V_m40C']:
    for sense,axis in [('max','setup'),('min','hold')]:
        print(corner,axis)
        cells = []
        for tag in jobs:
            sta = dirpath/tag/'18-openroad-stapostpnr'
            reports = sta/corner
            m = json.loads((sta/'state_out.json').read_text())['metrics']
            ws = m[f'timing__{axis}__ws__corner:{corner}']
            assert m[f'timing__unannotated_net_filtered__count__corner:{corner}'] == 0
            assert float((reports/f'ws.{sense}.rpt').read_text().split()[-1]) == ws
            with (reports/f'{sense}.rpt').open() as f:
                first = []
                for line in f:
                    first.append(line)
                    if 'slack (' in line:
                        break
            # Formatted path summary has six decimal places in ns. Above we
            # require exact equality of the full-precision ws report and metric.
            assert '(MET)' in first[-1] and math.isclose(float(first[-1].split()[0]),ws,abs_tol=1e-6)
            path = ''.join(first)
            i = re.search(r'^Startpoint: (\S+)',path,re.M)[1]
            o = re.search(r'^Endpoint: (\S+)',path,re.M)[1]
            arrival = re.search(r'(\d+\.\d+)\s+data arrival time',path)[1]
            required = re.search(r'(\d+\.\d+)\s+data required time',path)[1]
            pins = re.findall(r'[v^] (\S+) \(sg13cmos5l_',path)
            assert pins
            cells.append(pins)
            print(f'{tag} {i} -> {o} arrival {arrival} required {required} slack {ws:+.6f} ns')
        print('same pin sequence vs g4',cells[-1]==cells[0], 'vs g6',cells[-1]==cells[1],
              'new buffers on first path',sorted(buffers.intersection(p.split('/')[0] for p in cells[-1])))
