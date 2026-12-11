# Current native spacing corrections — 2026-10-26

**The accepted experimental native chain advances 213 → 211 → 208 → 207.** Every accepted step
removes exact full-die native markers and adds none. Relative to the original270,
the latest ODB removes 63 exact markers with zero additions.
Marker counts are not independent defect counts. This is not extracted signoff,
a replacement GDS or submission readiness; Phase 7 remains incomplete.

## Current checkpoint

- ODB: `.local-cmos5l/drc-coupled-upper-notch-20261026/candidate.odb`
- SHA256: `d282185d6b2b2fe124d2adc5dafef979ccc7a0fafe6fe946bd25ddc7823f2091`
- Repair list: `.local-cmos5l/drc-coupled-upper-notch-20261026/candidate-whole-die.drc`
- Report SHA256: `86c2728d5024009591559f24fa023f8416f10c9f6448c31cc4c3405edaed295b`
- Shorts: 134 Metal2, 10 Metal3, 40 Metal4 — 184 total.
- Spacing: 20 Metal2, 2 Metal3, 1 Metal4 — 23 total.

The original213 input remains unchanged at
`.local-cmos5l/drc-remaining-notches-area-20261026/candidate.odb`, SHA256
`8e0d331a0f7136817f58eaeee677a9fc4d2a91f302f45db2a7bf468cdb761022`.
Its hashes, previous evidence audits and the original package verifier passed
before edits. Initial live host/Docker checks found no hardening process or
container. No retry3 or full hardening flow was restarted.

## Measured bounded corrections

| Experiment directory under `.local-cmos5l/` | Full-die native markers | Removed | Added | Disposition |
| --- | ---: | ---: | ---: | --- |
| drc-current-spacing-20261026 | 213 → 211 | 2 | 0 | BOUNDED_NATIVE_PASS_NOT_SIGNOFF |
| drc-coupled-access-spacing-20261026 | 211 → 208 | 3 | 0 | BOUNDED_NATIVE_PASS_NOT_SIGNOFF |
| drc-coupled-upper-spacing-20261026 | 208 → 208 | 1 | 1 | REJECTED_NEW_NATIVE_MARKERS |
| drc-coupled-upper-notch-20261026 | 208 → 207 | 1 | 0 | BOUNDED_NATIVE_PASS_NOT_SIGNOFF |

The first correction shifts net2588's Metal2 horizontal jog from y125.160 to
y125.180 microns, retaining both external junctions. Its gap to net3439 grows
from 200 to 220 nm. The same experiment moves net1014's Via2_YX from
(519.010,259.200) onto the existing source access at (518.880,259.140) microns,
removing four short redundant Metal2/Metal3 jog fragments. All RECT patches,
the original Via1 and long Metal3 row remain. The affected Metal2 island's union
area is 193,900 nm² against the pinned 144,000 nm² minimum; no new island is created.
Native checking removes the exact net2588/net3439 Metal2 spacing marker and
the _23407_/net1014 Metal3 spacing marker.

The next correction includes the actual blocking access: _15065_ loses seven
Metal2 jog fragments and receives a straight row between its source Via1 and
retained Via2. The source Via1 moves 30 nm right, to (751.230,190.260) microns,
and changes YY to YX. _15066_'s Via1 at (752.160,189.840) changes YY to YX as
well; its shorter Metal2 landing clears the lower side of the new channel.
The _15065_ source's Metal1 landing overlaps its original B pin but extends
15 nm beyond its right edge; it also retains the preexisting lower overhang.
Measured clearance to the nearest foreign Metal1 is 205 nm. No cell/pin geometry
changes and no Metal1 wire is added. The new _15065_ Metal2 component area is
446,900 nm². Native checking removes its three spacing markers against
eco_fanout_20261020_503_net. This corrects a physical spacing cluster without
altering that ECO net's connectivity or resolving fanout applicability.

The final test moves net1357's Metal2 row from y191.035 to y191.090 microns
and straightens the final access to its unchanged Via2/Via3 stack. Its measured
gap to eco_fanout_20261020_503_net becomes 210 nm. To clear the upper side,
_18389_'s blocking Via2 moves 25 nm right, to (750.215,191.520) microns, and
changes YX to XX. Its Metal3 row extends by 25 nm and its Metal2 stub shortens.
The new basic clearance screen has a minimum 210 nm. Existing patches remain;
the affected Metal2 areas before notch filling are 2,266,900 nm² and 488,900 nm².
The first native test is rejected at 208 → 208: it removes the target spacing
marker but adds a new same-net Metal2 spacing marker beside net1357's Via2.
Its candidate ODB and all failed-gate evidence remain preserved.

