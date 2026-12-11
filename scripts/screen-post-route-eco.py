"""Pinned-container GRT, antenna repair and fresh three-corner ECO screen.

Stops before detailed routing; never relaxes routing/timing constraints. No
post-antenna timing-repair stage may silently replace the checked route guides.
"""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from librelane.common import Toolbox
from librelane.config import Config
from librelane.flows import Flow
from librelane.state import State
from librelane.steps.openroad import GlobalRouting, RepairAntennas, STAMidPNR, CheckAntennas, OpenROADStep

root = Path('/home/aarushlenka/GitRepos/Chimaera')
parent = root / globals().get('PARENT_RELATIVE', '.local-cmos5l/custom-gds-fanout-no-fill-v2-screen-20261020')
trial = Path(sys.argv[1])
plan = json.loads((parent / 'PLAN.json').read_text())
odb = parent / 'prepared/tt_um_chimaera.odb'
def sha(p):
    with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
assert sha(odb) == plan['prepared_odb_sha256']
base = root / 'runs/cmos5l-residual-sizing-20261019'
config,_ = Config.load(str(base/'resolved.json'),Flow.get_all_config_variables(Flow.factory.get('Classic')),
    pdk='ihp-sg13cmos5l',pdk_root=str(root/'.local-cmos5l/pdk'),design_dir=str(root/'src'))
assert config['CLOCK_PERIOD']==20 and list(map(float,config['DIE_AREA']))==[0,0,1289.28,710.64]
assert config['GRT_ALLOW_CONGESTION'] is False
(trial/'resolved.json').write_text(config.dumps())
tcl=trial/'placement-export.tcl'
tcl.write_text(f'''read_db {odb}
foreach inst [[ord::get_db_block] getInsts] {{
    set master [[$inst getMaster] getName]
    if {{[string match sg13cmos5l_fill_* $master] || [string match sg13cmos5l_decap_* $master]}} {{
        error "Remove physical-only fillers/decaps before antenna repair"
    }}
}}
check_placement -verbose
write_verilog {trial}/tt_um_chimaera.nl.v
write_verilog -include_pwr_gnd {trial}/tt_um_chimaera.pnl.v
''')
with (trial/'placement-export.log').open('x') as log:
    subprocess.run(['openroad','-exit',str(tcl)],check=True,stdout=log,stderr=subprocess.STDOUT)
state=State.loads(json.dumps(dict(odb=str(odb),sdc=str(base/'final/sdc/tt_um_chimaera.sdc'),
    nl=str(trial/'tt_um_chimaera.nl.v'),pnl=str(trial/'tt_um_chimaera.pnl.v'),metrics={})))
toolbox=Toolbox(str(trial/'tmp'))
reuse=globals().get('REUSE_POST_RELATIVE')
if reuse:
    previous=root/reuse
    assert previous.is_relative_to(root/'.local-cmos5l')
    state_path=previous/'02-antenna-repair/state_out.json'
    state=State.loads(state_path.read_text())
