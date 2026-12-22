# Closing the layout after antenna repair

[Sealed implementation](../submission/README.md) ·
[Build manifest](../submission/MANIFEST.json) ·
[Full history](../agent-docs/flow.md) · [Verification commands](verification.md)

## Why a wider floorplan helped

The old 6 × 4 package routed, but had **428** fanout findings per corner.
Tightening fanout made the congestion problem worse. A trial requesting
50% placement density still reached 83.68% utilization and stalled at
336 route violations after 128 or more iterations. The existing package
had 82.55% utilization. The [scope study](../agent-docs/physical/SCOPE.md)
records the distinction between requested density and available space.

The [organizer disposition](../submission/evidence/organizer-disposition.json)
confirmed the 8 × 4 maximum. It also records that fanout warnings alone
would not prevent acceptance with the other named checks clean. The
engineering target stayed at **eight loads** even though the signoff
constraint is ten. See the [classifier](../submission/evidence/fanout-classification.log)
and [competition requirements](https://www.tinytapeout.com/competitions/jane-street-tt-protocol-emulator/).
The [published shuttle run](#hosted-precheck) checked the same views
at `62c9b2f`.

| Installed checkpoint | Findings per corner at 8 | Evidence |
| --- | ---: | --- |
| 6 × 4 | 428 | [ee3a34f](https://github.com/AarushLenka/Chimaera/tree/ee3a34f/submission) |
| g4-eco4 | 42 | [34b4037](https://github.com/AarushLenka/Chimaera/tree/34b4037/submission) |
| g6-fanout-split2 | 17 | [f103901](https://github.com/AarushLenka/Chimaera/tree/f103901/submission) |
| g7b-fanout-antenna | 0 | [f2eed99](https://github.com/AarushLenka/Chimaera/tree/f2eed99/submission) |

## Placement was part of the fix

The [g4-eco3 result](../agent-docs/flow.md#attempt-2-finished-g4-eco3) had clean
route DRC, Magic, KLayout and LVS, yet slow setup was **−1.9525 ns**
with 26 violations. Two buffers ended up at a far corner of the die.
A split reduces the number of loads but can lengthen both branches.
The [next placement script](../agent-docs/physical/checks/eco-pre-route4.tcl)
searched legal sites near the connected cells. Fifteen new instances
landed without a new overlap. The extracted result recovered to
+0.446292 ns slow setup. Of the remaining 42 loaded drivers, all
were signals and five exceeded ten loads.

The [g6 split](../agent-docs/physical/checks/eco-pre-route6.tcl) added 27 buffers.
The [path comparison](../agent-docs/physical/provenance/g7b-recovery/path-comparison.log)
shows +0.375319 ns slow setup. The [load trace](../agent-docs/physical/checks/trace-g6-fanout.tcl)
and [next placement](../agent-docs/physical/checks/eco-pre-route7.tcl) targeted
the remaining 17 signal nets.

## The last offender moved

After the g7 pre-route split, global antenna repair added 19 diodes.
Three previously clean drivers acquired five extra pins between them.
The host powered off during detailed routing. The [exit record](../agent-docs/physical/provenance/g7-investigation/g7-exit.json)
shows code 137 and `OOMKilled=false`. The [shutdown investigation](../agent-docs/decisions.md#2026-12-18--retain-the-incomplete-g7-attempt-at-host-power-off)
records the adjacent journal event. There is no signoff result for g7.

The next run, **g7b**, moved the check to the point where it mattered.
The [routing hook](../agent-docs/physical/checks/run-antenna-eco.py) invokes the
[load repair](../agent-docs/physical/checks/eco-antenna-loads.tcl) before each full
detailed routing pass, including passes after antenna repair.

| Pass | Newly overloaded signals split | Diodes added after that pass |
| --- | ---: | ---: |
| 0 | 3 | 43 |
| 1 | 12 | 6 |
| 2 | 1 | 1 |
| 3 | 0 | 0 |

The [routing record](../agent-docs/flow.md#2026-12-19--g7b-detailed-routing-and-extracted-sta)
accounts for 19 + 43 + 6 + 1 = **69 diodes**. Counting the initial 17
splits gives **33 buffers** relative to g6. The
[connectivity comparison](../agent-docs/physical/provenance/g7b-recovery/final-connectivity.log)
covers 51,351 regular nets. It collapses the logged buffers and checks
original non-filler masters and endpoints. This is a structural check.
It complements LVS, functional tests and timing analysis.

## What the timing trade bought

The [initial gate](../agent-docs/physical/provenance/g7b-recovery/gate-first.json)
flagged setup losses relative to g4. The owner accepted **92.193 ps** at
slow and **60.997 ps** at typical for this candidate after reviewing extracted
paths. The [accepted verdict](../submission/evidence/gate-result.json)
retains both deltas. The clock stayed at 20 ns. The comparison shows that
the new split buffers do not sit on the first slow setup path. Routing
changes also affect loads, parasitics and arrival times.

| Nominal RC, cell corner | Setup slack (ns) | Hold slack (ns) | Setup / hold / slew / cap / fanout violations |
| --- | ---: | ---: | --- |
| [Fast · 1.32 V · −40 °C](../submission/evidence/signoff/18-openroad-stapostpnr/nom_fast_1p32V_m40C/) | +11.150736 | +0.108370 | 0 / 0 / 0 / 0 / 0 |
| [Typical · 1.20 V · 25 °C](../submission/evidence/signoff/18-openroad-stapostpnr/nom_typ_1p20V_25C/) | +7.741781 | +0.296468 | 0 / 0 / 0 / 0 / 0 |
| [Slow · 1.08 V · 125 °C](../submission/evidence/signoff/18-openroad-stapostpnr/nom_slow_1p08V_125C/) | +0.354099 | +0.624576 | 0 / 0 / 0 / 0 / 0 |

The [metrics](../submission/evidence/final/metrics.json) and
[step reports](../submission/evidence/signoff/) record a 1724.16 × 710.64 µm
die and 62.30% utilization. Of 111,520 instances, 52,091 are standard
cells and 59,429 are fillers. The macro count is zero. The descriptor
table uses registers, so this layout has no SRAM power hookup to check.
The 50,540 generic cells from the separate Yosys test are a different
count.

The reports show zero route, Magic and KLayout DRC,
LVS, illegal overlap, antenna and power-grid violations. The
[local package precheck](../submission/evidence/package-precheck/reports/results.md)
passed nine checks. These are results for this layout, these constraints
and these corners. Only the extracted results support the 50 MHz timing
claim. No fabricated sample has been measured here.

Each extraction report lists 121 unannotated nets before filtering and
zero after filtering. The slack table uses the post-route nominal SPEF.
The I/O constraints end at the project boundary. Neither those numbers
nor a functional simulation predicts board-level setup and hold.

## Hosted precheck

The [published v2 revision](https://github.com/AarushLenka/Chimaera/tree/62c9b2f105563785811ab80da77e68c8e35d438e)
passed the [ttihp27a shuttle precheck](https://github.com/AarushLenka/Chimaera/actions/runs/50622784313).
The XML and Markdown reports list ten passes, including Verilog syntax.
The older workflow on the [branch](https://github.com/AarushLenka/Chimaera/actions/runs/50622784608)
and [tag](https://github.com/AarushLenka/Chimaera/actions/runs/50623006407)
published the layouts and passed gate tests and viewer jobs. Both
KLayout prechecks reached the six-hour limit. Each left a pin-label
file without a final verdict and GitHub skipped both readiness jobs.
The [run record](https://github.com/AarushLenka/Chimaera/releases/download/g7b-lab-v2/Chimaera-verification.json)
lists the artifact digests. These results apply only to that revision.

The [custom action](https://github.com/TinyTapeout/tt-gds-action/blob/715292c32fb10dbb8efe8e4378e66828e6977c05/custom_gds/action.yml)
accepts a gate-level netlist as `verilog_path`. Both workflows publish
[the functional netlist](../submission/nl/tt_um_chimaera.nl.v) under
the top module's `.v` name. The [stub](../submission/stub/tt_um_chimaera.v)
only describes the interface and supply pins. It cannot run the gate
tests. The archived README's `NOT_RUN` and old run directory describe
the original package. Subsequent hosted results live outside that seal.

## Identify the preserved build

The [manifest](../submission/MANIFEST.json) records a local build run
with `build_source_commit` set to `null`. Its archived RTL and metadata
are the source snapshot. The [live check](../scripts/check_snapshot.py)
compares all 14 Verilog files by name and SHA-256, the physical
configuration, the project fields, the reviewed descriptive pin labels
and both complete publishing workflows. The live metadata updates the
allocation comment and bootstrap/loaded descriptions. Build fields
match the archive. Review the corresponding digests when changing
a publication job or the descriptive pin section.

The header of [project.v](../src/project.v) still contains the template
placeholder “Copyright (c) 2024 Your Name”. It is preserved byte for byte
with the evidence. [Project metadata](../info.yaml) identifies Aarush
Lenka as the project author. The placeholder establishes no individual
source authorship. The license and archived header remain unchanged.

A fresh `g7b-provenance` receipt identifies the current checkout,
source and view hashes, archived tools and both action and support-tool
pins. The [receipt check](verification.md#verify-a-hosted-revision) compares it to the downloaded
receipt. This binds the files to a publishing revision. It cannot recover
a missing historical build SHA or prove RTL-to-layout equivalence.

## Reproduction boundary

The [manifest](../submission/MANIFEST.json) identifies the LibreLane
3.1.0.dev3 image by digest, OpenROAD revision, IHP revision, support
tools and workflow action. The [lineage](../submission/evidence/eco-lineage/),
[resolved configuration](../submission/evidence/resolved.json),
[extracted ODB and SPEF](../submission/evidence/extracted/) and
[compressed reports](../submission/evidence/signoff/) permit inspection.
Use `gzip -dc` to read a report without modifying it.

A public checkout supports package hashing, route checks, all functional
tests and publication of the existing views. The full physical audit
also reads the retained run state. The [historical launchers](../agent-docs/physical/README.md)
depend on earlier databases, state files, library paths and mount points.
A bit-identical rebuild from the RTL alone has not been demonstrated.
The submission workflow copies the validated views. It does not run
placement or routing.