An independent variant starts from accepted208, never from the rejected ODB.
It adds a guarded RECT that fills exactly the uncovered 5 by 185 nm notch at
(750615,191190)–(750620,191375) DBU. Metal union increases by 925 nm² and no metal
is removed relative to the first variant. This is a measured physical fill,
not a redundant covered RECT or a marker-waiver workaround. The filled net1357
Metal2 area is 2,267,825 nm². The table above supplies the final native disposition.

Each accepted correction preserves every unrelated wire encoding/shape and all
instances, masters, placement, orientation and terminal connections. All original
RECT paths remain. Every target retains its original terminals and via count in
one geometric component. Fresh native antenna checks find zero violating nets
and pins. Target continuity and native DRC do not replace complete design LVS,
GDS-level checking or extraction.

## Mapping, rejected plans and reproducibility

Primary evidence: `.local-cmos5l/drc-current-access-map-20261026/`.
The read-only exact213 map includes 21,792 regular route/pin/transformed
obstruction shapes and special power geometry. dbFill enumeration reports no
metal-fill objects. Exact wire paths are retained for 187 initial target nets;
clknet_0_clk has unsupported path opcodes and is excluded from all corrections.
An additional read-only decode captures _18389_. Initial mapper failures on the
clock opcode and stripped escaped net names, their scripts and logs are retained.
The completed scan is reused for the corrected exact-name decode.

Retained before-mutation rejections include net1014's offset Via2 alignment
(blocked by net14015), a net1357/ECO503 two-row move (blocked by _18389_ and
_15062_), and the unaccompanied _15065_ straight row (blocked by ECO503 and
_15066_). Merely rotating _18389_'s Via2 without shifting it hits net15752;
the computed 25 nm shift supplies the accepted clearance screen. These are
specific occupied proposals, not impossibility proofs. Geometry-screen rejections
write no ODB; the separately rejected native candidate is retained explicitly.

The original213 map is reused only with explicit lineage: the first step's
complete changed geometry lies left of the later access region. For the final
test, cached route occupancy is reconstructed from the exact accepted wire paths
of both ancestors, retaining unchanged pins, obstructions and special wires.
All target paths are guarded again against the exact immediate source ODB before
any edit. No historical marker location or retained flow report is a repair input.

A further current short diagnosis targets net129/net14211 near
(265.920,295.200) microns. A specific same-row Metal3 bridge conflicts with
net1131 and eco_fanout_20261020_589_net and is rejected before mutation.
`NEXT-SHORT-BRIDGE-SCREEN.json` retains the exact proposed geometry and blockers.
This produces no physical correction and does not prove a coupled plan impossible.

All executions use detached network-disabled containers pinned to
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
OpenROAD is reverified as `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`.
PDK source remains `IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`;
native checks use technology embedded in the hash-bound ODB. Full-die native
checks use `{0 0 1289280 710640}` DBU with 12 threads and Metal2–Metal4 signal/clock
layers. Baseline/candidate ODBs, exact paths, added-union clearance, component
area proofs, invariants, continuity, antenna, native reports, logs, execution
metadata and payload manifests are preserved.

Read-only audit:

```sh
rtk proxy python3 .local-cmos5l/drc-current-access-map-20261026/audit-session.py
```

All 191 preexisting dirty files are preserved, with chronological appends only
to flow.md and decisions.md. Fixed 6×4/20 ns, RTL, constraints, the old-v2 packaging
PLAN, original GDS and recovery archive remain unchanged. No cleanup, commit,
push, submission, external message, full hardening or extraction occurs.

The original package remains the fallback and passes all 277 verifier hashes,
fixed 6×4/20 ns and its exact GDS's recorded precheck. Its 428 max-fanout findings
per corner retain unresolved applicability/acceptance; they do not establish
malfunction or mandatory repair. This native chain does not qualify the modified
ODBs with earlier retry3 timing results.

A replacement still requires DRC closure, fresh extracted FF/TT/SS setup/hold
and electrical checks, native antenna, complete Magic/KLayout DRC and LVS,
final GDS, Tiny Tapeout precheck and exact-artifact audit. Continue from the exact
current repair list above, with a complete coupled plan for a remaining cluster
or another measured clear corridor. No new full flow is justified yet.
