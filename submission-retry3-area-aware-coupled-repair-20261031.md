# Exact193 area-aware coupled repair — 2026-10-31

Status: BOUNDED_ZERO_FANOUT_NATIVE193_LVS_IMPROVED_NOT_SIGNOFF. promoted=false. Phase7 remains incomplete.

Source: `.local-cmos5l/drc-18383-3873-combined-20261031/candidate.odb`, SHA256 d3ea3906340072f8d7276b4aaf33a37448a46025314798651c10e63ddb9be53e. Its preservation audit passed before work. Actual live state was inspected before every worker; no run was duplicated. All208 preexisting dirty files and exact flow.md/decisions.md prefixes were snapshotted here before edits. Historical chronology-hash adapters read those exact snapshots; no old hash or finalized manifest was changed.

## Screening and rejected evidence

A fresh exact194 map covers all172 affected nets (171 decodable target paths; clknet_0_clk retains its known unsupported opcode) and all target terminals, transformed cell obstructions, regular routes and special geometry in the mapped regions. Seven deferred coupled searches failed to produce an independently guarded correction. Hypothesis600 had a complete net508/net13968 corridor, but two M3 via-cap components had area60900nm2, below144000nm2. The original corridor, full guard failure and failed analytical cap extensions remain. Its new area-aware search and both reverse topologies545/546 failed their finite corridors. Two analytically selected pin-access relocations for _06627_ and one each for _15078_/_17024_ also failed complete routing; no ODB was written for them. Via1 access proposals stayed within unchanged M1 pins and introduced no M1 transit.

A historical-basis census then selected12 unused eligible coupled topologies; all12 finite area-aware searches failed. A second census found18 more unused hypotheses. Eleven extra blocker nets were freshly mapped from exact194 (31 complete target nets). Fifteen proposals fit complete mapped boxes; three long blocker paths368/279/259 require a larger complete read-only map and were skipped without routing. The first of the15, hypothesis528 (net1170/net1348), produced a complete independently guarded corridor. Fourteen prepared hypotheses were not route-screened after this success; UNEXECUTED-FRONTIER.json distinguishes them from completed searches. No finite-search result establishes impossibility.

In total27 actual route searches were executed:25 incomplete, one complete but rejected by minimum area, and one complete and independently guarded. Two further complete orthogonal variants passed their independent guards.

The first hypothesis528 ODB removed the intended short but native194→375 added182 Metal4 spacing markers, all reported solely on net1348. Its fine staircase passed the earlier foreign-clearance/continuity/area/cut-spacing guard, which did not establish same-net metal-spacing closure. The rejected ODB SHA256 is659cb565bbb1c223dc21b773a2e52086c20a07b023f6b082a6a686d9b902f882, preserved in `.local-cmos5l/drc-1170-1348-coupled-20261031`. No fanout/layout qualification was attempted for that rejected ODB. The correction replaces the staircase with two orthogonal M4 legs and removes a5nm M3 jog. Both complete orthogonal variants passed independent guards; xfirst uses less added metal and alone was built and qualified. The alternate yfirst proposal remains without an ODB. NATIVE-REJECTION-ANALYSIS.json records the exact rejection and corrected native delta.

Two transport/preparation workers exited1 before route checks (missing historical blocker lookup, then missing rg in the pinned image); later versioned helpers completed. All partial preparations, traceback logs and empty transport placeholder remain. An empty next-census-full.log is not a check result. The rejected375 worker is the third expected nonzero physical container.

## Complete accepted bounded topology

Candidate directory: `.local-cmos5l/drc-1170-1348-orthogonal-xfirst-20261031`.

Only net1170 path50 and net1348 path76 are replaced. net1170 receives a complete Metal4 U detour around its crossing with net1348 near(897.020,193.060)–(897.220,193.260)um. The coupled net1348 branch uses two orthogonal M4 legs, a short M3 bridge and sufficient M3 area stubs, reconnecting both retained original components. Every original via and all16 terminals (7 net1170,9 net1348) remain. Two technology vias are added: Via3_XY at(896.710,194.800)um and Via3_XX at(897.575,194.885)um. No cell, placement, orientation, master, connection, port, special wire or unrelated raw wire changes after serialization/readback. All new routes use inherited M3/M4; no M1 or M2 geometry changes. Every24 materialized proposed shape clears foreign regular/pin/transformed obstruction/special geometry; target continuity, new cut spacing, mapped bounds and each M2–M4 component minimum area0.144um2 pass. Exact union area increases0.820400um2; cell area and fixed6x4 footprint stay unchanged. Resolved configuration, original SDC,20ns clock and pinned Liberty/config hashes are unchanged.

