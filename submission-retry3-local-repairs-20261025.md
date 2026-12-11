# Retry3 local repair continuation — 2026-10-25

**Two further bounded corrections reduce fresh full-die native findings from
257 → 249 → 242, with zero added markers at either accepted checkpoint. The
cumulative change from the preserved 270-marker baseline removes 28 exact markers
and adds none. This remains an experimental ODB, not a qualified replacement GDS.**

The input checkpoint is the independently checked 257-marker candidate from
[the source-pin repair](submission-retry3-pin-access-20261025.md), SHA256
`b3e3a01f7f233d66496a047122973d425a5c8b163b7fa06469684ea2ba606cc6`.
The original extracted final ODB, 270-marker baseline, fallback package and all
previous rejected experiments remain preserved. No RTL or constraints change.

## Expanded coupled-crossing diagnosis

Mapped all nearby routed metal, terminal shapes, transformed cell obstructions
and special power wires in (855,156)–(879,171) microns around `_03296_`/net1337.
The map contains 1,667 routed/pin/obstruction shapes and 90 special-wire shapes.
net16359 occupies Metal3 from (858.720,163.380) to (875.520,163.380) microns.
A direct Metal4 lift also encounters net1225's vertical route and a VPWR strap.
The VPWR Metal4 rectangle is (861.830,3.560)–(863.930,707.080) microns: a 2.1 micron
wide power obstacle omitted from the earlier signal-only map.

A read-only conservative route model includes those special shapes, 200 nm wire
width, 210 nm square-corner metal spacing, 220 nm cut spacing, and the explicit
via landing/cut rectangles.
It searches a finite grid inside the mapped area using Metal2–Metal4 only:

- Replacing `_03296_`'s local route finds no path in the bounded model.
- Temporarily removing only net16359's main Metal3 segment opens a hypothetical
  path for `_03296_`, but no replacement path for net16359 is found with that new
  route present. The incomplete two-net plan is rejected before physical mutation.
- Replacing net1337's local chain between (861.120,157.710) and
  (864.960,164.690) microns also finds no path in the bounded model.

These model results are not native DRC, proof that no physical repair exists, or
permission to alter power, placement or constraints. Grid sampling and conservative
corner clearance can exclude viable paths. No ODB was edited for these plans.
Evidence: `.local-cmos5l/drc-coupled-corridor-20261025/`.

## Neighboring targets

A second map, (839,152)–(854,179) microns, records 2,462 routed/pin/obstruction
shapes plus special wires. Word[1]'s crossing at (842.85,172.20) microns is remote
from its source Q pin, so the earlier word[2] source-pin correction does not apply.
An event_match/net1159 Metal4 bridge examined at y167.580 microns would hit
`_18408_` on Metal3. Neither proposal produced an ODB mutation.
Evidence: `.local-cmos5l/drc-cluster-west-map-20261025/`.

## Net795 straightening — bounded native pass

Straightened four 5 nm jogs on net795: removed four short horizontal fragments and
moved two vertical fragments from x898.075 to x898.080 microns. All other paths,
vias, unrelated wires, instances, placement and terminal connections are preserved.
An exact rectangle-union comparison measures 4,050 nm² removed and only 250 nm²
added: a 5×50 nm strip at (898175,171670)–(898180,171720) DBU.

Native DRC over the complete old/new net795 route box, including a 1 micron margin,
(838375,19010)–(943385,181745) DBU, falls **83 → 75**. Fresh full-die native DRC
confirms **257 → 249**, removing the same eight markers and adding none: five
same-net spacing markers, two spacing markers to net729 and one of two short
markers to net729. A net729 short remains; marker counts are not independent
defect counts. All nine terminals and 42 vias remain in one geometric component.
Fresh native antenna checking reports zero violating nets/pins.

Evidence: `.local-cmos5l/drc-net795-straighten-20261025/`.
Candidate SHA256: `5e0a35b1214dcd25ba7399a590fb186127a6640116339904c31c6acedafd463c`.

## Coupled pin-access correction — bounded native pass after area repair

