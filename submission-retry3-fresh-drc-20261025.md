# Retry3 fresh DRC reconciliation — 2026-10-25

**The final ODB has 270 findings in fresh full-die native DRC, versus 1,563 in the
flow report. Retry3 remains unready.** Its automated failure/metrics are preserved;
no checker was disabled, metric overwritten, gate relaxed, or artifact promoted.

## What changed in the diagnosis

An attempted 215 nm local jog correction guarded against exact final geometry
before editing. The historical jog was absent, so it stopped without producing a
candidate ODB. Decoding the actual final wire showed that the old `_04533_` versus
`net2519` crossing had already moved away. A fresh process confirmed zero native
DRC in that box. The original stubborn first cluster also independently checks at
zero on the final ODB. Its old nine markers are not a valid current repair target.

Full-die checks over DBU (0,0)–(1289280,710640), using the same pinned image, give:

| Artifact | Flow report | Fresh full-die native DRC |
|---|---:|---:|
| Initial pass 0 | 843 | 841 |
| Final routing ODB | 1,563 | 270 |
| Post-fill ODB used for extraction | inherited 1,563 | 270 |

The two final fresh marker multisets are identical. Fresh counts comprise:
153 Metal2 shorts, 10 Metal3 shorts, 40 Metal4 shorts, 62 Metal2 spacing,
four Metal3 spacing, and one Metal4 spacing. There is no fresh NS Metal marker.
These remain actual failures; this is not DRC closure or a waiver.

Of the final flow's exact 1,563 markers, 262 occur in the fresh report; 1,301 do not.
Eight fresh markers do not occur exactly in the flow report. Different bounding
boxes can describe related defects, so unmatched-marker counts are not counts of
independent physical failures or proof of a particular internal software bug.
The two empty historical boxes and their decoded wire geometry directly demonstrate
obsolete report entries. The fresh full-die check is the current diagnostic basis.

Comparing fresh checks across the passes gives 45 exact persistent markers,
796 removed and 225 added, for a net reduction **841 → 270**. This supersedes the
earlier interpretation that increasing retained flow counts demonstrated worsening
overall physical routing. The independently observed new short on intermediate
pass 1 was real at that checkpoint; it does not remain on the final artifact.
Antenna passes made overall DRC progress while creating some new interactions.

## Artifact and tool binding

Evidence: `.local-cmos5l/drc-fresh-final-check-20261025/`, including executed Tcl,
logs, all fresh reports, comparisons, source notes, ODBs and hash manifest.

- Initial pass ODB SHA256: `f97089890cd8f48555b92c744d0517fddf578c7ae91a660cbd4f45d85057f0f0`
- Final router ODB SHA256: `23530a5f57f6195ff07404709f033f76a85926912bbd175c8197d0ef3264713e`
- Exact extracted final ODB SHA256: `3a2826ef2def9680805fa4dd4953846289650ccde07a8a34a673829e9e6bbea7`
- Image: `ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a`
- OpenROAD commit: `dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`

The pinned source uses the router's top-block markers for iteration reporting and
a separately computed marker list for `checkDRC`. This supports the independent
comparison; the exact internal retention mechanism has not been proven.
[Routing report source](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/drt/src/dr/FlexDR.cpp),
[fresh checker source](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/drt/src/TritonRoute.cpp).

## Next physical work

Use fresh final-ODB findings, never a historical report alone, to select a local
repair. The largest fresh source-pair group contains seven Metal2 short markers
near (896.64,172.20) microns: read-slice[1] words[2] versus net800. Geometry and
nearby pin shapes are recorded in `FRESH-CLUSTER-GEOMETRY.json`. An isolated bridge
experiment is testing only net800's 1.44 micron crossing segment, lifting it from
Metal2 to Metal3 with two Via2_YX connections. A local result cannot qualify a GDS;
it must preserve unrelated shapes, instances and connections and introduce no new
native findings before it is useful as a repair pattern.

Fresh FF/TT/SS extraction still shows two FF hold violations (-7.974/-6.610 ps),
43 SS slew findings, capacitance violations at all corners and four fanout findings
per corner. The two hold paths connect input_frontend.loaded_cell0_bank registers
_068_→_076_ and _066_→_074_. The exact blocks are preserved in FAST-HOLD-PATHS.rpt.
No timing/electrical repair has yet been applied to the final candidate.

