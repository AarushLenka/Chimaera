# Retry3 pin-access spacing checkpoint — 2026-10-26

**Fresh full-die native DRC changes from 242 to 232 exact markers, with ten
removed and none added. The physical correction addresses eight spacing markers;
the other two removed markers belong to an unchanged short crossing that remains
present. These counts are not independent repaired defect counts.**

This is an isolated experimental ODB checkpoint, not a replacement submission GDS.
Phase 7 remains incomplete: the candidate still has native DRC findings and has
not undergone fresh extracted timing or complete physical signoff.

## Input, mapping and bounded correction

Input is the [previous coupled pin-access checkpoint](submission-retry3-local-repairs-20261025.md),
SHA256 `435a50ab4f0f257d0b3143c4b08a34a19d8810435c0b861e3be060e0c2a4659b`.
Its retained audit passed before this work. Docker showed no running containers
before the isolated checks; no duplicate hardening or full flow was started.

Read-only mapping of (838,150)–(853,165) microns records 1,434 routed, terminal and
transformed obstruction shapes plus four special power-wire shapes. Evidence is
`.local-cmos5l/drc-22723-map-20261026/`. Pin geometry identifies `_22723_` as the
connection between `_51216_/Y` and `_51217_/B1`.

The guarded correction changes only `_22723_`:

- Remove three fragments forming a 50 nm Metal2 jog around y160.440–160.860 microns.
- Extend the retained column at x844.320 from y157.710 to y160.805 microns.
- Move its Via1 landing from (844.320,160.860) to (844.320,160.805) microns and
  change Via1_YY to Via1_YX. The new Metal1 rectangle is wholly inside the existing
  continuous B1 pin; no Metal1 wire is added.

Measured different-net Metal2 clearance is at least 235 nm against the technology
LEF's 210 nm minimum for this width. The nearest Metal1 pin gap is 200 nm against
180 nm; nearest different-net Via1 cut clearance is 705 nm against 220 nm. These
rectangle checks preceded the physical test; native DRC supplies the actual result.

## Fresh checks and claim boundary

The complete old/new target route box plus a 1 micron margin is
(842695,144175)–(847825,162005) DBU. Fresh native checking gives **16 → 6**, ten exact
markers removed, zero added. Full-die checking at (0,0)–(1289280,710640) DBU
independently gives **242 → 232** with the identical ten removals and zero additions.
Compared with the original fresh 270-marker post-fill ODB, the accumulated exact
marker delta is 38 removed, none added.

Eight removals are spacing markers: five against net13806 and three same-net
markers around the jog and landing. Two other removed markers describe the
net1337 short near (844.375,156.870) microns. No changed shape intersects the
crossing's (844100,156500)–(844600,157200) DBU region, and net1337 is unchanged.
Two short markers remain there. **The physical short was not repaired.** The
internal reason for the short-marker multiplicity change is not proven.
`GEOMETRY-CLAIM-BOUNDARY.json` binds this limitation to the exact geometry delta.

Only `_22723_`'s wire encoding changes. All unrelated wire encodings/shapes and all
instances, masters, locations, orientations and terminal connections match the
input. Target geometric continuity retains both terminals and all four vias in
one component. Fresh native antenna checking reports zero violating nets/pins.
These checks do not replace complete LVS or fresh extracted timing.

The current 232 markers comprise Metal2 shorts 136, Metal3 shorts ten, Metal4 shorts
40, Metal2 spacing 41, Metal3 spacing four and Metal4 spacing one. There is no fresh
minimum-area or NS Metal marker.

Candidate: `.local-cmos5l/drc-22723-spacing-20261026/candidate.odb`.
SHA256: `1b036d016a32265cdad1c7284ee6375be6219dd199b42354499fc999a8b4581a`.
Scripts, exact ODBs, native reports, invariants, target connectivity, antenna,
technology/configuration, detached container execution metadata and hash manifests
are preserved alongside it. Audit with:

```sh
rtk proxy python3 .local-cmos5l/drc-22723-spacing-20261026/audit-checkpoint.py
```

## Remaining crossing and next work

A read-only finite-grid search across the mapped Metal2–Metal4 occupancy, including
special wires, finds no path between the retained endpoints around the net1337
crossing. This is a bounded conservative model, not proof that no repair exists.
It uses 200 nm wire width, 210 nm minimum metal clearance and 220 nm cut clearance;
it does not prove all width-dependent or corner rules. A leftward Metal1 extension
from net1337's B2 pin would encounter `_41676_/Y` (`_15070_`), so that shortcut is
rejected before mutation. No new bridge or coupled short correction is validated.

Further work should identify a measured coupled pin-access correction for this
crossing, or select another current cluster, before another isolated test. Do not
blindly sweep tracks or treat disappearing markers as resolved shorts. No full
flow is justified by this checkpoint alone.

Pinned image is `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
OpenROAD was reverified as `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`.
PDK source record remains `IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`;
native checks load the exact technology embedded in the hash-bound ODB, with no
external PDK reload.

The required 6×4 footprint and 20 ns clock are unchanged. Replacement still requires
DRC closure, fresh extracted FF/TT/SS setup/hold and electrical checks, antenna,
Magic/KLayout, complete LVS/connectivity, final GDS, Tiny Tapeout precheck and an
exact-artifact audit. No GDS/package promotion, RTL/constraint change, submission,
push or external message occurred. The original package verifier passed all 277
hashes in this session. Its 428 fanout findings per corner retain unresolved
applicability/acceptance; this work does not establish that original repair is
mandatory or that the preserved GDS malfunctions.
