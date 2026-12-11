# Retry3 routing geometry diagnosis — 2026-10-22

Retry3 remains a live, failing routing candidate. The preserved submission GDS
remains the fallback. These are separate issues: its 428 max-fanout findings per
corner block the local readiness checker, while retry3 has actual route shorts
and spacing violations. Jane Street accepted the custom-GDS route; neither that
reply nor these experiments establishes whether Tiny Tapeout/IHP requires zero
max-fanout findings. The findings alone do not establish functional malfunction.

## Live state and preservation

Host-visible inspection at about 10:22 IST found OpenROAD PID 5497 active after
34 hours 23 minutes, using about 7.8 cores. Docker container `4c76a69a5e3b`
contains that process and its LibreLane parent. The extraction log remains at
iteration 58, 90%, with 972 violations. No fresh extraction or final signoff is
available. Nothing in this session stopped, restarted or duplicated that flow.

`.local-cmos5l/drc-geometry-diagnosis-20261022/PRESERVED.json` records copied,
read-back SHA256-verified checkpoints 56/57, their DRC reports, routing config,
input state, command, Tcl environment, job status and old packaging plan. A log
snapshot and `LIVE-STATE.json` retain additional evidence. A preliminary attempt
to capture processes inside a Python sandbox again returned a restricted view;
it was replaced with an explicit host-visible capture before drawing conclusions.

Both DRC reports have SHA256
`c30aaedec48a301c9a99e6506efdc491129f5c24012ca6cc27d3603f7bb19cc2`.
Checkpoint 57 has SHA256
`da5a7357a216ab675ab111b8a912527bc52202119744624db8409894acc439d1`.

## Measured geometry

The 972 findings comprise 552 Metal2 shorts, 230 Metal2 spacing findings,
73 Metal3 shorts, 22 Metal3 spacing findings and 95 Metal4 shorts. They name
580 distinct nets and 470 distinct source-pair/layer combinations. A decoded
comparison of nearby wire/via geometry and pin rectangles is identical at all
972 reported locations between snapshots 56 and 57 (`GEOMETRY.json`). No
matching wire or pin shape occurs there in the GRT input. The decoded segments
are `ROUTED`; these findings are not simply inherited fixed signal wires.
The decoder is a diagnostic index; the independent tool DRC is the authority.

The first four markers describe one Metal2 crossing. `net1199` has a horizontal
jog from (551.520, 102.060) to (552.480, 102.060) µm. It intersects the staggered
vertical `net1421` route around x=552.000–552.055 µm. Their reported short boxes
include (551.955, 101.960)–(552.155, 102.160) µm. No cell pin is at the crossing.
Fresh `drt::check_drc` reproduces the crossing and neighboring failures from the
preserved ODB. Its `-box` coordinates are database units, **not micrometres**.
The first unscaled probe checked the wrong box and was superseded.

[Geometry overview](.local-cmos5l/drc-geometry-diagnosis-20261022/first-crossing.svg)
shows the original Metal2 crossing and the occupied Metal3 track.

## Two bounded physical tests, both rejected

Both tests start from the preserved snapshot 57, use the existing pinned
container, change only `net1199`'s raw wire, retain all cells, net connections,
guides and power routes, and run detached with a 180-second bound per command.
They do not invoke global or detailed rerouting. The 6×4 die, 20 ns constraints,
PDK and tools are unchanged. Each directory contains the executed scripts,
input/output hashes, logs, plan and local DRC output.

| Test | Physical edit | Fresh DRC in (548,98)–(556,106) µm |
|---|---|---|
| Baseline | None | 9 findings |
| `drc-bridge-diagnostic-20261022` | Lift the 0.96 µm jog to Metal3; two `Via2_YX` | 10 findings: original four shorts removed, four new Metal2 spacing findings and a new Metal3 short; five neighboring findings retained |
| `drc-bridge-xx-diagnostic-20261022` | Same jog with two `Via2_XX` | 8 findings: original four shorts removed, two new Metal2 spacing findings and the same new Metal3 short; five neighboring findings retained |

Both experiment directories are under `.local-cmos5l/`. A lower finding count
does not make the second edit acceptable: it introduces a new short.

