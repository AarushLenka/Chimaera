# Retry3: zero-fanout bounded checkpoint, 2026-10-27

The revised physical-only candidate has **zero max-fanout findings in fresh
FF/TT/SS checks**, with the exact **206-marker full-die native DRC multiset
unchanged**: zero additions and zero removals. Target continuity, native antenna,
placement and VPWR/VGND connectivity pass. This is a bounded checkpoint, not
signoff. Phase 7 remains incomplete.

The zero-fanout gate is the user's required working acceptance assumption. It is
not new Jane Street/Tiny Tapeout evidence; fanout alone does not prove malfunction.
The fixed 6×4 footprint and 20 ns clock, RTL and constraints remain unchanged.

## Exact accepted experiment and rejected first variant

Latest bounded ODB:
`.local-cmos5l/fanout-06779-west-identity-notch-20261027/candidate.odb`.

SHA256: `97c7edb4d1bb70ab83023517c7df7ab977396aec9e1908a408b15bbbbfbaaaf0`.

Fresh full-die report: `candidate-whole-die.drc` in that directory.

SHA256: `4d6cebfc07aae96c6749d274e07ba12613d1e86bd1d23c21b02f9116161d7dd4`.

The exact input is the preceding one-fanout checkpoint
`.local-cmos5l/fanout-net4979-upstream-20261027/candidate.odb`, SHA256
`18fdf391e7a94c8f7594d06c0a376c2e4e585bb5004dddb0911fb088da34c072`.
Its native report SHA256 is
`6a5e1756d1568362ba09305e60e330d9db402c673fc6f0653c6b52fe540b13e9`.
Input hashes and the preceding evidence audit passed before modification.

The first candidate, in `fanout-06779-west-identity-20261027/`, reaches zero
fanout but is **rejected**: native206→207, zero removals and one added same-net
Metal2 spacing marker at (531.255,652.835)–(531.460,653.000) µm on the new child.
Its ODB SHA256 is
`449ae3db20516aec250410b5ca6d4a0c89eeb3fcd7b2eb8508bf7526db564421`.
The reject result, ODB, reports, scripts, logs and exact delta remain preserved.
Zero fanout does not override the prohibition on any added native marker.

The revised experiment independently starts from the accepted one-fanout input.
It locally widens the existing child Metal2 column from 200 to 210 nm between
y652.690 and y653.100 µm, filling the 5 nm via-overhang notch. The explicit new
RECT is (531255,652690)–(531465,653100) DBU. Actual union area increases by
2,150 nm² relative to the rejected variant; this is not a redundant covered-RECT
workaround. All original RECT geometry remains. Independent clearance, area and
continuity screens pass before mutation, then native DRC confirms exact206.

## Two-inverter identity buffer within existing filler area

The last violating net `_06779_`, driven by `_31434_/Y`, had nine inputs and no
existing buffer branch. A whole-die legal filler-group inventory finds no adjacent
four-site BUF-1 gap. The mapped western branch has two usable three-site groups.
Two INV-1 cells replace four named fillers, with total cell area **10.8864 µm²**,
exactly equal to the removed filler area. No existing functional cell moves.

| Instance | Origin (µm) | Orientation | Replacement fillers |
| --- | --- | --- | --- |
| `eco_06779_west_inv1_20261027` | (540.960,661.500) | R0 | `FILLER_174_1121`, `FILLER_174_1123` |
| `eco_06779_west_inv2_20261027` | (536.160,653.940) | MX | `FILLER_171_1111`, `FILLER_171_1113` |

Pinned FF/TT/SS Liberty files prove both `sg13cmos5l_inv_1` outputs are `!(A)`.
Their composition restores the original Boolean value. Exact retained-terminal
maps match after collapsing the pair. This proves Boolean substitution only;
the added two-cell delay has not been extracted or timing-qualified.

`_48602_/A` and its existing branch diode `ANTENNA_823/A` move together onto
`eco_06779_west_buffered_20261027`. Parent input count changes9→8, the intermediate
inverted net has one input and the identity child has two. The other original
antenna diode stays on the parent. The original branch access/vias and all
external junctions remain, apart from the explicitly planned root/child split.

The root Metal3 segment at y661.920 µm splits into a parent starting x538.560
and child ending x538.080. The two complete new pin-access corridors use
Metal2–Metal4. The child joins its existing Metal2 column at x531.360, y652.690.
The intermediate route uses a Metal4 column at x536.640 from y652.255 to662.335.
A bounded Metal3 landing stub supplies measured island area171,900 nm² against
the pinned144,000 nm² minimum. Exact paths, pins, via cuts/landings, obstacles,
union deltas, filler replacements and component area proofs are retained in
`PROPOSAL.json` and the associated western map directory.

