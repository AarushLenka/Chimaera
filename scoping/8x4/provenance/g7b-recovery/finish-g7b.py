"""One-shot local g7b validation. Stop at a verified standalone candidate."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import time
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
runs = here.parent
scope = runs.parent
root = scope.parents[1]
checks = scope / 'checks'
scripts = root / 'scripts'
run = runs / 'g7b-fanout-antenna'
baseline = runs / 'g4-eco4'
gl = runs / ('gl-test-' + run.name)
pre = runs / (run.name + '-precheck')
candidate = scope / ('submission-' + run.name + '-candidate')
gds = run / 'final/gds/tt_um_chimaera.gds'
nl = run / 'final/nl/tt_um_chimaera.nl.v'
cid = (here/'launch.id').read_text().strip()
image = 'ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a'
digest = '3d62948f0333127f6fd4181c2861421ef62a48ae3f3c03d089a4b8815d2266d0'
corners = ['nom_fast_1p32V_m40C', 'nom_typ_1p20V_25C', 'nom_slow_1p08V_125C']
zeros = dict.fromkeys(corners, 0)
approved = ('User approved g7b-fanout-antenna only on 2026-12-18 after reviewing extracted STA. '
            'Setup losses vs g4-eco4 are 92.193 ps slow and 60.997 ps typical. '
            'Slacks stay positive and all other physical checks passed.')


def say(*args):
    print(datetime.datetime.now().astimezone().isoformat(), *args, flush=True)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def invoke(log, *args, env=None):
    say('start',log)
    with log.open('x') as f:
        rc = subprocess.run(['rtk', 'proxy', *args], stdout=f, stderr=subprocess.STDOUT,
                            cwd=root, env=env).returncode
    say('exit',rc,log)
    if rc:
        raise SystemExit(f'stopped at {log} with exit {rc}')


def verify_xml(xml, count=None):
    t = ET.parse(xml)
    cases = t.findall('.//testcase')
    assert cases and (count is None or len(cases) == count)
    assert not any(t.findall('.//' + k) for k in ('failure','error','skipped'))
    say(xml,len(cases),'passed')


def finish():
    assert sys.flags.optimize == 0 and re.fullmatch('[0-9a-f]{64}',cid)
    assert all(not p.exists() for p in (gl, pre, candidate))
    say('watching',cid,'for local validation only')
    code = subprocess.check_output(['rtk','proxy','docker','wait',cid],text=True).strip()
    invoke(here/'container.log','docker','logs','--timestamps',cid)
    assert code == '0', code
    for _ in range(90):
        if 'gate exit' in (here/'watch.log').read_text():
            break
        time.sleep(1)
    result = read(here/'flow-exit.json')
    state = result['state']
    assert result['id']==cid and state['Status']=='exited' and state['ExitCode']==0 and not state['OOMKilled']
    assert sha(gds) == digest
    first = here/'gate-first.json'
    gate = run/'gate-result.json'
    assert first.read_bytes() == gate.read_bytes()
    original = read(first)
    assert Path(original['run']) == run and Path(original['baseline']) == baseline
    assert original['verdict']=='FAIL' and not original['warns'] and not original['accepted_regressions']
    assert original['fanout_per_corner'] == zeros
    assert original['fails'] == [
        'setup nom_slow_1p08V_125C regressed 92 ps (0.446292 -> 0.354099 ns)',
        'setup nom_typ_1p20V_25C regressed 61 ps (7.802777 -> 7.741781 ns)'],original['fails']
    say('initial gate preserved, only the two approved failures')
    metrics = read(run/'final/metrics.json')
    extracted = read(run/'18-openroad-stapostpnr/state_out.json')['metrics']
    base = read(baseline/'final/metrics.json')
    assert metrics['design__max_fanout_violation__count']==0
    for corner,loss in zip(corners,(9.422,60.997,92.193)):
        for axis in ['setup','hold']:
            k = f'timing__{axis}__ws__corner:{corner}'
            assert metrics[k] == extracted[k] and metrics[k]>0
            if axis=='setup':
                assert round(1000*(base[k]-metrics[k]),3)==loss
    inv = runs/'g7-investigation'
    invoke(here/'verified-inputs.log','sha256sum','-c','--quiet',inv/'baseline.sha256',inv/'eco.sha256',
           inv/'interrupted.sha256',here/'inputs.sha256',here/'qualification.sha256')
    invoke(here/'final-connectivity.log','python3','-B',here/'check-connectivity.py')
    invoke(run/'fanout-classification.log','docker','run','--rm','--network','none','--cpus=10','--memory=16g',
           '--user','1000:1000','-e',f'FANOUT_RUN={run.name}','-v',f'{root}:/work:ro','-w','/work',image,
           'openroad','-exit','-threads','10','-no_splash','scoping/8x4/checks/classify-fanout.tcl')
    builder = runpy.run_path(str(checks/'build-8x4-package.py'))
    builder['fanout_evidence'](run,zeros)
    builder['routing_eco'](run)
    invoke(here/'physical-audit.log','python3','-B',scripts/'audit-physical-signoff.py',run)
    invoke(here/'gate-approved.log','python3','-B',checks/'gate-run.py',run,baseline,
           '--accept-setup-drop='+approved)
    passed = read(gate)
    assert passed['verdict']=='PASS' and not passed['fails'] and not passed['warns']
    assert len(passed['accepted_regressions'])==2 and passed['fanout_per_corner']==zeros
    assert passed['rows']==original['rows']
    shutil.copyfile(gate,here/'gate-approved.json')
    gl.mkdir()
    for name in ['scripts','src']:
        (gl/name).symlink_to(os.path.relpath(root/name, gl),target_is_directory=True)
    shutil.copytree(root/'test',gl/'test',ignore=shutil.ignore_patterns('sim_build','__pycache__',
                    'results.xml','*.fst','*.vcd','gate_level_netlist.v','*.pyc'))
    netlist = gl/'test/gate_level_netlist.v'
    shutil.copyfile(nl,netlist)
    environment = os.environ.copy()
    environment.update(PDK_ROOT=str(root/'.local-cmos5l/pdk'),PDK='ihp-sg13cmos5l',
                       PYTHONDONTWRITEBYTECODE='1',
                       PATH=f"{root}/.local-cmos5l/custom-gds-test-venv/bin:/usr/bin:"+os.environ['PATH'])
    simlog = gl.with_suffix('.log')
    invoke(simlog,'make','-C',gl/'test','GATES=yes',env=environment)
    assert sha(nl)==sha(netlist)
    assert re.search(r'TESTS=6\s+PASS=6\s+FAIL=0\s+SKIP=0', simlog.read_text())
    verify_xml(gl/'test/results.xml',6)
    pc_env = os.environ.copy()
    pc_env.update(PATH=str(here/'limited-bin')+':'+pc_env['PATH'], PYTHONDONTWRITEBYTECODE='1')
    invoke(here/'precheck-driver.log',root/'.local-cmos5l/venv311/bin/python','-B',
           checks/'run-precheck.py',gds,pre,env=pc_env)
    prov = read(pre/'PROVENANCE.json')
    assert prov['exit_code']==0 and Path(prov['gds'])==gds and prov['gds_sha256']==sha(gds)==digest
    verify_xml(pre/'precheck/reports/results.xml')
    invoke(here/'prebuild-inputs.log','sha256sum','-c','--quiet',here/'qualification.sha256',inv/'baseline.sha256')
    invoke(here/'package-build.log','python3','-B',checks/'build-8x4-package.py',run,pre,gl,candidate)
    invoke(here/'verify-candidate.log','python3','-B',scripts/'verify-custom-gds.py','--package',candidate,'--require-ready')
    invoke(here/'audit-candidate.log','python3','-B',scripts/'audit-physical-signoff.py',run)
    m = read(candidate/'MANIFEST.json')
    assert m['gds_sha256']==sha(candidate/'gds/tt_um_chimaera.gds')==digest
    assert m['status']['fanout']=='PASS' and m['status']['fanout_findings_per_corner']==0
    assert read(candidate/'evidence/organizer-disposition.json')['counts']==zeros
    assert read(candidate/'evidence/gate-result.json')==passed
    assert read(candidate/'evidence/final/metrics.json')==metrics
    say('CANDIDATE_VERIFIED',candidate,len(m['files']),digest,'stopped before swap')


if __name__ == '__main__':
    finish()
