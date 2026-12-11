# Retry3 small-jog and notch checkpoint — 2026-10-26

The latest experimental ODB has **217 fresh full-die native DRC markers**, down
from the preceding 230-marker checkpoint: thirteen exact markers removed and none
added. It is a bounded native checkpoint, not extracted or physical signoff and
not a replacement submission package. Phase 7 remains incomplete.

## Exact source and retained variants

Every trial starts independently from the unchanged 230-marker ODB:
`.local-cmos5l/drc-22723-coupled-20261026/candidate.odb`, SHA256
`244ed8799db1ac9824e58335de5d8c010aa2ad108213ec0594aa3a32efc5b140`.

| Trial directory under `.local-cmos5l/` | Full-die native comparison | Disposition |
| --- | --- | --- |
| `drc-small-jogs-20261026/` | 230 → 219; 12 removed, **1 added** | Rejected: selector straightening moves its same-net Metal3 spacing marker. |
| `drc-small-jogs-patch-20261026/` | 230 → 218; 12 removed, 0 added | Native pass retained; net2114 loop shortening leaves its notch marker. |
| `drc-small-jogs-notch-20261026/` | 230 → 217; 13 removed, 0 added | Preferred bounded native checkpoint; preserves original net2114 segments and fills its measured notch. |

Candidate SHA256 values, in the same order:

```
e2120f5ee4411a81446516c7accd60993c12919e8e53cc8bacc3052faea01198
9e75f3ad32ad98e79e832854efbb7454b494bc924aec48299d28740ef19c74c8
f4981de81de79e217aceeff409504d0c9399a5b22126ae57c52956b420d2a06f
```

`RESULT.json` and `FINAL-STATUS.json` record the final disposition. Each repair's
earlier `STATUS.json` records only the candidate-write stage; it does not override
these later full-die results. The first trial is rejected despite its lower total.

## Physical correction and evidence

The preferred trial changes only seven wires. Five Metal2 jog corrections affect
`_15007_`, `_18377_`, `_23497_`, `net16126` and `net598`. Two added RECT patches
fill existing same-net notches on selector `net1650` and `net2114`, preserving
their original segments. All original vias and RECT paths remain unchanged.
The rectangle-union screen measures 56,125 nm² of added metal overall; it includes
regular routes, pins, obstructions and special wires rather than treating an empty
signal-only map as clearance proof.

The selector patch adds only the 35 × 60 nm uncovered notch on Metal3. The net2114
patch adds only the 5 × 175 nm uncovered notch on Metal2; its screened nearest
foreign geometry is 420 nm away. Native full-die checks, rather than the rectangle
screen alone, establish the zero-added-marker result.

All seven nets retain the same terminals and via counts in one geometric
component. Every unrelated wire encoding/shape and every instance, master,
location, orientation and terminal connection is unchanged. Native antenna
checking reports zero violating nets and pins. These continuity checks do not
constitute complete design LVS. No new extracted timing/electrical evidence exists
for these ODBs; earlier retry3 timing numbers do not qualify them.

The current native list is
`.local-cmos5l/drc-small-jogs-notch-20261026/candidate-whole-die.drc`:

| Layer | Shorts | Spacing |
| --- | ---: | ---: |
| Metal2 | 134 | 29 |
| Metal3 | 10 | 3 |
| Metal4 | 40 | 1 |
| Total | 184 | 33 |

Against the immutable original fresh 270-marker report, this candidate removes 53
exact markers and adds none. Marker counts are not independent defect counts. Do
not use retained flow reports, historical coordinates or the rejected candidate
as a current repair list.

## Read-only diagnoses preserved

The existing `_15096_` map remains a bounded fixed-neighbor no-path result, not an
impossibility proof. Pin reinspection identifies `_41706_/B` as `_15096_` and
`_41706_/C` as `_15097_`; a proposed access change must account for the isolated
small Metal1 C pin and its occupied neighborhood.

The new `.local-cmos5l/drc-15011-map-20261026/` contains 1,608 regular shapes and
five special-wire shapes from the 230-marker source. A direct Y-access Metal2
shortcut encounters net11832; a direct C-access Metal3 route encounters
`eco_fanout_20261020_343_net`. Those two measured proposals were rejected without
producing an ODB. They do not establish that every coupled correction is blocked.

`.local-cmos5l/drc-small-jogs-map-20261026/` preserves 812 regular and eleven
special-wire shapes across nineteen fresh same-net-marker windows, exact proposal
guards, clearance screens and the separate variant-generation scripts.

## Tools, audit and remaining gates

All native executions are detached, network-disabled containers using:

```
ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a
OpenROAD dcf36133a369abc8f3c5e5738cd4d82e4903c0e0
IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710
```

Technology comes from the hash-bound source ODB. Fresh `drt::check_drc` checks cover
the entire die `{0 0 1289280 710640}` DBU, including every affected route. Execution
metadata, logs, executed scripts, full native reports, continuity proofs,
invariants, exact multiset comparisons and `EVIDENCE-HASHES.json` are retained.
Run `audit-checkpoint.py` in each passing trial directory; `audit-rejection.py`
verifies the explicitly rejected trial. Audit PASS means the recorded native
evidence is consistent, not submission readiness.

The original submission verifier passes all 277 payload hashes with fixed 6×4 and
20 ns and the exact GDS's recorded passing precheck. Its original 428 fanout
findings per corner remain an unresolved applicability/acceptance issue; they do
not establish malfunction or mandatory repair. The original GDS and recovery
archive remain unchanged. RTL, constraints, dirty changes and packaging PLAN are
preserved. No full flow, extraction, promotion, push, submission or external
message occurred.

Continue from the 217-marker candidate's fresh report, map a remaining cluster
against that exact ODB, and require zero added native markers for every bounded
correction. A replacement still requires native closure, fresh FF/TT/SS extracted
timing/electrical, antenna, complete Magic/KLayout DRC and LVS, final GDS, Tiny
Tapeout precheck and an exact-artifact audit before promotion.