No new full routing/hardening job is justified by this reconciliation alone.
Independent native DRC does not replace Magic/KLayout, LVS, final GDS, antenna,
all-corner extracted checks, Tiny Tapeout precheck or exact-artifact audit.
The original submission package remains unchanged, with its fanout acceptance
question separate from retry3's measured failures. Fixed 6×4/20 ns and RTL remain
unchanged. Old v2 packaging remains inapplicable to retry3.


## Bounded fresh-crossing tests — both rejected

Both tests start from the exact extracted final ODB, SHA256
`3a2826ef2def9680805fa4dd4953846289650ccde07a8a34a673829e9e6bbea7`,
use detached execution and the pinned image, and change only net800. Whole-design
wire hashes and decoded shape differences prove unrelated wires/shapes unchanged;
instance/master/location/orientation/terminal-connection signatures are unchanged.
Resolved 6×4/20 ns constraints are preserved. External segment junctions remain
connected through the new via paths; neither test claims complete connectivity,
antenna, extraction or signoff validation.

1. **Same-track Metal3 bridge:** lift only the 1.44um horizontal segment at
   y=172.200um and add two Via2_YX. The native old/new full-net route-box comparison
   is **126 → 122**: 119 exact markers persist, all seven target short markers
   disappear, and three new markers appear. Metal3 is occupied by net795; the left
   via has 195nm Metal2 clearance to net1445, below the 210nm spacing rule.
   Rejected despite its lower total.
2. **Bridge one Metal3 track down:** move the bridge to y=171.780um, shorten the
   left Metal2 approach and add a right Metal2 stub to preserve external junctions.
   It also gives **126 → 122**, removing seven but introducing three: a Metal3
   short to _06937_, plus two spacing markers to net729 with a 175nm via landing
   gap. Rejected. The second test starts from the baseline, not the first mutation.

Native check boxes span the whole old/new net800 route plus a 1um margin,
(724.615,169.795)–(967.345,276.340)um. Evidence directories are
`.local-cmos5l/drc-fresh-bridge-20261025/` and
`.local-cmos5l/drc-fresh-bridge-offset-20261025/`. Each preserves baseline and
candidate ODBs, scripts/logs, shape/instance/connection invariants, native DRC,
marker delta, explicit rejection and a verified hash manifest.

The next justified diagnosis is the actual layer/landing occupancy around this
fresh cluster, including net795, _06937_, net1445 and net729. Neither adjacent
Metal3 bridge track nor its tested landing geometry provides a one-net repair.
Do not sweep more tracks, roll back an entire net, or launch another full routing
flow without a demonstrated clear corridor or a specific coupled route correction.
There is still no validated manual physical patch. No rejected candidate was
promoted; original package verification still passes all 277 payload hashes, with
original fanout acceptance unresolved.


## Later bounded native checkpoint

The later [source-pin repair](submission-retry3-pin-access-20261025.md) changes
only the crossing word net and passes fresh full-die native DRC comparison at
270 → 257, removing 13 markers and adding none. It also passes target-net
geometric continuity and fresh native antenna checks. This supersedes the
preceding lack of a validated *bounded native* correction, while both earlier
bridges remain rejected. It is not extracted/signoff closure or a replacement
GDS. The exact original final ODB and its 270-marker list remain unchanged;
the new 257-marker list belongs only to the separately hashed candidate.


The later [local continuation](submission-retry3-local-repairs-20261025.md) retains
two additional bounded corrections at 257 → 249 → 242 fresh full-die markers,
with no added markers at either accepted checkpoint. The original 270-marker ODB
and reports remain unchanged. The latest 242-marker report belongs only to its
new experimental candidate; extracted/full signoff and GDS qualification remain
unmet. The failed intermediate minimum-area variant is explicitly rejected.

The [2026-10-26 spacing continuation](submission-retry3-spacing-20261026.md) retains
an isolated 232-marker checkpoint from 242, with ten exact removals and no additions.
Eight spacing markers were physically addressed. Two removed short markers are
at an unchanged crossing that remains shorted; this is not a physical short repair.
The original 270-marker ODB/report remains immutable, and no replacement GDS exists.
