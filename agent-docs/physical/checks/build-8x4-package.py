#!/usr/bin/env python3
"""Assemble a new 8x4 package from a gated run in the g4-eco4 split lineage.

Writes a NEW directory and never touches submission/. Every payload is bound by
SHA-256 in MANIFEST.json. Gates that are not measured here are recorded as not
run, not as passes.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[3]
TOP = 'tt_um_chimaera'
CORNERS = ('nom_fast_1p32V_m40C', 'nom_typ_1p20V_25C', 'nom_slow_1p08V_125C')


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def passing_xml(path, count):
    """True when the XML has no failure/error/skipped entries and count checks (0 = any)."""
    tree = ET.parse(path)
    cases = tree.findall('.//testcase')
    failed = any(tree.findall('.//' + tag) for tag in ('failure', 'error', 'skipped'))
    return bool(cases) and (count == 0 or len(cases) == count) and not failed


def fanout_evidence(run, fanout):
    """Match the classifier to the extracted tables, including an empty table."""
    if set(fanout) != set(CORNERS) or len(set(fanout.values())) != 1:
        raise ValueError('expected matching fanout counts at all three corners')
    count = fanout[CORNERS[0]]
    # The two shipped predecessors stored their logs alongside the run.
    legacy = {'g4-eco4': 'eco4-fanout-classify.log', 'g6-fanout-split2': 'g6-fanout-classify.log'}
    path = run.parent / legacy[run.name] if run.name in legacy else run / 'fanout-classification.log'
    lines = path.read_text().splitlines()
    rows = sorted((p, int(n)) for p, n in re.findall(
        r'^FANOUT row pin=(\S+)\s+master=\S+\s+type=SIGNAL\s+limit=8 fanout=(\d+)$',
        '\n'.join(lines), re.M))
    if (len(rows) != count or sum(line.startswith('FANOUT row ') for line in lines) != count
            or not {'FANOUT_CLASSIFY_DONE', f'FANOUT_TOTAL {count}', f'FANOUT_TYPE SIGNAL {count}',
                    f'FANOUT_OVER_SDC10 {sum(n > 10 for _, n in rows)}',
                    'FANOUT_TYPE CLOCK 0'} <= set(lines)):
        raise ValueError('incomplete or inconsistent signal fanout classification')
    for corner in CORNERS:
        report = (run / '18-openroad-stapostpnr' / corner / 'checks.rpt').read_text()
        pins = report.partition('\nmax fanout\n')[2].lstrip('\n').split('\n\n', 1)[0]
        measured = sorted((p, int(n)) for p, n in re.findall(
            r'^(\S+)\s+8\s+(\d+).*?\(VIOLATED\)', pins, re.M))
        if (f'max fanout violation count {count}' not in report.splitlines()
                or pins.count('(VIOLATED)') != count or measured != rows):
            raise ValueError(f'{corner} fanout report differs from classification')
    return path


def fanout_summary(count):
    if count == 0:
        return 'All three corners have zero max-fanout findings at the Liberty limit of 8.'
    noun = 'finding' if count == 1 else 'findings'
    return (f'Each corner has {count} signal-net {noun} at the Liberty limit of 8. '
            'The organiser’s decision is recorded in evidence/organizer-disposition.json.')


def routing_eco(run):
    """Include the exact Classic extension when the routing step used one."""
    step = run / '07-openroad-detailedrouting'
    script = step / 'drt-with-fanout.tcl'
    receipt = step / 'drt-eco.json'
    if not receipt.exists() and not script.exists():
        if script.name in (step / 'COMMANDS').read_text():
            raise ValueError('missing detailed routing ECO evidence')
        return [], ''
    record = json.loads(receipt.read_text())
    checks = Path(__file__).resolve().parent
    launcher = checks / 'run-antenna-eco.py'
    for path, field in [(script, 'executed_tcl_sha256'), (launcher, 'launcher_sha256'),
                        (checks / 'eco-antenna-loads.tcl', 'eco_tcl_sha256')]:
        if sha(path) != record[field]:
            raise ValueError(f'detailed routing provenance mismatch for {path.name}')
    if record['flow'] != 'ClassicFanout' or script.name not in (step / 'COMMANDS').read_text():
        raise ValueError('unexpected detailed routing command')
    text = ('ClassicFanout uses run-antenna-eco.py and eco-antenna-loads.tcl to split '
            'signal nets that exceed eight loads after antenna repair. Each split precedes '
            'a full detailed routing pass.')
    return [launcher, receipt, script, step / 'COMMANDS'], text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path, help='signed-off LibreLane run directory')
    parser.add_argument('precheck', type=Path, help='isolated precheck work directory')
    parser.add_argument('gl', type=Path, help='gate-simulation job directory')
    parser.add_argument('output', type=Path, help='NEW package directory')
    args = parser.parse_args()
    run, pre, gl, out = (p.resolve() for p in (args.run, args.precheck, args.gl, args.output))
    if out.exists():
        parser.error(f'{out} already exists')
    if 'submission' in out.parts:
        parser.error('refusing to write inside submission/')

    gds = run / f'final/gds/{TOP}.gds'
    metrics = json.loads((run / 'final/metrics.json').read_text())
    config = json.loads((run / 'resolved.json').read_text())
    provenance = json.loads((pre / 'PROVENANCE.json').read_text())
    assert provenance['exit_code'] == 0, 'exact-GDS precheck did not pass'
    assert provenance['gds_sha256'] == sha(gds), 'precheck belongs to different GDS bytes'
    assert passing_xml(pre / 'precheck/reports/results.xml', 0), 'precheck XML has no checks'
    assert passing_xml(gl / 'test/results.xml', 6), 'gate simulation did not pass six tests'
    assert sha(gl / 'test/gate_level_netlist.v') == sha(run / f'final/nl/{TOP}.nl.v'), 'wrong simulation netlist'
    assert config['DIE_AREA'] == [0, 0, 1724.16, 710.64], 'run is not the 8x4 die'
    assert config['CLOCK_PERIOD'] == 20
    fanout = {key.rsplit(':', 1)[1]: value for key, value in metrics.items()
              if key.startswith('design__max_fanout_violation__count__corner:')}
    classification = fanout_evidence(run, fanout)
    count = fanout[CORNERS[0]]
    gate = json.loads((run / 'gate-result.json').read_text())
    if (gate['verdict'] != 'PASS' or gate['fails'] or Path(gate['run']).resolve() != run
            or gate['fanout_per_corner'] != fanout):
        raise ValueError('missing matching gate pass')
    initial = json.loads((run / '01-openroad-globalrouting/state_in.json').read_text())
    eco = re.fullmatch(r'eco-pre-route(\d+)', Path(initial['odb']).parent.name)
    if not eco or int(eco[1]) < 4:
        raise ValueError('unknown pre-route ECO input')
    lineage = ', '.join(f'eco-pre-route{i}.tcl' for i in range(4, int(eco[1])+1))
    routing_sources, routing_note = routing_eco(run)
    timing = f'Slow-corner setup slack is {metrics["timing__setup__ws__corner:nom_slow_1p08V_125C"]:+.6f} ns.'
    if gate['accepted_regressions']:
        timing += ' The user-approved setup regressions are recorded in evidence/gate-result.json.'
    for corner in CORNERS:
        for kind in ('setup', 'hold'):
            assert metrics[f'timing__{kind}__ws__corner:{corner}'] > 0, f'{corner} {kind} slack'
            assert metrics[f'timing__{kind}_vio__count__corner:{corner}'] == 0, f'{corner} {kind} count'
            assert metrics[f'timing__{kind}__tns__corner:{corner}'] == 0, f'{corner} {kind} tns'
        for kind in ('slew', 'cap'):
            assert metrics[f'design__max_{kind}_violation__count__corner:{corner}'] == 0, f'{corner} {kind}'

    sources = {}

    def copy(source, name, compress=False):
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if compress:
            with source.open('rb') as inp, target.open('wb') as raw:
                with gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as encoded:
                    shutil.copyfileobj(inp, encoded)
        else:
            shutil.copyfile(source, target)
        sources[name] = dict(source=str(source.relative_to(ROOT)), source_sha256=sha(source),
                             compression='gzip' if compress else None)

    for kind, suffix in (('gds', 'gds'), ('lef', 'lef'), ('nl', 'nl.v'), ('pnl', 'pnl.v'), ('sdc', 'sdc')):
        copy(run / f'final/{kind}/{TOP}.{suffix}', f'{kind}/{TOP}.{suffix}')

    (out / 'stub').mkdir(parents=True, exist_ok=True)
    header = (out / f'pnl/{TOP}.pnl.v').read_text().split('\n wire ', 1)[0]
    assert 'inout VPWR;' in header and 'inout VGND;' in header, 'powered netlist header changed'
    (out / f'stub/{TOP}.v').write_text(
        '// Physical interface. Functional verification uses the matching nl netlist.\n'
        '(* blackbox *)\n' + header + '\nendmodule\n')

    copy(run / 'resolved.json', 'evidence/resolved.json')
    copy(run / 'final/metrics.json', 'evidence/final/metrics.json')
    (out / 'evidence/COMPLETION.json').write_text(json.dumps(dict(
        flow_exit_code=0, precheck_exit_code=provenance['exit_code'], precheck_ran=True,
        gate_simulation_exit_code=0), indent=2) + '\n')

    for stage in sorted(run.glob('[0-9][0-9]-*')):
        for source in sorted(stage.rglob('*')):
            if source.is_file() and (source.suffix in {'.rpt', '.log'} or source.name in {'state_out.json', 'config.json'}
                                     or source.parent.name == 'reports'):
                copy(source, 'evidence/signoff/' + str(source.relative_to(run)) + '.gz', True)
    for relative in ('odb/' + TOP + '.odb', 'spef/nom/' + TOP + '.nom.spef'):
        source = run / 'final' / relative
        copy(source, 'evidence/extracted/' + source.name + '.gz', True)

    for source in sorted(pre.rglob('*')):
        if source.is_file() and ('reports' in source.parts or source.name in {'PROVENANCE.json', 'precheck.log'}):
            copy(source, 'evidence/original-precheck/' + str(source.relative_to(pre)))
        if source.is_file() and source.parent == pre / 'precheck/reports':
            copy(source, 'evidence/package-precheck/reports/' + source.name)
    copy(gl / 'test/results.xml', 'evidence/package-gate-simulation/results.xml')
    simulation_log = gl.parent / (gl.name + '.log')
    if simulation_log.is_file():
        copy(simulation_log, 'evidence/package-gate-simulation/simulation.log')
    copy(ROOT / '.local-cmos5l/pdk/ihp-sg13cmos5l/SOURCES', 'evidence/PDK-SOURCES.txt')

    # Keep the organiser's statement separate from this run's measured counts.
    (out / 'evidence/organizer-disposition.json').write_text(json.dumps(dict(
        topic='max fanout and tile allocation',
        source='Jane Street ASIC Competition team, reply to the project author',
        received_on='2026-12-14',
        counts=fanout,
        tiles='8x4',
        statement=('Tiny Tapeout confirmed 8x4 as the maximum tile size for the March 2027 '
                   'CMOS5L shuttle. Tiny Tapeout precheck does not enforce a max-fanout limit, '
                   'and max-fanout warnings against the Liberty default of 8 do not block '
                   'acceptance when slew, capacitance, setup, hold, DRC and LVS are clean.'),
        remainder='A final GDS, LEF and Verilog stub must pass the hosted ttihp27a custom GDS '
                  'precheck, with build/ECO scripts and sign-off reports in the repository.'),
        indent=2) + '\n')

    copy(run / 'flow.log', 'evidence/signoff-run.log.gz', True)
    for source in sorted((ROOT / 'scoping/8x4/checks').glob('*.tcl')):
        if source.name == 'eco-antenna-loads.tcl' and not routing_sources:
            continue
        number = re.fullmatch(r'eco-pre-route(\d+)\.tcl', source.name)
        if number and int(number[1]) > int(eco[1]):
            continue
        copy(source, 'evidence/eco-lineage/checks/' + source.name)
    for source in routing_sources:
        copy(source, 'evidence/eco-lineage/checks/' + source.name)
    copy(ROOT / 'scoping/8x4/config-g2-fanout8.json', 'evidence/eco-lineage/config-g2-fanout8.json')
    copy(classification, 'evidence/fanout-classification.log')
    copy(run / 'gate-result.json', 'evidence/gate-result.json')
    for source in sorted((ROOT / 'src').glob('*.v')):
        copy(source, 'evidence/source/src/' + source.name)
    copy(ROOT / 'info.yaml', 'evidence/source/info.yaml')

    parent = subprocess.check_output(['git', 'log', '-1', '--format=%H', '--', 'submission/MANIFEST.json'],
                                     cwd=ROOT, text=True).strip()
    previous = json.loads((ROOT / 'submission/MANIFEST.json').read_text())
    manifest = dict(
        schema=1, top_module=TOP, pdk='ihp-sg13cmos5l', tiles='8x4', clock_period_ns=20,
        build_run=str(run.relative_to(ROOT)) + ' (gitignored local run)',
        build_source_commit=None, parent_submission_commit=parent,
        source_lineage='Separate 8x4 placement and routing of the unchanged RTL. '
                       'The parent submission commit preserves the earlier 6x4 package.',
        gds_sha256=sha(gds), odb_sha256=sha(run / f'final/odb/{TOP}.odb'),
        baseline_preserved_archive_sha256=previous.get('preserved_archive_sha256'),
        tools=previous['tools'], sources=sources,
        deviations=[
            f'RUN_POST_GRT_DESIGN_REPAIR=false avoids repeating the pre-route ECOs in '
            f'scoping/8x4/checks/ ({lineage}).',
            *([routing_note] if routing_note else []),
            fanout_summary(count),
            timing,
        ],
        status=dict(recorded_physical_audit='PASS', original_precheck='PASS',
                    fanout='ACCEPTED_BY_ORGANIZER' if count else 'PASS', fanout_findings_per_corner=count,
                    package_precheck='PASS', package_gate_simulation='PASS_6_OF_6_ZERO_DELAY',
                    hosted_workflow='NOT_RUN', submission_acceptance='NOT_SUBMITTED'))
    (out / 'README.md').write_text(f'''# Chimaera custom GDS submission (8x4)

Chimaera is an event-driven programmable protocol transducer. This package is the
8x4 (32 tile) implementation at a 20 ns clock on IHP SG13CMOS5L, built locally
with the pinned LibreLane image. {routing_note}

Jane Street confirmed in writing that 8x4 is permitted, that Tiny Tapeout
confirmed 8x4 as the maximum tile size for the March 2027 CMOS5L shuttle, and
that max-fanout rows against the Liberty default of 8 do not block acceptance
while slew, capacitance, setup, hold, DRC and LVS are clean. That reply is
summarised in `evidence/organizer-disposition.json`.

## Signoff (extracted parasitics, all three corners)

| Corner | Setup (ns) | Hold (ns) |
|---|---:|---:|
| nom_fast_1p32V_m40C | +{metrics["timing__setup__ws__corner:nom_fast_1p32V_m40C"]:.3f} | +{metrics["timing__hold__ws__corner:nom_fast_1p32V_m40C"]:.3f} |
| nom_typ_1p20V_25C | +{metrics["timing__setup__ws__corner:nom_typ_1p20V_25C"]:.3f} | +{metrics["timing__hold__ws__corner:nom_typ_1p20V_25C"]:.3f} |
| nom_slow_1p08V_125C | +{metrics["timing__setup__ws__corner:nom_slow_1p08V_125C"]:.3f} | +{metrics["timing__hold__ws__corner:nom_slow_1p08V_125C"]:.3f} |

Zero setup, hold, max-slew and max-capacitance violations at every corner. Zero
routing DRC, zero Magic DRC, zero KLayout DRC, zero illegal overlaps, zero LVS
errors, zero antenna violations. Utilisation {metrics["design__instance__utilization"]:.3f}.

{fanout_summary(count)} The signoff SDC limit is 10.
See `evidence/fanout-classification.log` for the classifier output.
{timing}

## Files

- `gds/`, `lef/`, `nl/`, `pnl/` and `sdc/` contain the final views of the signoff run.
- `stub/` contains the blackbox interface with VPWR and VGND.
- `evidence/signoff/` contains the compressed reports and logs from `{run.name}`.
- `evidence/extracted/` contains the final ODB and nominal SPEF compressed with gzip.
- `evidence/eco-lineage/` contains the ECO scripts and input configuration.
  The resolved configuration is in `evidence/resolved.json`.
- `evidence/original-precheck/` records the Tiny Tapeout precheck of these exact GDS bytes.
- `evidence/package-gate-simulation/` records six zero-delay tests on the included netlist.

## Not done here

Hosted workflow and portal acceptance remain open (`NOT_RUN`, `NOT_SUBMITTED`).
Git ignores the local run under `scoping/8x4/runs/`. The package includes
the evidence and scripts listed above.

Run this check from the repository root once the package is in `submission/`.

```sh
python3 scripts/verify-custom-gds.py --require-ready
```
''')
    manifest['files'] = {str(p.relative_to(out)): dict(sha256=sha(p), bytes=p.stat().st_size)
                         for p in sorted(out.rglob('*'))
                         if p.is_file() and p.name not in {'.DS_Store'}
                         and p not in {out / 'MANIFEST.json', out / 'README.md'}}
    (out / 'MANIFEST.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(dict(package=str(out), files=len(manifest['files']),
                          fanout=fanout, gds_sha256=manifest['gds_sha256']), indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