else:
    router=GlobalRouting
    coupled=globals().get('COUPLED_REPAIR',False)
    if coupled:
        coupled_script=trial/'scripts/executed-coupled-eco.py'
        coupled_script.write_bytes((root/'scripts/route-coupled-eco.py').read_bytes())
        class CoupledRouting(GlobalRouting):
            outputs=OpenROADStep.outputs
            def get_script_path(self): return str(coupled_script)
            def get_command(self):
                command=super().get_command(); command.insert(-1,'-python'); return command
        router=CoupledRouting
    if globals().get('INCREMENTAL_PLAN',False):
        state=State.loads(Path(plan['source_state']).read_text())
        assert sha(Path(state['odb']))==plan['source_odb_sha256']
        assert not plan['removed_physical_only'], 'Incremental plan must start without fillers'
        def q(value):
            assert not any(c in str(value) for c in '{}\n')
            return '{'+str(value)+'}'
        commands=['source $::env(SCRIPTS_DIR)/openroad/common/io.tcl','read_current_odb',
            'set_propagated_clock [all_clocks]',
            'source $::env(SCRIPTS_DIR)/openroad/common/set_routing_layers.tcl',
            'source $::env(SCRIPTS_DIR)/openroad/common/set_layer_adjustments.tcl',
            'set_macro_extension $::env(GRT_MACRO_EXTENSION)',
            'global_route -start_incremental -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -verbose',
            'if {![grt::have_routes]} {error "Parent has no restorable GRT routes"}',
            'set eco_db [ord::get_db]','set eco_block [ord::get_db_block]']
        for op in plan['operations']:
            name=op['instance']; net=name+'_net'
            commands += [f'set eco_inst [odb::dbInst_create $eco_block [$eco_db findMaster {q(op["master"])}] {q(name)}]',
                f'$eco_inst setOrient {q(op["orient"])}',f'$eco_inst setOrigin {op["origin"][0]} {op["origin"][1]}',
                '$eco_inst setPlacementStatus PLACED',f'set eco_net [odb::dbNet_create $eco_block {q(net)}]',
                '$eco_net setSigType SIGNAL',f'[$eco_inst findITerm A] connect [$eco_block findNet {q(op["source_net"])}]',
                '[$eco_inst findITerm X] connect $eco_net',
                '[$eco_inst findITerm VDD] connect [$eco_block findNet VPWR]',
                '[$eco_inst findITerm VSS] connect [$eco_block findNet VGND]']
            for pin in op['sinks']:
                cell,port=pin.rsplit('/',1)
                commands += [f'[[$eco_block findInst {q(cell)}] findITerm {q(port)}] connect $eco_net']
        commands += ['check_placement -verbose',
            'global_route -end_incremental -congestion_iterations $::env(GRT_OVERFLOW_ITERS) -verbose',
            'source $::env(SCRIPTS_DIR)/openroad/common/set_rc.tcl','estimate_parasitics -global_routing','write_views']
        incremental=trial/'incremental-fanout-route.tcl'; incremental.write_text('\n'.join(commands)+'\n')
        class IncrementalFanoutRouting(GlobalRouting):
            def get_script_path(self): return str(incremental)
        router=IncrementalFanoutRouting
    state=router(config=config,state_in=state).start(toolbox=toolbox,step_dir=str(trial/'01-global-routing'))
    if coupled:
        state_path=trial/'01-global-routing/state_out.json'
    else:
        state=RepairAntennas(config=config,state_in=state).start(toolbox=toolbox,step_dir=str(trial/'02-antenna-repair'))
        state_path=trial/'02-antenna-repair/state_out.json'
final_placement=trial/'final-placement.tcl'
final_placement.write_text(f'read_db {state["odb"]}\ncheck_placement -verbose\n')
with (trial/'final-placement.log').open('x') as log:
    subprocess.run(['openroad','-exit',str(final_placement)],check=True,stdout=log,stderr=subprocess.STDOUT)