## Fresh bounded and exact-layout results

Native194→193 removes exactly one M4 net1170/net1348 short marker and adds zero. Cumulative270→193 removes77 exact markers with zero additions. Remaining findings are172 shorts+21 spacing: M2=133 shorts/18 spacing, M3=7/2, M4=32/1. Counts are tool findings, not independent physical defects.

Six fresh baseline/candidate FF/TT/SS fanout-only checks all have zero findings. The SDC max10/effective library8 is unchanged. This satisfies the user's zero-fanout working policy and provides no new external Jane Street/Tiny Tapeout acceptance evidence; fanout alone does not prove malfunction. Native antenna has zero net/pin violations; placement and read-only baseline/candidate VPWR/VGND connectivity pass. No SPEF or extracted timing qualification exists.

Exact ODB→DEF/netlists→GDS export completed and every LEF cell has a matching GDS cell. EXPORT-INPUTS.json and EXPORT-HASHES.json bind the artifacts. Independent GDS-SHAPE-PROOF.json finds all24 proposed shapes present with zero missing area, zero complete named net1170/net1348 same-layer overlap on M2/M3/M4, and 465000nm2 of original conductive branch metal removed from actual exported GDS. This named-route proof is not extracted layout-net partition matching.

KLayout16→16: exact semantic edge-pair comparison has zero additions and removals; inherited no_recommended=1/deep/12-thread options unchanged. GDS-based Magic extraction uses MAGIC_EXT_USE_GDS=true and MAGIC_EXT_ABSTRACT=false; illegal overlaps0 does not establish correct connectivity. Netgen LVS STILL FAILS: devices52847 layout/reference, layout nets51913→51914/reference52017, deficit104→103, aggregate errors105→104, one unmatched net group; device difference/unmatched devices/property failures/unmatched pins all0. Only net1170 leaves the bad-reference set172→171; zero names added. net1348/net764 remain shorted.

Fresh CORRELATION.json:172 native short markers,107 distinct pairs,171 affected nets,68 components; rank171−68=103 equals observed deficit103. All171 native-short names exactly match171 LVS bad-reference names using only whitespace/leading Verilog escape/escaped-bracket normalization. This is aggregate correlation, not independent defect counts or individual extracted-layout-net partitions.

## Exact hashes

- candidate.odb: `6b5f9a775efe7ab5e8c855f7aaa18e233348e4b7eb0ddd88290a943d29e2c19a`
- candidate-whole-die.drc: `43bcb2a78d74e42211bb1432ef9d17720569d992a90cdc8bf65a0cc4235439e4`
- 01-klayout-streamout/tt_um_chimaera.gds: `69d5fd2d384fbdc2e3cc489dba8729bd56bbb94230146f0bee0ddf940d0672e1`
- tt_um_chimaera.pnl.v: `4fcb6f04fe06156152cde121e40c05888cd67ad71db487a8ba56b5068d21a7f6` (byte-identical to source)

All17 physical containers are stopped and retained; three expected exit1 workers are explained above. Network none; pinned image ghcr.io/librelane/librelane@sha256:d109140b8f17fc54f4fca998beb8124f4949404ec52e339eebd2250854a18b5a; layout12CPU/20GiB, other workers4CPU/12GiB. Full timestamped Docker logs and inspect records are captured. A separate detached final audit verifies this evidence seal, exact artifacts, all old dirty-file hashes, append-only chronology and historical audit chain; its receipt/log and stopped-container supplement are separate from the sealed evidence. No cleanup, promotion, submission or push occurred.

Next repair source is this exact193 ODB after its final preservation audit passes. Preserve194/197/200 and all rejected experiments. Select a remaining small connectivity group from its fresh CORRELATION.json, map full routes/blockers and screen complete corrections before ODB mutation. Prepared unexecuted hypotheses require refreshed current-source mapping before use; larger mapping is needed for the three skipped long blockers. Do not repeat the rejected staircase unchanged.

LVS remains failed. No fresh Magic DRC, SPEF/extracted20ns FF/TT/SS timing/electrical, final functional qualification or exact-GDS precheck exists for193. Routing/connectivity/layout closure and those final checks remain required before promotion. Zero fresh native markers is not established as an external Tiny Tapeout acceptance requirement; real shorts still require repair. Phase7 remains incomplete.
