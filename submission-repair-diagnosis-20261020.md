# Submission repair diagnosis — 2026-10-20

The source-driven rebuild reached global routing. Its remaining signal fanout
findings arise from antenna-diode insertion after ordinary design repair. The
supported configuration mechanism for inserting another official repair step
is established, but the tested sequences do not yet close antenna and fanout
together. No full rebuild or detailed routing was launched during this diagnosis.

## What the saved checkpoints prove

The parent trial is
`.local-cmos5l/submission-source-repair-run-20261020/project/runs/wokwi`.
Pinned OpenDB reads of stages 32, 35, 37, 39, 41, 42, 43 and 44 show:

- No signal net has more than eight ITerm sinks through stage 42.
- Stage 43 antenna repair adds exactly 77 diode pins across the 24 subsequently
  reported signal nets. It removes none of their original sinks.
- All 77 new sinks use `sg13cmos5l_antennanp`; those nets now have 9–13 loads.
- Stage 44 timing repair leaves these connections unchanged.

The diode Liberty pin has input direction and no explicit `fanout_load`; its
library default is 1 and default maximum fanout is 8. The exact
[OpenSTA implementation](https://github.com/The-OpenROAD-Project/OpenSTA/blob/857316ff001b2a8dbbdc5996944d08a6d38c87ab/search/CheckFanoutLimits.cc#L198)
uses that default load. These are applicable findings, not a report-packaging
problem; no Liberty or SDC values were changed.

All 392 reported clock drivers are already present at stage 35 CTS. Each is
`sg13cmos5l_buf_8`, with 11–18 sinks and no diode sinks. Their connectivity is
unchanged through stage 44. Ordinary signal repair excludes clocks, so adding
more signal-repair stages cannot resolve this separate obligation.

Hash-bound evidence is in the parent trial's `SIGNAL-FANOUT-LINEAGE.json`,
`CLOCK-FANOUT-LINEAGE.json` and `GRT-SCREEN.json`. Structural counts were checked
against actual STA report counts; structural tracing alone is not timing proof.

## Two bounded official-step diagnostics

Both diagnostics use the exact pinned image as user 1000:1000, retain their
parent ODB hashes, use separate output directories, and have a 600-second bound.
They execute existing official steps without changing the tool scripts, RTL,
20 ns clock, die, routing layers or production routing reservations.

| Checkpoint | Signal fanout per corner | Clock fanout per corner | Antenna nets / pins | Diode instances |
|---|---:|---:|---:|---:|
| Parent after antenna insertion | 24 | 392 | 1 / 1 | 299 |
| Extra design repair, then timing repair | 0 | 392 | 103 / 114 | 299 |
| One further antenna-repair pass | 16 | 392 | 0 / 0 | 437 |

The first diagnostic finds 24 fanout and two margin-based slew problems and
inserts 29 buffers in 26 nets. The next antenna repair adds 138 diodes. The
`antenna_diodes_count` value 138 describes that pass; the total instance metric
is 437. All table antenna results are intermediate global-route checks.

Every diagnostic corner has zero setup/hold violations and TNS, and zero
slew/capacitance violations. Estimated worst slacks in ns are:

| Diagnostic | Fast setup / hold | Slow setup / hold | Typical setup / hold |
|---|---|---|---|
| Extra design repair | 11.1515 / 0.0827259 | 4.03444 / 0.618733 | 9.7983 / 0.279783 |
| Antenna recheck | 11.152 / 0.0877725 | 4.01587 / 0.619372 | 9.79451 / 0.280019 |

Evidence directories:

- `.local-cmos5l/submission-post-antenna-repair-screen-20261020/`
- `.local-cmos5l/submission-antenna-recheck-screen-20261020/`

Each contains `STATUS.json`, `screen.log`, official per-step results,
`SCREEN-RESULT.json`, and hash-bound `FANOUT-CLASSIFICATION.json`. Exit 0 means
the diagnostic commands completed, not that the design passed all gates.

## Supported source integration, validated but not adopted

The pinned Tiny Tapeout `create_merged_config()` preserves the user's `meta`
object; `harden()` passes that merged config to the ordinary LibreLane CLI.
The pinned CLI supports `meta.substituting_steps`, including insertion of
existing steps. The same mechanism is documented in
[LibreLane's custom-flow guide](https://librelane.readthedocs.io/en/latest/usage/writing_custom_flows.html#by-substituting-steps).
It requires no custom GDS input, tool fork, plugin or remote workflow edit.

This concrete proposal adds one official step, preserving all 80 original steps
in order:

```json
{
  "RUN_POST_GRT_DESIGN_REPAIR": true,
  "meta": {
    "flow": "Classic",
    "substituting_steps": {
      "+OpenROAD.RepairAntennas": "OpenROAD.RepairDesignPostGRT"
    }
  }
}
```

It is **not a closing candidate**: the bounded diagnostic above demonstrates its
antenna regression. The extra antenna pass is also insufficient by itself.
No claim of portal acceptance or exact archived-ECO reproduction follows from
the existence of this hook.

Prepare the review bundle without any physical steps:

```sh
rtk proxy python3 scripts/prepare-submission-rebuild.py --post-antenna-repair .local-cmos5l/NEW-REVIEW-DIRECTORY
```

The completed bundle is
`.local-cmos5l/submission-post-antenna-review-20261020/`. It contains the exact
overlay, regenerated Tiny Tapeout user/merged config, resolved pinned config,
validated 81-step order, source hashes, and a workflow proposal. The real workflow
and production config are untouched. Source copying now excludes ignored
historical netlists under `src/runs`; the bundle has the 14 declared RTL files.

## Next bounded work and acceptance boundary

Before another full physical run, a candidate must demonstrate simultaneous
signal-fanout and antenna closure, and address the distinct CTS findings.
Repeating alternating repairs without a fixed bound and checking both resulting
reports would not establish that.

For the clock investigation, the measured 11–18-load CTS leaves provide a
specific hypothesis: test supported `CTS_SINK_CLUSTERING_SIZE: 8` on a separate
pre-CTS checkpoint diagnostic. The pinned
[CTS documentation](https://github.com/The-OpenROAD-Project/OpenROAD/blob/dcf36133a369abc8f3c5e5738cd4d82e4903c0e0/src/cts/README.md)
defines it as the register-cluster size limit; it does not promise every internal
clock net satisfies maximum fanout. Such a test must measure every clock branch,
placement legality, area and all-corner timing. The subsequent bounded screens
below test this hypothesis; production configuration remains unchanged.

A future viable configuration must then be rebuilt from RTL in a new directory,
with fresh routing/extraction, all-corner timing/electrical checks, antenna,
DRC/LVS, grid/bbox, isolated precheck and gate-level testing. Official packaging
and exact source/tool lineage remain mandatory. Dirty snapshots must not be
stamped as clean commit-exact submission results.

The preserved residual-sizing result still passes the unchanged physical
auditor with its hash-bound grid supplement. Its separate fanout and
submission-lineage obligations remain open. Phase 7 is not declared complete.

## Subsequent bounded screens — 17:02 onward

The cluster-eight screen demonstrates why both leaf and internal branches must
be checked. The leaf problem is repaired, but four internal branches still drive
16 clock loads each. Adding supported `CTS_DISTANCE_BETWEEN_BUFFERS: 100` is a
second hypothesis to break up those branches. The measured H-tree segment unit
is 18 µm, with upper segment lengths 16, 10 and 8 units; 100 µm requires more
frequent buffering than the previous characterization-driven spacing. This
tests topology, without modifying clock constraints or the Liberty limit.

Both new screens start from the same saved pre-CTS source-trial checkpoint and
reverify parent functional hashes. They use official CTS, placement legalization,
post-CTS timing repair and independent corner STA reports. Fresh pinned OpenDB
classification matches every fanout row, including empty reports with metric 0.

| CTS candidate | Clock findings per corner | Cell area after post-CTS timing, µm² |
|---|---:|---:|
| Original source-trial CTS | 392 | 740872 |
| Cluster size 8 | 4 | 749369 |
| Cluster size 8, buffer spacing 100 µm | 0 | 752397 |

The last candidate has utilization 0.833758, legal placement and estimated
setup/hold worst slacks fast 11.1749/0.0981269 ns, slow 4.61867/0.59181 ns,
typical 10.1721/0.27646 ns. Setup/hold violations/TNS, slew, cap and fanout counts
are zero in all three diagnostic reports. Cell area increases 11525 µm²
(about 1.56%) over the original post-CTS checkpoint. This is a pre-routing
screen; it does not prove routing fit or final extracted timing.

Completed evidence directories:

- `.local-cmos5l/submission-cts8-screen-20261020/`
- `.local-cmos5l/submission-cts8-distance100-screen-20261020/`

Separately, the bounded paired-repair diagnostic starting from 16 signal
findings records **16 → 10 → 11** per corner. Antenna and estimated timing/
electrical checks pass after both rounds, but the second round fails the
required progress rule. It stops there; the third permitted round is not run.
This does not establish convergence. Its complete evidence and stopping result
are in `.local-cmos5l/submission-coupled-repair-screen-20261020/PROGRESS.json`.

`scripts/prepare-submission-rebuild.py` now accepts the screened CTS options.
The configuration-only bundle
`.local-cmos5l/submission-cts8-distance100-review-20261020/` regenerates pinned
Tiny Tapeout config and preserves the normal 80-step flow. Its production
overlay has post-GRT design repair plus the two CTS options; it has not been
adopted or rebuilt from RTL with those CTS settings.

The next bounded continuation is
`.local-cmos5l/submission-cts8-grt-screen-20261020/`: use the completed CTS
candidate's own checkpoint and the reviewed config through the **official CLI**
from GlobalRouting to STAMidPNR-3, then fresh post-timing antenna and three
corner reports. It cannot enter DetailedRouting. This must establish whether
the clock improvement survives routing/antenna stages and measure the actual
remaining signal findings before selecting another full rebuild.

## Official declarative ECO steps: additional integration capability

Verified inside the exact pinned image that `Odb.InsertECOBuffers` and
`Odb.InsertECODiodes` are registered. Their configuration records respectively
accept `target`, `buffer`, optional `placement`, and `target`, optional
`placement`. Pinned `librelane/steps/odb.py` SHA256 is
`36b937ec5df7faa2b3fa97026005af5a43a548788b3304aaa5e625771df7bf54`.
The official [ECO guide](https://librelane.readthedocs.io/en/latest/usage/using_ecos.html)
documents injecting them with the same config metadata mechanism, followed by
routing for altered nets.

These built-in steps provide a supported configuration mechanism for targeted
buffer/diode edits, without changing RTL or requiring a plugin. Their exact
limits matter: a buffer is inserted at one driver or one sink; the steps do not
declare arbitrary partial-load grouping, cell resizing, or replay the archived
91-buffer/eight-resize ECO. No target list has been applied in this investigation.
This capability does not establish a prebuilt-GDS submission route or portal
acceptance of an arbitrary artifact.

## Completed CTS-to-GRT continuation — 17:15 IST

The bounded official CLI continuation completed at 17:15:37 IST, exit 0.
Fresh pinned OpenDB classification matches all three STA reports: **zero clock
findings and 21 signal findings per corner**, with fanouts 9–15 against limit 8.
The CTS improvement survives this routing checkpoint. Fresh antenna checking
reports **102 net / 108 pin violations**. Command completion is not gate closure.

| Corner | Estimated setup worst slack, ns | Estimated hold worst slack, ns |
|---|---:|---:|
| Fast | 11.1324 | 0.0908803 |
| Slow | 4.01823 | 0.619508 |
| Typical | 9.79454 | 0.276734 |

All three corners have zero setup/hold violations, zero TNS, zero slew and zero
cap findings. Cell area is 753856 µm² and utilization 0.835374. No detailed routing,
extraction, final fit, signoff or source rebuild is established by this screen.

Read-only checkpoint tracing in `GRT-LINEAGE.json` identifies zero signal or
clock nets with more than eight ITerm sinks after global routing and design
repair. Antenna repair introduces the 21 signal findings; their sink lists
remain identical through subsequent timing repair. For example, `fanout982/X`
grows from six sinks to fifteen through nine diode inputs. `_51146_/Y` grows
from eight to eleven through three diode inputs. All 21 target nets are
structurally compliant before the diode additions.

An important report boundary is now explicit: the antenna-repair step's own
check reports zero nets/pins. The following timing step invokes a fresh
`global_route` even though its setup/hold repair commands report no violations.
Its state retains the previous zero antenna metric. An independent check of
that timing stage's ODB instead reports 102/108. Therefore the inherited zero
must not be used as evidence of post-timing antenna closure.

Evidence is under `.local-cmos5l/submission-cts8-grt-screen-20261020/`:
`SCREEN-RESULT.json`, `FANOUT-CLASSIFICATION.json`, `GRT-LINEAGE.json`, the
official per-stage logs, and `fresh-post-timing-antenna-check/`. Input/output
ODB hashes are retained and checked by the read-only scripts. The completed
run must not be restarted.

The next candidate needs a finite, pin-specific repair proposal based on these
actual diode/sink groups and the post-reroute antenna report. A buffer at a
driver alone leaves all downstream loads together; target selection must split
loads deliberately using the verified official ECO semantics. Its diagnostic
must check both antenna and all-corner fanout on the same final routed checkpoint,
as well as timing/electrical/placement, before any new DRT or fresh RTL rebuild.
The already-stalled alternating repair loop is not extended. No production
configuration is adopted and no new physical job is launched by this review.

## Accepted custom GDS route and subsequent local ECO screens

The author's new Jane Street correspondence accepts local GDS plus matching
LEF/Verilog, ECO scripts, versions/reports and Tiny Tapeout precheck. A clean
hosted RTL reproduction is therefore no longer a submission-route prerequisite.
The earlier technical diagnosis above remains evidence about those checkpoints.
The original residual-sizing result is preserved in `submission/`, with its
428 applicable fanout findings explicitly unresolved. It is not submission-ready.

All subsequent physical experiments use new directories, the original pinned
tool/PDK, unchanged RTL, 6x4 die and 20 ns timing constraints. Original functional
cells stay placed; new cells occupy only removed filler/decap space. Connectivity
modulo noninverting cells and untouched detailed wires are verified explicitly.

The first balanced fanout split adds 955 BUF_2 cells. Placement and three-corner
estimated timing/electrical checks pass, but incremental GRT reports 1,717
overflowing edges. Cloning clock buffers at the existing clock-tree depth reduces
the new-buffer count to 616; BUF_2 upper branches introduce excessive clock skew.
Using BUF_8 for upper branches leaves four small fast hold violations. Four
measured D-pin delay cells clear those estimates, but incremental GRT still
reports 1,355 overflowing edges while routing 1,118 changed nets. Neither failed
incremental trial enters detailed routing.

A bounded fresh-route diagnostic on that same placed 616-buffer/four-delay ECO
removes only non-special SIGNAL/CLOCK raw wires in a separate checkpoint. GRT
routes all 51,548 nets with zero overflow and unchanged routing reservations
(`GRT_ALLOW_CONGESTION: false`). Available routing resources increase from
154,298 around fixed wires to 594,379. This identifies retained detailed wiring
as the incremental congestion constraint. It does not prove detailed routing.

The first fresh-route wrapper reaches all checks but ends on an incorrect
hash assertion comparing the deliberately stripped ODB with its wired parent.
The separate recheck reuses the completed GRT state, proves source non-wire
invariants and GRT invariants, and repeats the fresh three-corner/antenna checks.
Both original and retry logs are retained. Its measured result is:

| Corner | Estimated setup slack, ns | Estimated hold slack, ns | Hold findings | Fanout / slew / cap |
|---|---:|---:|---:|---:|
| Fast | 11.1934 | -0.013831 | 2 | 0 / 0 / 0 |
| Slow | 3.89207 | 0.392920 | 0 | 0 / 0 / 0 |
| Typical | 9.68364 | 0.128519 | 0 | 0 / 0 / 0 |

Fresh antenna checking reports 77 nets / 81 pins. The two hold endpoints are
`input_frontend.loaded_bank/_065_/D` and
`input_frontend.loaded_cell1_bank/_065_/D`, driven by the same loaded-stage flop.
The next measured ECO inserts one delay cell at each D pin, removing five
physical-only cells. It has no RTL or placement changes to existing logic.
The next bounded screen runs official GRT, antenna repair, independent STA and
fresh antenna checking, without a post-antenna timing-repair reroute. No new
package is promoted on these estimates.

Evidence directories under `.local-cmos5l/`:

- `custom-gds-fanout-timing-v2-20261020`, `custom-gds-fanout-grt-20261020`
- `custom-gds-fanout-clone-timing-20261020`
- `custom-gds-fanout-clone-balanced-timing-20261020`
- `custom-gds-fanout-clone-hold-timing-20261020`, `custom-gds-fanout-clone-hold-grt-20261020`
- `custom-gds-fanout-clone-hold-fresh-grt-20261020`
- `custom-gds-fanout-fresh-grt-recheck-20261020`
- `custom-gds-routed-hold-screen-20261020`, `custom-gds-routed-hold-antenna-screen-20261020`

Routing/extraction, all-corner final checks, antenna, DRC/LVS, precheck and gate
simulation must pass for any replacement implementation. The original package,
source evidence and passing physical result remain intact.


## Package checks and bounded follow-up outcomes

The exact copied package GDS passed fresh Tiny Tapeout precheck on 2026-10-20 at 21:17:03 IST. Its reports and the six passing final gate tests are hash-bound in the committed package. Local commits are 5cc11e2 (functional Icarus model) and ee3a34f (custom package/workflow). Neither commit claims fanout closure; strict readiness intentionally fails on the preserved GDS. No push or portal submission occurred.

The two measured hold delays plus antenna repair produce zero estimated timing/antenna findings but 16 signal fanout findings. A targeted logic-load repair plus reroute/antenna reduces that to 14. A read-only invariants check rejects the initial assumption that antenna legalization preserved placement: masters and logical connectivity are unchanged, but 4,480 cells move, including 922 non-fill cells (maximum non-fill displacement 173.04 um). Final placement is legal. The first wrapper failure and separate recheck remain retained.

The pinned OpenROAD antenna contract explicitly requires filler instances absent. Corrected experiments remove only physical fillers/decaps and retain normal post-DRT FillInsertion. The next measured result is seven fanout findings, five fast hold findings, and zero antenna nets. A 21-buffer/five-delay headroom repair clears timing but worsens fanout to ten after another fresh reroute/antenna pass; that sequence stops at the failed progress gate. No detailed routing is launched.

A subsequent 22-buffer plan retains up to two source-net diodes and groups remaining loads in spatial branches of at most four. Restarted incremental routing changes 32 nets but fails with 3,796 overflow. The control experiment restores the unmodified parent and ends incremental routing without any ECO: it reports 3,661 overflow despite command exit zero. Thus inherited status/metrics and exit zero cannot prove routing closure of that restored checkpoint. The restarted incremental approach is not promoted.

The next bounded diagnostic keeps fresh global routing, antenna insertion and deliberate fanout edits in one OpenROAD process. It has at most three repair rounds, requires decreasing fanout counts, preserves all functional masters/connectivity modulo noninverting buffers, retains the original routing/timing limits, and performs independent final placement, three-corner STA and antenna checks. Any failed gate stops it before detailed routing. Its first Python wrapper fails before routing because Tcl-loaded environment keys are not reflected in Python os.environ; v2 reads those keys from Tcl directly. All original layouts remain intact.

Additional evidence directories under .local-cmos5l: custom-gds-targeted-antenna-screen-20261020, custom-gds-targeted-antenna-recheck-20261020, custom-gds-no-fill-antenna-screen-20261020, custom-gds-headroom-antenna-screen-20261020, custom-gds-incremental-antenna-screen-20261020, custom-gds-incremental-noop-20261020, custom-gds-coupled-route-screen-20261020 and custom-gds-coupled-route-v2-screen-20261020. These are diagnostic artifacts, not submission results.
