# Current source-pin correction — 2026-10-26

**The accepted experimental native checkpoint advances 207 → 206:** one exact
Metal2 short marker removed, zero markers added. The removed marker describes
the 15 nm overlap of net2412's Via1 landing with `_15095_` near
(914.915,179.2675) microns. The corrected local clearance is 210 nm.
This is an experimental ODB, not extracted signoff, a final GDS or submission
readiness. Phase 7 remains incomplete.

## Current checkpoint

- ODB: `.local-cmos5l/drc-source-pin2412-20261026/candidate.odb`
- SHA256: `8ecc47185242e39df54daad65f04dce5b6b42f27634442a26ad2e6bc30101c42`
- Exact native repair list: `.local-cmos5l/drc-source-pin2412-20261026/candidate-whole-die.drc`
- Report SHA256: `215a538986434e1b7ebf5539ed1476c2d9bc3efc21e3ce0dbd76d07e7e3e07d6`
- Remaining shorts: Metal2 133, Metal3 10, Metal4 40 — 183 total.
- Remaining spacing: Metal2 20, Metal3 2, Metal4 1 — 23 total.

The accepted chain is now 270 → 257 → 249 → 242 → 232 → 230 → 217 → 213 →
211 → 208 → 207 → 206. Its cumulative exact native delta is 64 removed and
zero added. Marker counts are not independent defect counts; earlier reports
retain the distinctions between measured geometry correction and marker
multiplicity changes at unchanged crossings.

## Physical correction and checks

Source is the preserved accepted207 ODB in
`.local-cmos5l/drc-coupled-upper-notch-20261026/`, SHA256
`d282185d6b2b2fe124d2adc5dafef979ccc7a0fafe6fe946bd25ddc7823f2091`.
Its exact report hash and previous evidence audit passed before mutation. Live
host/Docker checks initially found no active hardening process or container.
No retry3 or full hardening flow was restarted.

Only net2412's wire changes. Its source Via1 moves from (914915,179405) to
(914915,179585) DBU, 180 nm upward, and changes YY to XX. The connected Metal2
stub shortens to start at the new access. Every other via, original RECT,
external junction, instance, master, placement, orientation and terminal
connection remains unchanged. `_15095_` itself is unchanged.

The new Metal1 landing is (914770,179480)–(915060,179690) DBU. It overlaps
the unchanged `_33018_/B` pin by 250 × 30 nm, or 7,500 nm². The landing extends
180 nm above the pin; it is not wholly contained in the pin. No Metal1 wire or
cell geometry is added. Added-union rectangle screening measures at least
205 nm to foreign Metal1, 210 nm to foreign Metal2 and 805 nm to foreign Via1
cuts. The source-pin Metal1 component grows from 118,950 to 163,950 nm² against
the pinned 90,000 nm² minimum. Its Metal2 component remains 1,229,850 nm² against
144,000 nm². These are measured basic geometry/area checks, not complete GDS
design-rule qualification of the landing overhang.

Fresh full-die native checking covers (0,0)–(1289280,710640) DBU and removes only
the `_15095_`/net2412 Metal2 short at (914815,179260)–(915015,179275) DBU.
No new spacing, short, minimum-area or other native marker appears. Net2412
retains all nine original terminals and all 47 vias in one geometric component.
Fresh native antenna checking reports zero violating nets and pins. Complete
design LVS, extraction, Magic/KLayout and GDS checks remain outstanding.

## Next crossing diagnosis: no additional mutation

Read-only exact206 proposals investigate `_18437_`/net4999's Metal3 crossing
near (916.710,186.900) microns. Simply promoting net4999's vertical segment
between y186.480 and y187.740 microns to Metal4 is rejected: it intersects the
VGND stripe spanning x915.930–918.030 microns.

A separate coupled proposal takes that bridge to x918.340 microns, calculated
from the stripe edge and 210 nm clearance. It also moves `_18437_`'s blocking
Metal4 column 30 nm right to x918.750, preserving its external endpoints with
corresponding Metal3/Metal4 stub changes and a Via3 shift. This complete proposed
two-net delta is rejected before mutation:

- The extended lower Metal3 access overlaps net631's row and Via2 landing.
- The new Metal4 column has only 180 nm to net1315's existing column/landing.
- The moved `_18437_` Via3 Metal3 edge has only 205 nm to `_22335_`.

The proposal includes regular wires, terminal metal, transformed master
obstructions, via cuts/landings and special power geometry. No ODB is written
for either rejected plan. These specific occupied corridors are not an
impossibility proof; any continuation must include the actual blockers or
demonstrate another clear access corridor. Do not repeat these two proposals.

## Evidence, preservation and remaining gates

Primary map/evidence: `.local-cmos5l/drc-pin-landing-map207-20261026/`.
It preserves the 192 preexisting dirty files, exact207 occupancy reconstructed
from accepted deltas, exact206 lineage, source-pin overlap/clearance and union-area
proofs, both rejected bridge screens, initial/final live state, execution metadata,
logs, audit and hash manifests. Candidate evidence is in
`.local-cmos5l/drc-source-pin2412-20261026/`. Previous evidence remains preserved.
The original chronology is retained with appends only to flow.md and decisions.md.

All bounded executions are detached and network-disabled, pinned to
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`.
OpenROAD is verified live as `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`.
PDK source remains `IHP-Open-PDK 2bbec755dc67ca3db0261c3d6163e15735d66710`;
native checks read embedded technology from the hash-bound ODB. Signal and clock
routing layers remain Metal2–Metal4; OpenROAD uses 12 threads.

Read-only audit:

```sh
rtk proxy python3 .local-cmos5l/drc-pin-landing-map207-20261026/audit-session.py
```

The original custom-GDS fallback remains unchanged. Its verifier passes all 277
payload hashes, fixed 6×4/20 ns and its exact GDS's recorded precheck. Original
428 max-fanout findings per corner retain unresolved applicability/acceptance;
they do not establish malfunction or make repair mandatory. No RTL, constraints,
packaging plan, submission artifact or external state is changed or promoted.
No cleanup, commit, push, submission, extraction or full flow occurs.

Continue from the exact206 report above. A replacement still requires DRC closure,
fresh extracted FF/TT/SS setup/hold and electrical checks, antenna, complete
Magic/KLayout DRC and LVS, final GDS, Tiny Tapeout precheck and exact-artifact audit.
Earlier extracted retry3 timing does not qualify this modified ODB. No new full
flow is justified by this bounded native improvement alone.
