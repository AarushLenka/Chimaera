# Retry3 two-branch short repair — 2026-10-31

The `_18383_`/`net1293` Metal3 crossing is repaired in a new isolated bounded
checkpoint. Fresh native DRC improves197→195 with zero added markers. Actual
GDS-extracted LVS improves net deficit106→105 and removes only `_18383_`
from the bad-reference-net set. `net1293` remains shorted with `_17050_` elsewhere. **LVS still fails; Phase7 remains incomplete.
No candidate is promoted.**

## Exact checkpoint and source

- Candidate: `.local-cmos5l/drc-18383-two-branch-20261031/`.
- Status: `BOUNDED_ZERO_FANOUT_NATIVE195_LVS_IMPROVED_NOT_SIGNOFF`.
- ODB SHA256: `0320bb132383fcd12a82d540a97e5c3b3f252a61fff85871b7f5f687e5c1064f`.
- Native report SHA256: `6392580491e9274b09c4aea7bc171f2aaeeaee13982fc4ce297f7f42f6346bb2`.
- Exact GDS: `01-klayout-streamout/tt_um_chimaera.gds`.
- GDS SHA256: `c12496e2db7b476b0fb37334d170381f70f3b38b2d0077ab3f6ec70674af284a`.
- Powered netlist SHA256: `4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6`, byte-identical to exact197.

Exact197 remains immutable at
`.local-cmos5l/drc-454-left-reattach-20261031/candidate.odb`, SHA256
`2080ed10a8052d18a50d63d3075f474c70e64b5e284b74c8e0ace136bf3e8454`.
Its native report, exact GDS and powered netlist hashes were reverified. All earlier
checkpoints, rejected candidates, fallback, interrupted/recovery runs and finalized
manifests remain preserved. The new195 candidate may serve as the next bounded
experimental source; it is not a promoted submission replacement.

## Complete physical correction

Both original M3 paths4 and11 reach the same crossing around
(749.615,196.460)–(749.840,196.660)µm. Replacing either segment alone leaves named
partner overlap. Complete route/terminal/pin/via maps and transformed obstruction,
regular-route and special-wire obstacles were mapped before mutation.

The correction reconnects both retained components using an M3 span at y196.140µm,
a new `Via3_XY` at(747.430,196.140)µm, and a70nm M4 join to the existing trunk at
x747.360µm. Every original target via and both original terminals remain. An exact
520nm original M3 tail, x747.360–747.880µm at y196.560µm, remains at the original
lower landing. The initial complete corridor left that landing with only60900nm²
of M3 and failed the144000nm² guard. Its corridor, script, exit1 and rejection are
preserved. The corrected tail retains proven original metal and passes the full
guard; the area requirement was not weakened.

Independent guards pass all six proposed route/via shapes, full target continuity,
foreign clearances, same-net new-cut spacing, mapped bounds and every M2–M4 layer
component's0.144µm² minimum area. All new routing stays in M3/M4 within inherited
M2–M4. Net1293 and every unrelated raw wire are unchanged after ODB serialization
and readback. Cells, masters, placements, orientations, connections, ports, special
wires and die bounds are preserved. Exact metal union increases0.0782µm²
(M3:+0.0579; M4:+0.0203); M1/M2, cell area and the fixed6×4 footprint are unchanged.
Resolved configuration and original20ns SDC are byte-identical.46 configuration/PDK
input hashes and six Liberty hashes were verified.

## Fresh bounded checks

| Check | Result |
| --- | --- |
| Whole-die native DRC |197→195; two exact M3 short markers removed, zero added |
| Cumulative native comparison |270→195;75 exact markers removed, zero added |
| Baseline/candidate FF/TT/SS fanout-only |All six checks zero |
| Native antenna |Zero net and pin violations |
| Placement |PASS, explicit completion marker |
| Baseline/candidate read-only VPWR/VGND connectivity |PASS |
| KLayout semantic edge-pair comparison |16→16;0 added,0 removed |
| GDS-based Netgen LVS |Still FAILS; layout nets51911→51912, reference52017 unchanged |

The fanout reports contain no violated rows following successful fresh tool
execution; their empty content is bound to the completed worker, Tcl inputs and
report hashes, rather than treated as a standalone placeholder result. SDC max10
and effective library default8 remain unchanged. Fanout-only checks provide no
SPEF/extracted setup/hold/slew/capacitance qualification.

Exact ODB→DEF/netlists→GDS export is bound by `EXPORT-INPUTS.json` and
`EXPORT-HASHES.json`. The independent GDS proof finds all six proposed shapes with
zero missing area. Two separating M3 boxes become empty:

```text
[749640,196240,749840,196460]
[747980,196460,749615,196660]
```

Their source-GDS metal areas are44000 and327000nm²; both candidate areas are zero.
Complete final named `_18383_`/`net1293` route unions have zero same-layer overlap on
M2/M3/M4. The unchanged partner's full route map is independently bound in
`UNCHANGED-PARTNER.json`.

