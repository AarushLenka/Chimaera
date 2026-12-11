# Retry3 completed result — 2026-10-25

**Update:** Fresh full-die native checks find 270 actual final-ODB markers versus
1,563 retained flow markers. See [the reconciliation](submission-retry3-fresh-drc-20261025.md).
The automated failure and extracted electrical failures below remain unresolved.

**Failed; no replacement GDS or promotion.** The continuation stopped at
`STOPPED_AT_FAILED_GATE` on 2026-10-25 at 14:20 IST. LibreLane exited 2 because
1,563 routing DRC findings remained. The host router process is absent, the old
container is absent, the extraction log records completion and the exit error,
and the launcher records `extraction.log exited 2`. This conclusion does not rely
on restricted process visibility alone. No duplicate or restarted hardening run
was launched.

## Fresh extracted results

These are diagnostic results for a physically invalid routed candidate; the
positive setup slack does not establish signoff while shorts/spacing remain.

| Corner | Setup WS / TNS (ns) | Setup count | Hold WS / TNS (ns) | Hold count | Slew | Cap | Fanout |
|---|---:|---:|---:|---:|---:|---:|---:|
| FF | 11.093397 / 0.000000 | 0 | -0.007974 / -0.014585 | 2 | 0 | 6 | 4 |
| TT | 7.786720 / 0.000000 | 0 | 0.145038 / 0.000000 | 0 | 0 | 5 | 4 |
| SS | 0.531092 / 0.000000 | 0 | 0.417685 / 0.000000 | 0 | 43 | 5 | 4 |

Final routing: **1,137 shorts, 425 metal spacing, one NS Metal finding**.
Fresh post-route antenna: zero nets/pins. Critical disconnected-pin metric: zero.
There is no candidate signoff run, final GDS, passing DRC/LVS, or Tiny Tapeout
precheck for retry3. No package promotion occurred. Routing failure alone blocks
this candidate, independent of the unresolved applicability of fanout limits.
The four remaining fanout drivers are `_31434_/Y`, `_59301_/Q`, `fanout4896/X`,
and `fanout4979/X`, each reported as 9 against a limit of 8 at all corners.

## Antenna-repair routing regression

The initial routing pass ended with 843 markers after about 49 hours.
Antenna checking found 23 violating nets/24 pins; repair inserted 26 diodes and
invoked `detailed_route` again. That pass ended with 1,289 markers after about
32.6 hours. One antenna violation remained; insertion of one more diode triggered
a third routing pass, which ended with 1,563 markers and zero antenna violations.

Across the first repair/reroute boundary, existing instances, masters, locations,
orientations and terminal connections were unchanged. Exactly 26 new diode
instances/terminals were added. Wire encodings changed on 3,605 existing nets,
including 3,582 outside the new diode nets. All 843 original exact DRC markers
persisted; 446 markers were added. Of the additions, 435 are more than 20 microns
from every newly inserted diode bounding box. These are marker/encoding counts,
not independent defect counts or proof that every changed wire is invalid.
The second repair comparison, against its iteration-57 checkpoint, adds one diode
and changes 855 wire encodings, 854 outside that new diode's net. Final iteration
64 was preserved separately; do not mistake iteration 57 for the final result.

A physical regression is independently confirmed near (873.12,129.50) microns.
On pass 0, `net2519` runs vertically at x=872.64 microns in this area. On pass 1,
it gains a Metal2 horizontal shape spanning x=872.540–874.180 and
y=129.500–129.700 microns. This overlaps the existing `_04533_` Via1_YY Metal2
enclosure (873.020,129.215)–(873.220,129.505) by 5 nm in y. Independent pinned
`drt::check_drc` over (871,127)–(876,132) reports zero findings on preserved pass 0
and this short on preserved pass 1. Both wires are ROUTED; neither net's terminals
changed. This establishes an actual new crossing, rather than inference from
ECO names or report counts. It does not establish the router's internal rejection
reason for every persistent crossing.

## Preserved evidence and next boundary

`.local-cmos5l/drc-antenna-pass-diagnosis-20261025/` contains pass-boundary ODBs,
reports, whole-net encoding and instance/connection comparisons, selected geometry,
executed read-only scripts, independent DRC, and a terminal-result snapshot with
final routed ODB, netlists, SDC, SPEF, all-corner checks, metrics and exit evidence.
`PRESERVED.json` files record exact sources and hashes.

Do not restart this completed run or reuse its automatic antenna/rerouting loop
as another blind experiment. Any next physical experiment must demonstrate a
bounded geometry repair and preserve unrelated wiring before spending another
full hardening run. No manual correction is yet validated for the original
stubborn crossing. The one-net restoration diagnostic is separate from this run
and cannot qualify a replacement for submission on its own.

The original submission package is intact: `verify-custom-gds.py` verifies all
277 payload hashes, fixed 6×4 footprint/20 ns clock, and exact GDS with its recorded
passing precheck. The original GDS SHA256 is
`ff87a5a21c3f39eaf80cefd0463491b97e6564252a05253065220aa94b8e998c`.
Its 428 fanout findings/corner remain an unresolved acceptance/readiness issue;
this failed repair does not prove those findings cause malfunction or make a
repair mandatory. The separate packaging PLAN still targets old v2, not retry3,
and was not retargeted. No RTL, constraints, original artifacts or external state
were changed.


## Bounded one-net restoration — rejected

The independently confirmed new short justified testing one specific physical
rollback, not a full reroute. In the separate detached experiment
`.local-cmos5l/drc-one-net-restore-20261025/`, the pinned image restored `net2519`'s
exact pass-0 wire encoding onto a copy of pass 1. Terminal and technology references
were checked. Whole-design raw-wire hashes confirm only `net2519` changed;
instances, masters, locations, orientations and terminal connections were unchanged.
The preserved source and baseline ODBs were not edited. Two initial Python wrapper
adapter attempts failed before an ODB edit; their scripts/logs are preserved too.

Independent native DRC was run on both baseline and candidate over the entire
bounding box of both old/new wires, expanded by 1 micron:
(801.895,3.890)–(992.825,143.945) microns. Findings increased **6 → 19**:
five exact markers persisted, the targeted `_04533_` short disappeared, and
14 new markers appeared across six source/layer/type groups. New interactions
include `net532`, `_04533_`, `net2006`, reaction-cell event-mask[7], and `net475`.
This rejects restoring the whole net in isolation: its earlier geometry conflicts
with other nets' changed routes. It does not prove every smaller local detour
impossible. No new manual correction is validated.

`INVARIANTS.json`, `DRC-DELTA.json`, `RESULT.json`, both ODB inputs, the isolated
candidate ODB, executed scripts/logs, two DRC reports and a verified evidence hash
manifest are retained. This candidate has no extracted signoff and was not promoted.
The smallest tested correction was therefore rejected on measured geometry. A
future repair must address a specific interacting route set and pass native checks
before another hardening/extraction attempt; no such experiment was launched here.
