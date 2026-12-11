# Retry3 bounded source-pin repair — 2026-10-25

**A single-net physical correction passes bounded native checks: full-die DRC
falls from 270 to 257, with 13 exact markers removed and none added. This is an
experimental ODB checkpoint, not a replacement GDS or submission-ready result.**

## Measured correction

The fresh seven-marker crossing near (896.640,172.200) microns is between net800
and `host_interface.program_loader.context_read\[0\].read_slice\[1\].reader.words\[2\]`.
The two earlier net800 Metal3 bridges remain rejected. Mapping 535 nearby routed,
pin and cell-obstruction shapes instead identified continuous Metal1 geometry in
the word net's source pin `_59025_/Q`.

On an isolated copy of the exact post-fill ODB, the new script retains the lower
Via1 at (896.640,170.940) microns, removes six Metal2 path fragments between that
access and the upper branch, shortens the upper fragment, and adds Via1_XY at
(896.645,173.145) microns. The two accesses connect through the existing Q pin.
No new Metal1 route is needed. The new Metal1 landing lies wholly inside Q, and
the new Metal2 landing lies wholly inside the existing word-net wire rectangle.

The new via's closest measured different-net Metal1, Via1 and Metal2 rectangle
gaps are 295, 765 and 260 nm. The nearby horizontal net1445 Metal2 edge is 260 nm
away, and its vertical edge is 275 nm away, against the 210 nm Metal2 rule.
These are recorded geometric measurements; native checking supplies the rule test.

## Verification

| Check | Result |
|---|---|
| Entire old/new word-net route box, including 1 micron margin | 29 → 16; 13 removed, zero added |
| Fresh full die, (0,0)–(1289280,710640) DBU | 270 → 257; same 13 removed, zero added |
| Removed markers | Seven shorts to net800; five shorts and one spacing marker to net1445 |
| All other wire encodings/shapes | Unchanged |
| Instances, masters, placement, orientation and terminal connections | Unchanged |
| Target wire/via/pin geometry | One connected component before and after; all four terminals included |
| Fresh native antenna check | Zero violating nets; zero violating pins |

The target continuity check includes `_59025_/Q`, `hold14852/A`, `_45241_/A1`
and `_41710_/A2`. It unions same-layer rectangles and the three layer shapes of
each via, and guards ordinary endpoint extensions on this net. It does not claim
full-design LVS or replace extracted/signoff validation.

Remaining native findings comprise 191 shorts and 66 spacing markers: Metal2
shorts 141, Metal3 shorts 10, Metal4 shorts 40, Metal2 spacing 61, Metal3 spacing
four, Metal4 spacing one. No fresh NS Metal marker is present.

## Reproducibility and preserved evidence

Directory: `.local-cmos5l/drc-pin-access-20261025/`. It retains baseline/candidate
ODBs, exact guarded ECO script, input plan and clearances, resolved configuration,
native Tcl/logs/reports, local and full-die multiset deltas, continuity and antenna
evidence, container execution records, result and verified hash manifest.
The checker reads technology and cell geometry embedded in the preserved ODB.

- Baseline ODB: `3a2826ef2def9680805fa4dd4953846289650ccde07a8a34a673829e9e6bbea7`
- Candidate ODB: `b3e3a01f7f233d66496a047122973d425a5c8b163b7fa06469684ea2ba606cc6`
- Image: `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`
- OpenROAD, checked live: `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`
- PDK source record: `IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`
- Fixed footprint/clock: 6×4 / 20 ns. No RTL or constraints changed.

Read-only mapping evidence is in `.local-cmos5l/drc-occupancy-20261025/`.
Initial Python obstruction adapters failed without an ODB edit; their scripts and
logs are retained. The working mapper uses instance origins for transformed
obstructions and checks each transformed master boundary against its placed bbox.

## Further work and acceptance boundary

Two additional read-only maps rejected obvious bridges before mutation:

- `_03296_` versus net1337, near (861.84,163.38) microns: the same-track Metal3
  corridor is occupied by net16359. The other mapped Metal3 rows between 162.960
  and 164.220 microns are occupied by net2280, an ECO fanout net and net16439.
  Evidence: `.local-cmos5l/drc-next-cluster-20261025/`.
- Word[869] versus net14563, near (506.40,287.28) microns: a same-track Metal3
  bridge conflicts with net1146. Evidence:
  `.local-cmos5l/drc-word869-map-20261025/`.

Neither diagnosis produced another physical mutation. Further repairs need a
measured clear corridor or specific coupled correction. The original 270-marker
fresh baseline and all rejected candidates remain preserved; the new 257-marker
report is bound only to the candidate hash above. No full routing, extraction or
hardening flow was restarted. Phase 7 remains unmet for this candidate.

A replacement still needs complete native/physical DRC closure, fresh extracted
FF/TT/SS setup/hold/slew/capacitance/fanout reports, antenna, Magic/KLayout, complete
LVS/connectivity, final GDS, Tiny Tapeout precheck and exact-artifact audit.
The earlier extracted timing belongs to the unmodified baseline and cannot be
reused as timing evidence for this patch.

The original custom-GDS package remains the fallback. Its verifier passes all
277 payload hashes, fixed 6×4/20 ns, exact GDS and recorded passing precheck.
Original max-fanout applicability/acceptance remains unresolved; this work neither
establishes malfunction nor makes repair mandatory. No package, workflow, old-v2
packaging plan or external state was promoted or changed.