Magic extraction uses actual GDS with `MAGIC_EXT_USE_GDS=true` and
`MAGIC_EXT_ABSTRACT=false`. Netgen retains52847 devices on each side, with zero
device difference, unmatched devices, property failures and unmatched pins.
LVS errors107→106 and net deficit106→105. Bad-reference names174→173: only
`_18383_` is removed; zero names are added. Net1293 remains paired with _17050_
at the separate M2 crossing near(765.5,216.0)µm. The report still says
“Netlists do not match.” No fresh Magic DRC or extracted timing exists for195.

Fresh correlation finds174 short markers,
109 distinct pairs,173 affected nets
and68 graph components.173−68=105 matches the observed
LVS deficit105, and all173 native-short names exactly match all173 bad-reference
names. Normalization handles only whitespace, leading Verilog escape and escaped
brackets. This is aggregate correlation, not individual extracted-layout-net
partition matching. Marker counts, graph components and LVS errors are not
independent physical defect counts. Remaining native findings are174 shorts plus
21 spacing: M2=133/18, M3=8/2, M4=33/1.

## Preserved census and unsuccessful searches

Main preservation session:
`.local-cmos5l/drc-untried-primitive-screen-20261031/`.
Verified actual live state, reran the latest audit, and snapshotted all207 actual
dirty files and current chronology prefixes before edits. Historical routing bases,
attempt manifests and reports conservatively selected106 affected nets not
previously targeted;105 decoded fully. The clock net with unsupported junction
opcode11 was excluded. Eight regions include full target routes and surrounding
regular, pin, transformed obstruction and special geometry.

All3248 adjacent-layer proposals,414 same-layer endpoint detours and2073 complete
two-net primitive proposals failed foreign clearance. These5735 include topology
and via-orientation variants, not independent defects. The632 coupled hypotheses
prompted210 full blocker maps. Three complete coupled component searches exhausted
their finite graphs(187174,134528,132058 unique nodes).17 direct component searches
also exhausted their graphs; no partial route was accepted. Their catalogs,
requests, maps, corridors and full logs remain preserved.

A wrapper naming collision occurred after the first direct search completed. Its
exit1 and original result remain; the corrected continuation skips that completed
net/path pair. A separate distance-index validation wrapper wrote its first300
queries before stopping; its premature900-query label is explicitly superseded by
the complete900-query passing record. Both records and preparation-error notes
remain preserved. The exact indexed distance was used for the successful two-path
search, which found its corridor after413 unique expansions. A broader retained-via
landing variant was prepared but deferred once this complete correction passed.
Finite failures are not physical impossibility proofs. Do not rerun one-shot
preparation, capture, rejected-only seal or finalization helpers.

All17 detached pinned-image containers are stopped and retained; network is disabled.
The layout worker had a12CPU limit, other jobs4CPU limits. Full timestamped logs
are captured under `execution-logs/`; the three expected container exit1 records are
the direct wrapper failure, initial area-guard rejection and incorrect review
expectation after the physical tools completed successfully. The original component
is three nets(_17050_,_18383_,net1293), so the repair frees only _18383_. The
corrected review uses existing physical artifacts without rerunning tools. A console
summary also retained stale literals; `CORRELATION.json` and its explicit
`CORRELATION-RECEIPT.json` bind the actual173 names,68 groups and105 deficit. All207 preexisting
dirty files and the historical audit chain are preserved. This new root report
makes208 dirty files; `flow.md` and `decisions.md` remain append-only. No finalized
historical manifest was rewritten; exact before snapshots substitute only for
historical chronology-hash reads.

Manifests: `PRESESSION-FILES.json`, `SESSION-DIRECTORIES-v2.json`, `ATTEMPTS.json`,
`EXECUTIONS.json`, `REPORT-HASHES.json`, `EVIDENCE-HASHES.json`, `AUDIT.json`,
`audit.log`. Candidate evidence includes `PROPOSAL.json`, `INVARIANTS.json`,
`NATIVE-DELTA.json`, `BOUNDED-REVIEW.json`, `GDS-SHAPE-PROOF.json`,
`KLAYOUT-DELTA-v2.json`, `LVS-IMPROVEMENT-v2.json`, `CORRELATION.json` and `RESULT.json`.

Read-only verifier:

```sh
rtk proxy python3 -B .local-cmos5l/drc-untried-primitive-screen-20261031/audit-session.py
```

## Acceptance boundary and next work

Zero max-fanout remains the user's working policy, not new external Tiny Tapeout/
Jane Street evidence or proof of malfunction. Zero native markers is not asserted
as a specific external acceptance requirement. Remaining real shorts and failed
LVS require repair. Use exact195 only as the next preserved bounded experimental
source, without promoting or overwriting it. Require a different complete mapped
topology and the same independent/native/fanout and actual exact-GDS improvement
gates for further corrections. After routing/connectivity/layout closure, perform
fresh extracted20ns FF/TT/SS timing/electrical, remaining antenna/functional checks,
final-layout DRC/LVS and exact-GDS precheck before considering promotion.
