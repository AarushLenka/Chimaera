#!/usr/bin/env python3
"""Prepare a NEW package only after the gated ECO continuation fully passes.

Never replaces submission/, commits, pushes, or submits. Retains baseline
evidence and exact executed checkpoint scripts for review.
"""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT=Path(os.environ.get('CHIMAERA_REPO_ROOT',str(Path(__file__).resolve().parents[1])))

def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def passing_xml(path,count=None):
    tree=ET.parse(path)
    cases=tree.findall('.//testcase')
    return bool(cases) and (count is None or len(cases)==count) and not any(tree.findall('.//'+tag) for tag in ('failure','error','skipped'))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--lineage',type=Path,action='append',required=True)
    args=parser.parse_args()
    job,out=args.job.resolve(),args.output.resolve()
    if not job.is_relative_to(ROOT/'.local-cmos5l') or not out.is_relative_to(ROOT) or out.exists():
        parser.error('job must be local; output must be a NEW repository directory')
    state=json.loads((job/'STATUS.json').read_text())
    if state['stage']!='LOCAL_CANDIDATE_VERIFIED_PACKAGE_PROMOTION_PENDING':
        parser.error('candidate has not passed the complete continuation')
    run=Path(state['signoff']); route=Path(state['extracted'])
    assert run.is_relative_to(ROOT/'runs') and route.is_relative_to(ROOT/'runs')
    completion=json.loads((run/'COMPLETION.json').read_text())
    assert all(completion[k]==0 for k in ('flow_exit_code','precheck_exit_code','gate_simulation_exit_code'))
    base=ROOT/'submission'
    previous=json.loads((base/'MANIFEST.json').read_text())
    assert previous['gds_sha256']=='ff87a5a21c3f39eaf80cefd0463491b97e6564252a05253065220aa94b8e998c'
    assert state['image']==previous['tools']['librelane_image']
    gds=run/'final/gds/tt_um_chimaera.gds'
    assert sha(gds)==state['gds_sha256']
    pre=run/'precheck-work'
    provenance=json.loads((pre/'PROVENANCE.json').read_text())
    assert provenance['exit_code']==0 and provenance['gds_sha256']==sha(gds)
    assert passing_xml(pre/'precheck/reports/results.xml')
    assert passing_xml(job/'test/results.xml',6)
    assert 'TESTS=6 PASS=6 FAIL=0 SKIP=0' in (job/'gate-simulation.log').read_text()
    assert sha(job/'test/gate_level_netlist.v')==sha(run/'final/nl/tt_um_chimaera.nl.v')
    assert (base/'evidence/PDK-SOURCES.txt').read_bytes()==(ROOT/'.local-cmos5l/pdk/ihp-sg13cmos5l/SOURCES').read_bytes()
    for source in (base/'evidence/source/src').iterdir():
        assert sha(source)==sha(ROOT/'src'/source.name), f'RTL/build input changed: {source.name}'
    assert sha(base/'evidence/source/info.yaml')==sha(ROOT/'info.yaml')
    subprocess.run(['rtk','proxy',sys.executable,str(ROOT/'scripts/verify-custom-gds.py')],cwd=ROOT,check=True)
    subprocess.run(['rtk','proxy',sys.executable,str(ROOT/'scripts/audit-physical-signoff.py'),str(run),
        '--grid-probe',str(job/'grid-probe.json'),'--route-run',str(route)],check=True)
    lineage=[p.resolve() for p in args.lineage]
    assert all(p.is_dir() and p.is_relative_to(ROOT/'.local-cmos5l') for p in lineage)
    parent_commit=subprocess.check_output(['rtk','proxy','git','log','-1','--format=%H','--','submission/MANIFEST.json'],cwd=ROOT,text=True).strip()
    # The existing package remains untouched, including if a later copy fails.
    shutil.copytree(base,out)
    baseline=out/'evidence/baseline'; baseline.mkdir()
    shutil.copyfile(out/'MANIFEST.json',baseline/'MANIFEST.json')
    for name in ('signoff','final','extracted','original-precheck','package-precheck','package-gate-simulation','grid-probe',
                 'resolved.json','TRIAL-MANIFEST.json','COMPLETION.json','LOCAL-VALIDATION.json',
                 'fanout-applicability-20261020-odb.json','fanout-connectivity-20261020.json',
                 'grid-probe-residual-20261020-recorded.json','audit-verification-20261020.json'):
        source=out/'evidence'/name
        if source.exists(): shutil.move(source,baseline/name)
    sources={}
    def copy(source,name,compress=False):
        target=out/name; target.parent.mkdir(parents=True,exist_ok=True)
        if compress:
            with source.open('rb') as inp,target.open('wb') as raw:
                with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as encoded: shutil.copyfileobj(inp,encoded)
        else: shutil.copyfile(source,target)
        sources[name]=dict(source=str(source.relative_to(ROOT)),source_sha256=sha(source),compression='gzip' if compress else None)
    top='tt_um_chimaera'
    for kind,suffix in (('gds','gds'),('lef','lef'),('nl','nl.v'),('pnl','pnl.v'),('sdc','sdc')):
        copy(run/f'final/{kind}/{top}.{suffix}',f'{kind}/{top}.{suffix}')
    header=(out/f'pnl/{top}.pnl.v').read_text().split('\n wire ',1)[0]
    assert 'inout VPWR;' in header and 'inout VGND;' in header
    (out/f'stub/{top}.v').write_text('// Physical interface. Functional verification uses the matching nl netlist.\n(* blackbox *)\n'+header+'\nendmodule\n')
    for name in ('resolved.json','COMPLETION.json','final/metrics.json'):
        copy(run/name,'evidence/'+name)
    for physical,label in ((route,'routing-extraction'),(run,'signoff')):
        for stage in sorted(physical.glob('[0-9][0-9]-*')):
            for source in sorted(stage.rglob('*')):
                if source.is_file() and (source.suffix in {'.rpt','.log'} or source.name in {'state_out.json','config.json'} or source.parent.name=='reports'):
                    copy(source,'evidence/'+label+'/'+str(source.relative_to(physical))+'.gz',True)
    for relative in ('odb/tt_um_chimaera.odb','spef/nom/tt_um_chimaera.nom.spef'):
        source=run/'final'/relative
        copy(source,'evidence/extracted/'+source.name+'.gz',True)
    for source in sorted(pre.rglob('*')):
        if source.is_file() and ('reports' in source.parts or source.name in {'PROVENANCE.json','precheck.log'}):
            copy(source,'evidence/original-precheck/'+str(source.relative_to(pre)))
        if source.is_file() and source.parent==pre/'precheck/reports':
            copy(source,'evidence/package-precheck/reports/'+source.name)
    copy(pre/'precheck.log','evidence/package-precheck/precheck.log')
    copy(job/'test/results.xml','evidence/package-gate-simulation/results.xml')
    copy(job/'gate-simulation.log','evidence/package-gate-simulation/simulation.log')
    for name in ('Makefile','test.py','tb.v','requirements.txt'):
        copy(job/'test'/name,'evidence/package-gate-simulation/test/'+name)
    for name in ('sg13cmos5l_functional.v','sg13cmos5l_functional.provenance.json'):
        copy(job/'test/sim_build/gl'/name,'evidence/package-gate-simulation/'+name)
    copy(ROOT/'scripts/prepare-ihp-functional-model.py','evidence/package-gate-simulation/prepare-ihp-functional-model.py')
    for directory in [*lineage,job]:
        for source in sorted(directory.rglob('*')):
            if source.is_file() and source.suffix in {'.py','.tcl','.sh','.json','.rpt','.log'} and 'sim_build' not in source.parts and 'test' not in source.relative_to(directory).parts:
                relative=str(source.relative_to(directory)); compressed=source.suffix in {'.rpt','.log'}
                copy(source,'evidence/eco-lineage/'+directory.name+'/'+relative+('.gz' if compressed else ''),compressed)
    copy(job/'grid-probe.json','evidence/grid-probe.json')
    for source in sorted((job/'grid-probe.evidence').iterdir()):
        if source.is_file(): copy(source,'evidence/grid-probe/'+source.name)
    manifest=dict(schema=1,top_module=top,pdk='ihp-sg13cmos5l',tiles='6x4',clock_period_ns=20,
        build_run=str(run.relative_to(ROOT)),build_source_commit=None,parent_submission_commit=parent_commit,
        source_lineage='Checkpoint ECO of preserved dirty-build layout; source snapshots and executed ECO lineage retained. Packaging commit is not the RTL build commit.',
        gds_sha256=sha(gds),odb_sha256=sha(run/f'final/odb/{top}.odb'),
        base_preserved_archive_sha256=previous['preserved_archive_sha256'],tools=previous['tools'],sources=sources,
        status=dict(recorded_physical_audit='PASS',original_precheck='PASS',fanout='PASS',fanout_findings_per_corner=0,
            package_precheck='PASS',package_gate_simulation='PASS_6_OF_6_ZERO_DELAY',hosted_workflow='NOT_RUN',submission_acceptance='NOT_SUBMITTED'))
    (out/'evidence/BUILD-PROVENANCE.json').write_text(json.dumps(dict(job=state,parent_submission_commit=parent_commit,
        source_rtl='Unchanged from baseline source snapshots',lineage=[str(p.relative_to(ROOT)) for p in lineage],
        precheck='One fresh exact-GDS check copied into original/package evidence; no independent second pass claimed'),indent=2)+'\n')
    (out/'README.md').write_text(f'''# Chimaera custom GDS submission\n\nThis checkpoint ECO retains 6x4 tiles and a 20 ns clock. Fresh extracted\nthree-corner timing/electrical checks, routing, antenna, DRC/LVS, grid/bbox,\nTiny Tapeout precheck and all six zero-delay gate tests pass. The workflow\npackages these exact GDS/LEF/netlist bytes using the pinned custom GDS action.\n\n`MANIFEST.json` hashes every payload. The blackbox interface is in `stub/`;\nthe complete matching netlist in `nl/` supports functional gate testing.\n`evidence/signoff/` and `evidence/routing-extraction/` retain full compressed\nreports. `evidence/extracted/` retains exact final ODB/SPEF. Executed scripts,\nplans and reports for this ECO are in `evidence/eco-lineage/`. Original RTL\nsnapshots and versions remain in `evidence/source/` and the manifest.\n\nThe previous implementation and its unresolved findings are preserved as\nbaseline evidence. Its full layout is recoverable from parent packaging commit\n`{parent_commit}`. The source build was dirty; no clean RTL build-commit\nclaim is made. Historical checkpoint scripts retain their original paths.\n\nPrecheck evidence describes one fresh check on this exact GDS before copying\ninto the package. Gate evidence uses the recorded functional Icarus adaptation;\nphysical timing is checked independently through extracted STA.\n\nHosted workflow execution and portal acceptance remain pending. Run:\n\n```sh\nrtk proxy python3 scripts/verify-custom-gds.py --require-ready\n```\n''')
    manifest['files']={str(p.relative_to(out)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in sorted(out.rglob('*')) if p.is_file() and p.name not in {'.DS_Store'} and p not in {out/'MANIFEST.json',out/'README.md'}}
    (out/'MANIFEST.json').write_text(json.dumps(manifest,indent=2)+'\n')
    subprocess.run(['rtk','proxy',sys.executable,str(ROOT/'scripts/verify-custom-gds.py'),'--package',str(out),'--require-ready'],check=True)
    print(f'Prepared verified candidate {out}; promotion, commit and hosted checks remain separate')

if __name__=='__main__': main()
