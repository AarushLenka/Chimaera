# Retry3 three-net crossing repair — 2026-10-26

**A coupled physical-only correction clears the remaining `_22723_`/net1337
crossing. Fresh full-die native DRC changes from 232 to 230 exact markers,
removing both target short markers and adding none.** This is an experimental
native checkpoint, not extracted signoff or a replacement GDS.

Input is the [232-marker spacing checkpoint](submission-retry3-spacing-20261026.md),
SHA256 `1b036d016a32265cdad1c7284ee6375be6219dd199b42354499fc999a8b4581a`.
Its audit passed before this work. No hardening container was running before the
isolated diagnosis; no completed flow was restarted.

## Measured coupled correction

The earlier finite-grid route search held neighboring accesses fixed, and its
Metal1 shortcut hit an existing Y pin. A fresh map of the exact 232-marker ODB
includes routed shapes, pins, transformed cell obstructions and special power
wires. It records 1,431 regular shapes and four special shapes over
(838,150)–(853,165) microns. The map supports a specific three-net correction:

- net13997: move the `_41676_/A2` Via1_YY and nearby Via2_YX accesses from x844.800
  to x845.160 microns. Shorten the existing Metal3 branch to the new via, replace
  three 5 nm Metal2 jog fragments with one column, and move/reshape its minimum-area
  Metal2 patch to (845060,156450)–(845260,157170) DBU, area 0.144 µm².
- net1337: move `_41676_/B2` access from (844.320,156.870) to
  (844.285,156.880) microns as Via1_YX, adjusting its two retained Metal2 segments.
- `_22723_`: replace the crossing's three fragments with a Metal2 detour through
  (844.740,155.610), (844.740,157.300), and (844.320,157.300) microns, retaining
  its original external junctions at y155.610 and y157.710 microns.

Measured rectangle clearance is at least 210 nm on Metal2, 180 nm on Metal1, and
220 nm for cuts. Full native DRC, rather than this minimum-rule screen, determines
the physical test result. All proposal paths and geometry deltas were guarded
against exact decoded input paths before any candidate ODB mutation.

The new net1337 Metal1 landing extends 15 nm below its existing pin rectangle;
net13997's landing extends 145 nm to the right of its pin, retaining a 65×290 nm
overlap. Neither landing is wholly contained in the original pin. No cell geometry
or placement changes, and no Metal1 wire is added; the via landing shapes supply
the local pin extensions. Both extensions pass native DRC and target continuity.
They still require complete LVS and final GDS-level checks before qualification.

## Fresh checks and preserved geometry

The entire old/new route box of all three changed nets, with a 1 micron margin,
is (828775,33295)–(928025,218915) DBU. Fresh native DRC falls **92 → 90** with the
two target short markers removed and none added. Fresh full-die native checking
independently confirms **232 → 230**, with the identical removals and no additions.
No current marker names `_22723_`. Unlike the preceding spacing checkpoint's
short-marker multiplicity change, geometry at this crossing actually changes.

Only `_22723_`, net1337 and net13997 wire encodings/shapes change. All unrelated
wires, instances, masters, locations, orientations and terminal connections match.
Each changed net retains all terminals and vias in one geometric component:
`_22723_` two terminals/four vias, net1337 six terminals/45 vias, and net13997 three
terminals/six vias. Fresh native antenna checking reports zero violating nets/pins.
These target checks are not complete LVS or extracted timing.

Relative to the original fresh 270-marker ODB, the cumulative native marker delta
is 40 removed and none added. This is not a count of independent repaired defects;
the preceding checkpoint's two removed short markers were explicitly not a
physical short correction. The current breakdown is Metal2 shorts 134, Metal3
shorts ten, Metal4 shorts 40, Metal2 spacing 41, Metal3 spacing four and Metal4
spacing one. No minimum-area or NS Metal marker appears.

Candidate: `.local-cmos5l/drc-22723-coupled-20261026/candidate.odb`.
SHA256: `244ed8799db1ac9824e58335de5d8c010aa2ad108213ec0594aa3a32efc5b140`.
Mapping/proposal: `.local-cmos5l/drc-22723-coupled-map-20261026/`.
Native reports, scripts, invariant/continuity/antenna proofs, input ODBs, technology,
configuration, detached execution metadata and hashes are retained with the candidate.

```sh
rtk proxy python3 .local-cmos5l/drc-22723-coupled-20261026/audit-checkpoint.py
```

Image: `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
OpenROAD reverified: `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`.
PDK source record: `IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`.
Native checks load the hash-bound ODB's embedded technology without a PDK reload.

Phase 7 remains incomplete at 230 native markers. Replacement requires DRC closure,
fresh extracted FF/TT/SS timing/electrical checks, antenna, Magic/KLayout, complete
LVS/connectivity, final GDS, Tiny Tapeout precheck and exact-artifact audit. Fixed
6×4/20 ns, RTL and constraints remain unchanged. Original package verification
passed 277 hashes in this session; its fanout applicability/acceptance remains
unresolved independently of these experiments. No promotion, full hardening,
extraction restart, push, submission or external message occurred.

## Read-only next diagnosis: _15096_

After retaining the 230-marker checkpoint, mapped (894,170)–(906,181) microns
from that exact ODB: 994 regular shapes and three special-wire shapes. The current
_15096_ group contains one short and five spacing markers against net1445, plus
two short markers against _15097_ near its B-pin access. Counts are marker rows,
not independent defects. Evidence is `.local-cmos5l/drc-15096-map-20261026/`.

A direct Metal3 bridge across net1445 at y175.140 microns overlaps net3873's
existing long Metal3 route. An immediate Metal4 lift encounters net785,
eco_fanout_20261020_524_net and net589 columns. A read-only bounded fixed-neighbor
search between the retained Metal2 junction at (900.000,174.090) and existing
Metal4 route at (900.960,178.500) microns finds no path in its 141×144 sampled grid.
The model includes special wires, 200 nm width, 210 nm minimum metal clearance and
220 nm cut clearance; finite sampling and conservative corner clearance mean this
is not proof that no route exists. No further ODB was produced or edited. A next
repair needs measured coupled geometry, or another current cluster should be
selected. The retained physical checkpoint remains 230 native markers.
