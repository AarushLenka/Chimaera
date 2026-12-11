#!/usr/bin/env python3
"""Finish a fully verified background ECO package locally; never push/submit.

An unsuccessful physical job, changed baseline package, dirty index, or failed
package check stops this worker. Promotion preserves an exact backup and Git
history, and commits only the verified package and these two packaging tools.
"""
import argparse
import ast
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(os.environ.get('CHIMAERA_REPO_ROOT',str(Path(__file__).resolve().parents[1])))
TOOLS=('scripts/prepare-verified-eco-package.py','scripts/finish-custom-gds-package.py')

def sha(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('physical_job',type=Path)
    parser.add_argument('work',type=Path)
    parser.add_argument('--lineage',action='append',type=Path,required=True)
    parser.add_argument('--worker',action='store_true')
    args=parser.parse_args()
    physical,work=args.physical_job.resolve(),args.work.resolve()
    assert physical.is_relative_to(ROOT/'.local-cmos5l') and work.is_relative_to(ROOT/'.local-cmos5l')
    if not args.worker:
        work.mkdir(parents=True,exist_ok=False)
        for tool in TOOLS:
            source=ROOT/tool; ast.parse(source.read_text(),filename=tool)
            shutil.copyfile(source,work/Path(tool).name)
        plan=dict(physical_job=str(physical),baseline_manifest_sha256=sha(ROOT/'submission/MANIFEST.json'),
            source_tools={name:sha(ROOT/name) for name in TOOLS},lineage=[str(p.resolve()) for p in args.lineage])
        (work/'PLAN.json').write_text(json.dumps(plan,indent=2)+'\n')
        env=os.environ.copy(); env['CHIMAERA_REPO_ROOT']=str(ROOT)
        command=['rtk','proxy',sys.executable,str(work/Path(__file__).name),str(physical),str(work),'--worker']
        for path in args.lineage: command+=['--lineage',str(path.resolve())]
        with (work/'launcher.log').open('x') as log:
            child=subprocess.Popen(command,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
        print(json.dumps(dict(pid=child.pid,status=str(work/'STATUS.json'))))
        return 0
    plan=json.loads((work/'PLAN.json').read_text())
    status=dict(physical_job=str(physical),push=False,portal_submission=False)
    def record(stage,**values):
        status.update(stage=stage,at=datetime.datetime.now().astimezone().isoformat(),**values)
        temp=work/'STATUS.tmp'; temp.write_text(json.dumps(status,indent=2)+'\n'); temp.replace(work/'STATUS.json')
    def command(args,log):
        with (work/log).open('x') as stream:
            result=subprocess.run(args,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT)
        if result.returncode: raise RuntimeError(f'{log} exited {result.returncode}')
    def git(*args): return subprocess.check_output(['rtk','proxy','git',*args],cwd=ROOT,text=True)
    def clean_index():
        if git('diff','--cached','--name-only').strip(): raise RuntimeError('Index changed; refusing to stage or commit other work')
    backup=work/'baseline-submission'
    candidate=work.parent/(work.name+'-candidate')
    promoted=False
    try:
        record('WAITING_FOR_COMPLETE_PHYSICAL_SIGNOFF')
        deadline=time.monotonic()+12*3600
        while True:
            if time.monotonic()>deadline: raise RuntimeError('Physical job exceeded 12-hour wait bound')
            try: state=json.loads((physical/'STATUS.json').read_text())
            except (OSError,ValueError): state={}
            if state.get('stage')=='STOPPED_AT_FAILED_GATE': raise RuntimeError('Physical job stopped: '+state.get('reason','unknown gate'))
            if state.get('stage')=='LOCAL_CANDIDATE_VERIFIED_PACKAGE_PROMOTION_PENDING': break
            time.sleep(20)
        clean_index()
        if sha(ROOT/'submission/MANIFEST.json')!=plan['baseline_manifest_sha256'] or git('status','--porcelain','--','submission').strip():
            raise RuntimeError('Baseline package changed while physical work ran')
        for name,expected in plan['source_tools'].items():
            if sha(ROOT/name)!=expected: raise RuntimeError(f'Packaging tool changed: {name}')
        record('PREPARING_NEW_VERIFIED_PACKAGE')
        args=['rtk','proxy',sys.executable,str(work/'prepare-verified-eco-package.py'),str(physical),str(candidate)]
        for path in plan['lineage']: args+=['--lineage',path]
        command(args,'prepare-package.log')
        command(['rtk','proxy',sys.executable,str(ROOT/'scripts/verify-custom-gds.py'),'--package',str(candidate),'--require-ready'],'candidate-verification.log')
        clean_index()
        if sha(ROOT/'submission/MANIFEST.json')!=plan['baseline_manifest_sha256'] or git('status','--porcelain','--','submission').strip():
            raise RuntimeError('Baseline package changed before promotion')
        record('PROMOTING_VERIFIED_LOCAL_PACKAGE')
        (ROOT/'submission').rename(backup)
        try: candidate.rename(ROOT/'submission')
        except BaseException:
            backup.rename(ROOT/'submission'); raise
        promoted=True
        command(['rtk','proxy',sys.executable,str(ROOT/'scripts/verify-custom-gds.py'),'--require-ready'],'promoted-verification.log')
        clean_index()
        for name,expected in plan['source_tools'].items():
            if sha(ROOT/name)!=expected: raise RuntimeError(f'Packaging tool changed before staging: {name}')
        command(['rtk','git','add','submission',*TOOLS],'git-add.log')
        staged=git('diff','--cached','--name-only','-z').split('\0')
        if any(name and not (name.startswith('submission/') or name in TOOLS) for name in staged):
            raise RuntimeError('Unexpected staged path; refusing commit')
        manifest=json.loads((ROOT/'submission/MANIFEST.json').read_text())
        names=['submission/'+name for name in manifest['files']]+list(TOOLS)
        entries=git('ls-files','-s','-z','submission',*TOOLS).split('\0')
        indexed={r.split('\t',1)[1]:r.split()[1] for r in entries if r}
        hashes=subprocess.check_output(['rtk','proxy','git','hash-object','--no-filters','--stdin-paths'],cwd=ROOT,text=True,input='\n'.join(names)+'\n').splitlines()
        if not all(indexed.get(name)==value for name,value in zip(names,hashes)):
            raise RuntimeError('Staged payload bytes differ from verified files')
        command(['rtk','git','diff','--cached','--check'],'staged-check.log')
        # Review scope, exact staged byte identities, the manifest, and complete
        # signoff reports before the narrowly scoped local commit.
        (work/'REVIEW.json').write_text(json.dumps(dict(staged=staged,manifest_sha256=sha(ROOT/'submission/MANIFEST.json'),
            exact_payloads_verified=len(names),gds_sha256=manifest['gds_sha256'],required_gates=manifest['status']),indent=2)+'\n')
        command(['rtk','git','commit','-m','build: promote verified fanout ECO package','-m',
            'Require fresh extracted timing/electrical checks, routing, antenna, DRC/LVS, grid, Tiny Tapeout precheck and all six gate tests. Preserve the prior package in Git history.\n\nHosted validation and portal acceptance remain pending.'],'commit.log')
        commit=git('rev-parse','HEAD').strip()
        entry=f'\n\n## {datetime.datetime.now().astimezone().isoformat()} — Verified fanout ECO packaged\n\nThe gated continuation passed fresh extracted all-corner timing/electrical checks, routing, antenna, DRC/LVS, grid/bbox, exact-GDS Tiny Tapeout precheck and all six gate tests. The candidate package passed strict integrity/readiness checks and exact staged-byte checks, and was committed locally as {commit}. GDS SHA-256: {manifest["gds_sha256"]}. The prior package remains in Git history and {backup.relative_to(ROOT)}. Reports and actual executed scripts are retained in submission/evidence. No push or portal submission occurred; hosted validation and portal acceptance remain pending.\n'
        for name in ('flow.md','decisions.md'):
            with (ROOT/name).open('a') as stream: stream.write(entry)
        record('VERIFIED_PACKAGE_COMMITTED_LOCALLY',commit=commit,gds_sha256=manifest['gds_sha256'],backup=str(backup))
        return 0
    except Exception as error:
        # Retain every directory for recovery; never reset or discard a user's
        # index/worktree. An already promoted package remains reviewable locally.
        record('STOPPED_AT_FAILED_GATE',reason=str(error),package_promoted=promoted,backup=str(backup) if backup.exists() else None)
        print(str(error),flush=True)
        return 1

if __name__=='__main__': raise SystemExit(main())