Only the original `_06779_` wire changes; two nets and two cells are added,
four filler instances removed, and two original signal terminals transferred.
All unrelated wire encodings/shapes, special wires, masters, origins, placements,
orientations, status, connections and block ports are unchanged. All ten original
target terminals remain among fourteen total signal terminals, in one component
per target net. Target via groups change57→68. These are geometric target proofs,
not complete design LVS.

## Mapping, checks and verification boundary

All affected geometry was mapped before mutation, including regular routes,
pin shapes, transformed obstructions, special wires, via cuts/landings and the
absence of dbFill objects. Earlier western pin/route plans were rejected before
mutation and retained. Complete corridors came from an obstacle-derived finite
visibility graph, followed by independent full-proposal guards. The first
intermediate search hit its250,000-node budget, not graph exhaustion; its
misleading initial no-path label is diagnosed separately. The retained second
search finds complete corridors within its4,000,000-node cap. These finite
screens are not native DRC or impossibility proofs.

Fresh fanout-only OpenSTA reads each exact baseline/candidate ODB, the pinned
three-corner Liberty files and byte-identical original SDC. It reproduces1→0 in
each corner. The unchanged SDC design max fanout remains10; the pinned library
limit8 remains effective. No SPEF is read. These checks do not qualify extracted
setup, hold, slew or capacitance.

The full-die native result retains183 shorts and23 spacing markers:
Metal2 has133 shorts/20 spacing; Metal3 has10/2; Metal4 has40/1. Marker counts
are not independent defects. The original270→206 chain still removes64 exact
markers and adds none. Native antenna reports zero net and pin violations.
`check_placement` exits0; read-only baseline/candidate power-grid checks pass
VPWR and VGND and bind their logs to each exact ODB hash.

The22 detached mapping/repair/check jobs use the pinned network-disabled image
`ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`,
OpenROAD `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`, and PDK source record
`2bbec755dc67ca3db0261c3d6163e15735d66710`. OpenROAD runs with12 threads.
No full hardening or extraction flow is restarted. Execution metadata and logs
are retained in `.local-cmos5l/fanout-06779-global-sites-20261027/`.

## Preservation and remaining gates

The195 preexisting dirty files remain; flow.md/decisions.md receive append-only
entries. Original fallback GDS,277-hash package, recovery archive and historical
evidence remain unchanged. Its verifier passes normally and `--require-ready`
still fails for its428 fanout findings per corner. The experimental zero-fanout
result does not qualify that original artifact. Historical chronology hashes
are checked through retained pre-append snapshots only for those two files;
live append-only prefixes are separately verified. Old manifests stay intact.

Audit command:
`rtk proxy python3 .local-cmos5l/fanout-06779-global-sites-20261027/audit-session.py`.

`RESULT.json`, `FINAL-STATUS.json` and `CURRENT-STATUS.json` record
`BOUNDED_ZERO_FANOUT_PASS_NOT_SIGNOFF`, promoted=false. The earlier container-owned
`STATUS.json` remains as the candidate-write record. No packaging, cleanup,
promotion, commit, push, submission, external message or AI attribution occurred.

Replacement still requires closure of all206 native markers, maintained zero
fanout, fresh extracted FF/TT/SS setup/hold/slew/capacitance, antenna, full
Magic/KLayout DRC and LVS, final GDS, Tiny Tapeout precheck, functional
qualification and an exact-artifact audit. Phase7 remains incomplete.

## Read-only continuation at the current crossing

The fresh zero-fanout ODB is mapped over (853,155)–(872,172) µm around the five
current Metal2 short markers for `_03296_`/net1337. The map contains1,631 regular
route/pin/obstruction shapes and112 special shapes, with no dbFill objects.
Evidence: `.local-cmos5l/drc-03296-visibility-map-20261027/`.

Two complete branch detours are screened independently: `_03296_` between its
original junctions at (861.120,163.380) and (862.560,163.380), and net1337 between
(861.120,162.540) and (864.960,164.690). The latter accounts for all nine crossing
fragments, not a direct bridge over the offending overlap. Neither repeats the
earlier rejected direct Metal3 lift. Both obstacle-derived visibility searches
exhaust their finite frontier, visiting83 and468 nodes respectively. Their grids
are1694×1505×3 and1682×1502×3. The model keeps foreign geometry fixed, uses
preferred-direction edges on Metal2–Metal4, explicit via geometry, basic210 nm
metal/220 nm cut clearance,5 nm coordinates and a bounded17×15 µm window.
These are limited route screens, not native DRC evidence or impossibility proofs.
No new repair ODB is made and no marker reduction is claimed. A further attempt
here needs a mapped coupled correction including blockers or another demonstrated
clear complete corridor. Four additional detached network-disabled jobs all exit0;
the session execution record therefore contains26 completed jobs in total.