The new short is to `net761`, whose Metal3 wire spans
(541.440,102.060)–(553.920,102.060) µm, directly occupying the proposed bridge.
The YX landing causes a 0.175 µm Metal2 gap where the layer spacing is 0.210 µm.
Changing via orientation shifts the obstruction rather than removing it: the XX
test still has a 0.180 µm Metal2 gap near the staggered `net1421` segment.
This is concrete evidence that an isolated layer lift lacks both landing and
upper-layer clearance at this crossing.

`LOCAL-OBSTACLES.json` contains 588 nearby route, via, pin and power shapes.
A conservative graph search using the installed via rectangles and local track
grid finds no path for the selected span with other nets fixed, including a
wider span and a variant allowing wrong-direction jogs. Removing either
`net1421` or `net761` alone from the obstacle model still finds no path for the
short span; removing both finds a geometric path. This is a bounded geometric
screen, not a proof of unroutability or a legal three-net solution. It omits
some routing rules and must never substitute for DRC/connectivity verification.

## Smallest justified next repair scope

Investigate a coordinated local route patch for `net1199`, `net1421` and
`net761` around this crossing, initially within the recorded 10×10 µm obstacle
window. Preserve boundary connections and every unselected wire and instance.
Measure actual via landings and the occupied Metal3 corridor together. Expand
the region or net set only when an identified obstruction requires it. Neither
tested single-jog edit is a correction suitable for promotion; the three-net
scope is a proposal, not a proven minimum or completed repair.

The next diagnostic should replay a captured local router worker or construct
and check an explicit patch, with finite work/time bounds in a separate
directory. Require removal of the four target markers with no new local or
global DRC markers, exact connectivity and unchanged unselected geometry before
expanding to other clusters. Do not repeat a full fresh route or change CTS/RTL,
die, clock, routing layers or rule limits on this evidence.