probe=trial/'check-antenna-invariants.py'
probe.write_text('''import odb,json,sys,hashlib
from pathlib import Path
record=Path(sys.argv[4]); repair=json.loads(record.read_text()) if record.is_file() else dict(operations=[],new_net_parents={})
parents=repair['new_net_parents']
def logical(name):
 while name in parents: name=parents[name]
 return name
def get(path):
 db=odb.dbDatabase.create(); odb.read_db(db,path); b=db.getChip().getBlock()
 cells={i.getName():dict(master=i.getMaster().getName(),origin=list(i.getOrigin()),orient=i.getOrient(),pins={t.getMTerm().getName():t.getNet().getName() if t.getNet() else None for t in i.getITerms()}) for i in b.getInsts()}
 ports=sorted((p.getName(),p.getNet().getName(),p.getIoType()) for p in b.getBTerms())
 die=[b.getDieArea().xMin(),b.getDieArea().yMin(),b.getDieArea().xMax(),b.getDieArea().yMax()]
 odb.dbDatabase.destroy(db); return cells,ports,die
a,ap,ad=get(sys.argv[1]); b,bp,bd=get(sys.argv[2]); assert ap==bp and ad==bd
moved=[]; removed=[]
for name,cell in a.items():
 physical=cell['master'].startswith(('sg13cmos5l_fill_','sg13cmos5l_decap_'))
 if name not in b:
  assert physical,name
  removed.append(name); continue
 assert cell['master']==b[name]['master'] and cell['pins']=={p:logical(n) for p,n in b[name]['pins'].items()},name
 if cell['origin']!=b[name]['origin'] or cell['orient']!=b[name]['orient']:
  moved.append(dict(name=name,master=cell['master'],before=cell['origin'],after=b[name]['origin'],before_orient=cell['orient'],after_orient=b[name]['orient'],displacement_dbu=sum(abs(x-y) for x,y in zip(cell['origin'],b[name]['origin']))))
added={name:cell for name,cell in b.items() if name not in a}
buffers={o['instance']:o for o in repair['operations']}
assert all(c['master']=='sg13cmos5l_antennanp' or name in buffers for name,c in added.items())
for name,op in buffers.items():
 assert name in added and added[name]['master']==op['master']
 assert logical(added[name]['pins']['A'])==logical(op['source_net']) and added[name]['pins']['X']==name+'_net'
Path(sys.argv[3]).write_text(json.dumps(dict(result='PASS',original_functional_masters_connections='UNCHANGED_MODULO_RECORDED_NONINVERTING_BUFFERS',placement='Official antenna legalization; separately checked legal',moved_cells=moved,max_displacement_dbu=max([c['displacement_dbu'] for c in moved],default=0),added_diodes=sum(c['master']=='sg13cmos5l_antennanp' for c in added.values()),added_buffers=len(buffers),removed_physical_only=removed,input_odb_sha256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest(),output_odb_sha256=hashlib.sha256(Path(sys.argv[2]).read_bytes()).hexdigest()),indent=2)+'\\n')
''')
with (trial/'antenna-invariants.log').open('x') as log:
    subprocess.run(['openroad','-exit','-python',str(probe),str(odb),str(state['odb']),str(trial/'ECO-INVARIANTS.json'),str(trial/'01-global-routing/COUPLED-ECO.json')],check=True,stdout=log,stderr=subprocess.STDOUT)
summary=dict(boundary='POST_GRT_ANTENNA_REPAIR_ESTIMATES_NOT_SIGNOFF',input_odb_sha256=sha(odb),
    state=str(state_path),odb_sha256=sha(Path(state['odb'])),corners={})
keys=('timing__setup__ws','timing__hold__ws','timing__setup__tns','timing__hold__tns',
    'timing__setup_vio__count','timing__hold_vio__count','design__max_slew_violation__count',
    'design__max_cap_violation__count','design__max_fanout_violation__count')
for corner in ('nom_fast_1p32V_m40C','nom_slow_1p08V_125C','nom_typ_1p20V_25C'):
    checked=STAMidPNR(config=config.copy(PNR_CORNERS=[corner],DEFAULT_CORNER=corner),state_in=state).start(
        toolbox=toolbox,step_dir=str(trial/'estimated-all-corner-screen'/corner))
    summary['corners'][corner]={k:float(checked.metrics[f'{k}__corner:{corner}']) for k in keys}
antenna=CheckAntennas(config=config,state_in=state).start(toolbox=toolbox,step_dir=str(trial/'fresh-antenna-check'))
summary['antenna']={k:float(v) for k,v in antenna.metrics.items() if 'antenna' in k}
assert sha(odb)==plan['prepared_odb_sha256']
(trial/'SCREEN-RESULT.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary,indent=2),flush=True)
