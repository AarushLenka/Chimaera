# Remaining notch correction and covered-marker diagnostic — 2026-10-26

The physical candidate passes fresh full-die native DRC at **217 → 213 markers**,
with 4 exact markers removed and none added. It remains a bounded native
checkpoint, not extracted or complete physical signoff. Phase 7 remains incomplete.

## Exact lineage

All three independent tests start from the unchanged 217-marker ODB:
`.local-cmos5l/drc-small-jogs-notch-20261026/candidate.odb`, SHA256
`f4981de81de79e217aceeff409504d0c9399a5b22126ae57c52956b420d2a06f`.

The preferred physical candidate is
`.local-cmos5l/drc-remaining-notches-area-20261026/candidate.odb`, SHA256
`8e0d331a0f7136817f58eaeee677a9fc4d2a91f302f45db2a7bf468cdb761022`.
Its authoritative current native repair list is `candidate-whole-die.drc` in the
same directory. Against the original fresh 270-marker baseline, it removes
57 exact markers and adds none. These are marker counts, not independent
defect counts; retained flow reports remain unsuitable as repair lists.

The current 213-marker list contains 184 shorts and 29 spacing markers:

| Layer | Shorts | Spacing |
| --- | ---: | ---: |
| Metal2 | 134 | 25 |
| Metal3 | 10 | 3 |
| Metal4 | 40 | 1 |

## Two-wire physical correction

Fresh mapping from the exact 217-marker source includes 477 regular shapes and
six special-wire shapes across seven current nonclock same-net-marker windows.
The `_07614_` Metal2 U-shaped route has a real 115 by 420 nm uncovered notch.
An added RECT fills exactly 48,300 nm² of missing metal, with 475 nm screened
clearance to the nearest foreign geometry. Its original segments/vias remain.

The selector decoder `_01_` route loses its 45/25 nm jog and uses a straight
Metal2 access plus a 20 nm connector. The first trial removed 10,250 nm² but fell
below the pinned Metal2 AREA rule: 136,575 nm² versus the 144,000 nm² minimum.
That trial is explicitly rejected at 217 → 214: four removed and one new minimum-
area marker. Its evidence remains in `drc-remaining-notches-20261026/`.

The preferred variant extends the existing area patch downward by a computed
40 nm, adding 8,000 nm² with 280 nm foreign clearance. Exact local union area is
then 144,575 nm². It starts independently from217, not from the rejected ODB.
All original vias and RECT patches remain. Its old same-net marker regions are
already covered by the old metal union, so a change in marker count is not proof
of an independent manufactured spacing defect. The actual metal trimming and
the full-die native result are recorded separately.

Only these two wire encodings/shapes change. Every unrelated wire and every
instance, master, location, orientation and terminal connection is preserved.
Both target nets retain their original terminals and via counts in one geometric
component. Native antenna checking reports zero violating nets and pins.
These target proofs do not replace complete design LVS.
The copied connectivity script's legacy stdout says "Three"; its retained JSON
and PLAN correctly contain the two targets tested in each trial.

## Separate zero-metal-change diagnostic

The `net1433` Metal4 and `net2651` Metal2 same-net marker regions are wholly
covered by the existing metal union. The separate diagnostic adds one redundant
RECT to each wire, with **exactly zero added or removed metal union**. It does not
use the physical candidate as input.

Directory: `.local-cmos5l/drc-covered-marker-20261026/`.
Diagnostic ODB SHA256: `253c797d33890dd3a1b9d77097da3afa8aa25dff81a85c3178651c124fd6e387`.
Fresh full-die result: **217 → 217**,
0 exact markers removed and
0 added. Disposition: `DIAGNOSTIC_MARKERS_UNCHANGED`.

This test is evidence about native marker response to route representation.
It is not a claimed physical improvement, a defect waiver, proof of an internal
checker mechanism, or a promoted checkpoint. This also does not establish the
historical retained-flow-marker mechanism. The exact marker multiset remains
unchanged, so redundant covered RECTs provide no marker-removal workaround.
Keep this diagnostic separate from
the physical candidate and use the latter's fresh report for subsequent repair.

## Tools, evidence and gate boundary

All tests use detached network-disabled containers pinned to
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`,
OpenROAD `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`, and source PDK
`IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`.
Technology is embedded in the hash-bound ODB; no external PDK reload occurs.
Native checks cover the full die `{0 0 1289280 710640}` DBU, including all affected
routes. Scripts, maps, regular/special occupancy, exact proposal/shape guards,
union deltas, full native reports, connectivity/antenna evidence, execution logs
and metadata, final dispositions and payload hashes are retained.

The map/evidence directory is `.local-cmos5l/drc-remaining-notches-map-20261026/`.
Run its `audit-native.py` with either trial directory to verify the corresponding
bounded evidence. `audit-preservation.py` checks manifests and prior dirty work.
Audit PASS does not establish extracted signoff or submission readiness.

The original package verifier passes all 277 hashes with fixed 6×4/20 ns and the
exact fallback GDS's recorded passing precheck. The original fanout findings have
unresolved applicability/acceptance; they do not prove malfunction or mandatory
repair. Original GDS, recovery archive, baseline ODBs, RTL, constraints, package
PLAN and preexisting dirty changes are preserved. Only chronological entries are
appended to flow.md and decisions.md. No full flow, extraction, package promotion,
push, submission or external message occurs.

Continue mapping a remaining marker against the exact 213-marker ODB. Any further
physical correction must preserve unrelated geometry/placement/connections and
pass fresh whole-route/full-die checks with no new violations. A replacement
still needs DRC closure, fresh extracted FF/TT/SS timing/electrical, antenna,
complete Magic/KLayout DRC and LVS, final GDS, Tiny Tapeout precheck and an
exact-artifact audit before promotion.