The physical explanation above is demonstrated for this cluster. It does not
establish a single cause for all 972 findings, or prove which internal router
decision caused the plateau. That latter question requires worker evidence.
The exact installed OpenROAD commit is
`dcf36133a369abc8f3c5e5738cd4d82e4903c0e0`. Its
[iteration strategy](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/drt/src/dr/FlexDR.cpp#L1567-L1574)
uses a 64-step maze limit and NEARDRC mode at iteration 58, explaining increased
search work. Its
[worker acceptance logic](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/drt/src/dr/FlexDR_end.cpp#L657-L677)
can reject worsened DRC/NEARDRC results. These source facts are consistent with
unchanged accepted geometry; they do not prove that a specific worker rejected
a particular trial here.

## Packaging and remaining gates

The old packaging `PLAN.json` still names
`custom-gds-coupled-signoff-job-v2-20261020`, not retry3. Host-visible process
inspection finds the retry3 continuation and its RTK wrapper, but no packaging
finisher. The old finisher's `WAITING_FOR_COMPLETE_PHYSICAL_SIGNOFF` status is
stale; retry3 does not automatically package. No plan was retargeted and no
package was promoted.

The original package again passes all 277 hashes and its recorded exact-GDS
precheck binding. `--require-ready` still fails specifically on fanout counts
and disposition. Original GDS SHA256 remains
`ff87a5a21c3f39eaf80cefd0463491b97e6564252a05253065220aa94b8e998c`;
the recovery archive again matches
`e40b6a6cb0cc1628587daeb5846057a1c7a6c21d4c08297b3e7bae2a0a82347d`.

Any changed candidate still needs fresh extracted FF/TT/SS setup/hold and
electrical reports, fresh antenna, route/Magic/KLayout DRC, LVS, GDS, exact-GDS
Tiny Tapeout precheck and exact-artifact audit before promotion. Matching
LEF/Verilog, executed ECO scripts and pinned tool/PDK evidence must accompany
that exact candidate. Phase 7 replacement closure and Phase 8 shuttle acceptance
remain incomplete. No push, portal submission or external message occurred.

## Continued diagnosis — corrected obstacles and occupied corridors

Iteration 58 has now completed with the same 972 findings. Its report is
byte-identical to 56/57; its ODB is **not** byte-identical. Both new artifacts
were copied and hash-verified into
`.local-cmos5l/drc-local-three-net-20261022/PRESERVED.json`. Checkpoint 58 SHA256 is
`27840e255a33769049420b033666e58709f9ad1b35fd45624c3fab78bf43ac72`.
The active job has entered iteration 59, last logged at 20%, still 972.
A fresh host-visible process/container capture in that directory confirms
OpenROAD PID 5497 and the same continuation; no duplicate flow was launched.
The step log on disk can lag buffered stdout: the job's `extraction.log` and
completed checkpoint/report files establish this progress. There is still no
fresh extracted timing or final signoff for retry3.

The earlier 588-shape index omitted 11 OpenDB `RECT` patch-wire shapes.
The corrected local index has 599 shapes. `RECT` offsets were decoded relative
to the current point using four raw wire operands, following the pinned
[OpenDB codec](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/odb/src/db/dbWireCodec.cpp).
The previous **independent tool DRC** and rejected bridge results remain valid;
the earlier geometric screens used the incomplete index and are superseded by
the corrected screens below. Segment-end bounding boxes are still conservative
approximations, not an exact replacement for the rule checker.

The corrected cross section at x=552.000 µm is particularly revealing. With
`net1199`, `net1421` and `net761` omitted, a 0.200 µm Metal3 wire with 0.210 µm
spacing can have its center only in y=102.050–102.070 µm within the original
window. This provides one crossing slot, occupied by `net761` in the original
routing. Metal4 has no free slot there. Full-net decoding shows `net1178`
continuously occupies Metal4 x=552.000 µm from y=76.020 to 115.080 µm.
The apparent end at 109.620 µm in the earlier local index is a segment junction;
the northward continuation lies outside that index's region.
`CROSS-SECTION.json`, `CORRIDOR-NET-PATHS.json` and `METAL4-CORRIDOR.json` retain
the coordinates. The [three-layer view](.local-cmos5l/drc-local-three-net-20261022/three-layer-obstacles.svg)
shows the corrected local obstacles. This cross section explains the contention
for the tested straight-Metal2 replacement of `net1199`; it is not a proof that
all possible route topologies are impossible.

All subsequent searches were read-only, detached, in isolated diagnostic
directories, with the pinned container/PDK and unchanged physical constraints.
No ODB, cell, RTL, source constraint or submission artifact was changed by them.

| Geometric screen | Trials | Complete jointly reconnected paths |
|---|---:|---:|
| Three nets, corrected obstacle-edge grid, merged collinear paths | 6 routing orders | 0 |
| Add and reconnect either `net628` or `net1368` | 48 orders total | 0 |
| Reconnect both neighbors, with `net1199` routed first | 24 orders | 0 |
| Add and reconnect the measured Metal4 blocker `net1178` | 24 orders | 0 |
| Keep the original boundary ports/outside wires; extend north to 111.720 µm | 6 orders | 0 |
| Same, extend beyond the full Metal4 endpoint to 117.600 µm | 6 orders | 0 |

An eight-neighbor removal probe found three-net paths when either `net628` or
`net1368` was ignored. Reconnecting that removed neighbor failed in the recorded
four-net searches. Merely deleting its geometry would therefore hide an open
net, not establish a correction. The northward extension likewise tested the
actual surrounding shapes rather than assuming the apparent segment end was
an escape. The larger-window cases retain selected nets' outside wire fragments
and all pins as obstacles to the other nets.

`SUMMARY.json` records exact result-file hashes and case counts. The search
scripts, coordinate traces, result paths and logs are retained beside it and in
`drc-local-metal4-corridor-20261022`, `drc-local-window-extension-20261022` and
`drc-local-window-native-end-20261022`. These are sequential shortest-path
screens on finite grids. The model uses conservative rectangular clearance,
approximate cut spacing and bounded search; it does not implement every PDK
rule or explore every coupled routing topology. Neither a partial path nor
failure to find a path is a DRC/connectivity certificate. **No physical-only
correction was proven, and no candidate was promoted.**

The next justified implementation work is a captured native local router worker
or an explicit jointly connected patch informed by these corridors. Do not
continue enlarging regions or adding nets merely because the last screen
failed, and do not repeat a full route on this evidence. First establish actual
boundary connections, full-net obstacle extents and native worker behavior;
then require unchanged unselected geometry, exact connectivity and no new local
or global DRC before any full signoff. This diagnosis covers one cluster and
does not establish a single cause for all 972 markers or a specific internal
worker rejection.

The original submission package was reverified: all 277 hashes pass and the
recorded precheck is bound to that exact GDS. `--require-ready` still fails on
428 max-fanout findings per corner and the unresolved fanout disposition.
The packaging plan still names the old v2 job; it was not retargeted. Original
fanout applicability/acceptance remains unresolved and separate from retry3's
routing failures. All fresh extracted/signoff gates above remain required for
any replacement; Phase 7 replacement closure and Phase 8 acceptance remain open.

## Next-step check — 2026-10-22T11:33:05.853840+05:30

Host-visible inspection confirms the same OpenROAD PID5497 after35h30m,
with CPU time still advancing. Iteration59 has now logged40% with971 findings.
That is an intermediate count, not a completed iteration report or signoff.

The pinned container exposes `detailed_route_run_worker` with required
`-dump_dir` and `-worker_dir` inputs. No worker-named dump artifacts were found
in the active retry3 job, extracted run or preserved geometry directory. The
saved ODB checkpoints therefore do not provide a ready-made worker replay;
capturing the native worker is a prerequisite to that experiment. Interface
inspection used a separate read-only OpenROAD invocation, without loading or
altering the live design. No new routing run was launched.

Continue preserving the original package and the live candidate. The next
technical task is to establish a bounded native-worker capture method before
attempting a replay. Separately, explicit TT/IHP disposition of the original
428 max-fanout rows/corner remains the submission-acceptance unknown; no
external message was sent and no requirement was waived.

## Iteration 59 — native repair confirmed independently

The same host OpenROAD PID 5497 remains live after 38h02m. Iteration 59
completed with 960 findings and iteration 60 has started (last observed at
40%, 960). The new ODB/report were copied and hash verified in
`.local-cmos5l/drc-iteration59-delta-20261022/PRESERVED.json`.
Checkpoint 59 SHA256:
`e572a919c8b8f019140d0eeaca2718a830bf7eaa77b3b24cb91c36a1e2cbf84a`.

The exact-marker multiset delta is 959 unchanged, 13 removed, one added.
All nine removed source/layer/type groups have no remaining matching group in
report 59. These are marker counts, not counts of independent physical defects.
The original first crossing retains nine markers; raw wires for net1199 and
net1421 are unchanged. net761 was not included in this marker-selected raw-wire
comparison and no unchanged-wire claim is made for it.

The instance/master/location/orientation signatures are identical. In the
repaired decoder/_01_ versus decoder/_07_ crossing, the native router changed
both nets. The latter now uses a Metal4 span at x=695.040 µm with centerline
from y=309.440 to315.420 µm; the former has a different Metal2 approach.
Independent pinned `drt::check_drc` over (693,311)–(697,316) µm confirms
four shorts in 58 and zero findings in 59. This is a real local repair;
it does not establish complete-net connectivity, timing, or global signoff,
or show that the same detour fits the original crossing's occupied Metal4.

The added report marker needs a narrower interpretation than the initial
report-delta commentary: it is not evidence of a newly introduced physical
crossing. Independent checking over (250,242)–(255,247) µm finds net154/net921
already shorted in 58. The wider marker remains in 59, which adds a narrower
overlapping marker. The box has two findings in 58 and three in 59, including
the retained net154/net14358 short. A rollback that merely removes the extra
marker would retain the actual short and is not a physical repair.

`DRC-DELTA.json`, `NATIVE-REPAIR-GEOMETRY.json`,
`REPRESENTATIVE-GEOMETRY-DELTA.json`, the executed Tcl scripts and four fresh
independent local DRC outputs preserve this evidence. No ODB was edited by
these diagnostic invocations and no new routing flow was launched.

Keep the current native run progressing; use the confirmed repaired crossing
as a reference for bounded physical diagnosis. The 960-finding candidate is
still unready. The original GDS/package, RTL, 6×4 footprint and 20 ns clock
remain unchanged. No package promotion or external message occurred; full fresh
extracted/signoff/precheck/artifact gates and original fanout acceptance remain
open.


## 2026-10-23 — Iteration 63 preserved; initial routing bound verified

Live host OpenROAD PID 5497 remains active after about 48 hours, with CPU time
increasing. Completed reports 59–63 contain 960, 937, 919, 902, and 870 markers.
Iteration 64 has reached 70% with a provisional 853; this is not a completed
report or signoff result. Report 63 contains 490 Metal2 shorts, 209 Metal2 spacing,
64 Metal3 shorts, 20 Metal3 spacing, and 87 Metal4 shorts.

Evidence is preserved under `.local-cmos5l/drc-iteration63-delta-20261022/`:
checkpoint 63, reports 59–63, the executed continuation, resolved configuration,
input provenance, old packaging plan, log snapshots, pinned container routing Tcl,
read-only check scripts and results, and a verified hash manifest.
Checkpoint 63 SHA256:
`9e77723de245e9408b1b36e1214994f6ae8960e1ac0fe72e00fd7ee2c5885b10`.

Between reports 59 and 63, 835 exact markers persist, 125 disappear, and 35 appear;
57 old source/layer/type groups have no corresponding marker in 63. These are
report-marker changes, not independent defect counts or proof of regression.
Independent pinned `drt::check_drc` on preserved checkpoint 63 confirms nine
findings in the original (548,98)–(556,106) micrometre cluster and zero in the
previously repaired (693,311)–(697,316) cluster. The first crossing therefore
still needs repair; the earlier native detour remains locally clean. Neither
local check establishes full-net connectivity, extracted timing or global DRC.

The actual resolved `DRT_OPT_ITERS=64` is passed by the pinned `drt.tcl` to
`detailed_route -droute_end_iter`. This bounds each routing invocation, not the
entire job: the existing script can invoke additional routing during up to three
post-route antenna-repair iterations. Do not describe iteration 64 as guaranteed
job completion. The executed continuation checks extracted timing/electrical and
physical metrics before its signoff stage. The separate packaging PLAN still
points to the old v2 physical job, not retry3; it must not be relied on to package
this candidate automatically.

Continue only the already running attempt; no new full reroute, manual patch,
constraint change or promotion was started. Assess its completed pass and any
antenna-repair transition before choosing another experiment. There is still no
validated manual correction for the stubborn crossing. Original GDS remains the
fallback, with unresolved fanout acceptance distinct from this candidate's actual
routing failures. Fresh extracted FF/TT/SS timing/electrical, antenna, complete
DRC/LVS, final GDS, Tiny Tapeout precheck and exact-artifact audit remain required.


## 2026-10-25 — Retry3 completed and failed; local restoration rejected

Retry3 is no longer running. The completed flow exited 2 and the continuation
records STOPPED_AT_FAILED_GATE. Initial routing ended with 843 markers; antenna
repair inserted 26 diodes and rerouted to 1,289 markers, then one more diode/reroute
ended with 1,563. Fresh antenna is zero, but extracted FF hold, SS slew and all-corner
capacitance fail, with four fanout findings per corner. No replacement GDS/signoff
or precheck exists. See [the completed result](submission-retry3-result-20261025.md)
for exact per-corner numbers, independently confirmed new crossing geometry, pinned
pass comparisons, and preserved terminal artifacts.

A detached, isolated one-net restoration removed the targeted short but increased
native findings across its full route box from 6 to 19; it was rejected. Only that
wire changed and instances/connections were preserved. There is no validated manual
patch to carry forward. Keep the original package as fallback; its 277 hashes still
verify, with original fanout acceptance unresolved. Do not restart this completed
run or retarget old v2 packaging. No RTL, constraints or submission artifacts changed.


## 2026-10-25 — Superseding fresh full-die diagnosis

The retained 1,563-marker flow report is not an accurate list of current final-ODB
violations. Fresh native full-die checks give 270, identically before/after fill;
initial pass 0 gives 841. The historical first cluster and net2519/_04533_ crossing
are clean in fresh final checks. A planned jog edit was stopped by its geometry
guard before any ODB mutation. Actual native DRC improved during antenna passes,
contrary to the earlier inference based on increasing retained counts.
See submission-retry3-fresh-drc-20261025.md for exact ODB hashes, fresh layer/type
counts, report reconciliation, remaining timing failures and the bounded next
repair target. No checker or metric was overridden and the candidate remains unready.