The neighboring mapped cluster contains two shorts and five Metal2 spacing markers
between `_20456_` and `_20457_`, respectively B2 and Y of `_47348_`. A direct
rectangular detour would hit `_20410_`; a new Y access at (850.080,197.820) microns
would initially coincide with `_20434_`'s B1 access. Both simple proposals were
rejected by measured occupancy before producing an ODB.

The coupled correction first moves B1's Metal2/Metal3 access from
(850.080,197.820) to (849.600,197.400) microns. Its new Via2_XX orientation provides
215 nm Metal2 clearance to B2; Via2_YX would provide only 175 nm and is unsuitable.
B1's source via/pin and other branches remain intact. Y then uses the vacated
access location, with a relocated Via1_YY wholly inside its existing continuous
Metal1 pin, two Via2_YX connections, and a 960 nm Metal3 bridge to its shortened
Metal2 trunk at (851.040,197.820) microns. No new Metal1 wire is added.

The first physical test, preserved in
`.local-cmos5l/drc-coupled-pin-access-20261025/`, removes all seven target markers
but adds one Metal2 minimum-area marker. It is explicitly rejected: 25 → 19 with
one added marker is not an acceptable repair. The isolated via island is 0.0609
µm², below the pinned technology LEF's 0.144 µm² requirement.

An independent variant starts again from the unchanged 249-marker input. It adds
one exact Metal2 rectangle, (849975,197320)–(850185,198030) DBU, making the landing
0.1491 µm². Nearest measured different-net metal gaps are 230, 240 and 270 nm.
Native checking covers the complete old/new routes of both changed nets:
(848455,155515)–(869425,200225) DBU. Findings fall **25 → 18**, with seven removed
and none added. Fresh full-die checking independently confirms **249 → 242**,
with the identical seven removals and no additions.

Only `_20434_` and `_20457_` change relative to the 249-marker input. All other
wire encodings/shapes, instances, masters, placement, orientations and terminal
connections match. B1 retains its three terminals in one geometric component;
Y retains its two terminals in one component. Fresh native antenna checking
reports zero violating nets/pins. These target continuity checks do not replace
complete LVS or extracted timing.

Evidence: `.local-cmos5l/drc-coupled-pin-access-area-20261025/`, including guarded
ECO scripts, ODBs, technology rules, configuration, executed checks and logs,
invariants, exact marker deltas, provenance and verified hashes.
Candidate SHA256: `435a50ab4f0f257d0b3143c4b08a34a19d8810435c0b861e3be060e0c2a4659b`.

The retained checkpoint can be audited without rerouting:
`rtk proxy python3 .local-cmos5l/drc-coupled-pin-access-area-20261025/audit-checkpoint.py`.
This checks payload integrity and the saved native predicates; it does not run
extraction, LVS, GDS signoff or Tiny Tapeout precheck.

## Current boundary and next diagnosis

The 242 current markers comprise 188 shorts and 54 spacing findings: Metal2
shorts 138, Metal3 shorts 10, Metal4 shorts 40, Metal2 spacing 49, Metal3 spacing
four and Metal4 spacing one. There is no fresh NS Metal or minimum-area marker.
`NEXT-FRESH-CLUSTER.json` selects the current `_22723_` interactions with net1337
and net13806 for further geometry diagnosis; it is not a validated correction.

Image: `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
OpenROAD: `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`.
PDK source record: `IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`.
Technology and cell geometry are embedded in each hash-bound ODB; the exact LEF
and its minimum-area/cut-spacing rule record are retained with the final variant.

This candidate still fails Phase 7. Before replacement, it needs DRC closure,
fresh extracted FF/TT/SS timing/electrical, antenna, Magic/KLayout, complete
LVS/connectivity, final GDS, Tiny Tapeout precheck and exact-artifact audit.
Old extracted timing cannot qualify these changed routes.

The fixed 6×4 footprint and 20 ns clock remain in force. No full hardening or
extraction flow was restarted. Original max-fanout applicability/acceptance remains
unresolved; these diagnostic repairs do not establish that original repair is
mandatory or that the preserved original GDS malfunctions.
The fallback verifier still passes all 277 payload hashes, fixed 6×4/20 ns and its
recorded exact-GDS precheck. No replacement GDS or package promotion occurred.
